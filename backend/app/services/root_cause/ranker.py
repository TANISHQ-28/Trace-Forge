"""Deterministic root-cause ranker with contradictory evidence and missing-stage guardrails."""

from datetime import datetime, timezone
from typing import Any
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.entities import (
    AnomalyRecord,
    AuditEvent,
    Batch,
    EvidenceLink,
    Investigation,
    InvestigationCandidate,
)
from app.services.anomaly.detector import SPECS, run_anomaly_detection
from app.services.correlation.correlator import build_batch_timeline
from app.services.root_cause.rules import get_rules_map


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _priority_tier_from_score(score: float, rules: dict[str, float]) -> str:
    if score >= rules["tier_high_min"]:
        return "high"
    if score >= rules["tier_moderate_min"]:
        return "moderate"
    return "low"


def _find_contradictory_evidence(
    passing_batches: list[Batch],
    *,
    stage: str,
    entity_id: str,
    metric_name: str,
    actual_value: float | None,
) -> list[dict[str, Any]]:
    """Find passing batches on the same asset/supplier with comparable or worse deviation."""
    if actual_value is None or metric_name not in SPECS:
        return []

    spec = SPECS[metric_name]
    spec_min = float(spec["min"])
    spec_max = float(spec["max"])
    is_high = actual_value > spec_max
    is_low = actual_value < spec_min
    if not (is_high or is_low):
        return []

    contradictions: list[dict[str, Any]] = []
    for pb in passing_batches:
        other_entity: str | None = None
        other_val: float | None = None
        source_id: str | None = None

        if stage == "raw_material" and pb.raw_material_lot is not None:
            other_entity = pb.raw_material_lot.supplier_id
            other_val = float(pb.raw_material_lot.hardness_hrc)
            source_id = f"raw_material_lot:{pb.raw_material_lot.lot_code}"
        elif stage == "furnace" and pb.furnace_run is not None:
            other_entity = pb.furnace_run.machine_id
            other_val = float(pb.furnace_run.peak_temp_c)
            source_id = f"furnace_run:{pb.furnace_run.id}"
        elif stage == "assembly" and pb.assembly_run is not None:
            other_entity = pb.assembly_run.machine_id
            other_val = float(pb.assembly_run.peak_pressure_bar)
            source_id = f"assembly_run:{pb.assembly_run.id}"

        if other_entity != entity_id or other_val is None:
            continue

        comparable_or_worse = (is_high and other_val >= actual_value * 0.995) or (
            is_low and other_val <= actual_value * 1.005
        )
        if comparable_or_worse:
            contradictions.append(
                {
                    "reference_batch_id": pb.id,
                    "stage": stage,
                    "entity_id": entity_id,
                    "metric_name": metric_name,
                    "observed_value": other_val,
                    "defective_value": actual_value,
                    "source_record_id": source_id,
                    "summary": (
                        f"Passing batch {pb.id} on {entity_id} recorded {other_val} {spec['unit']} "
                        f"(comparable/worse vs {actual_value} {spec['unit']}) without failing QC."
                    ),
                }
            )
    return contradictions


def run_investigation(db: Session, batch_id: str) -> Investigation:
    """Run deterministic root-cause investigation for a batch and persist results."""
    timeline_data = build_batch_timeline(db, batch_id)
    if timeline_data is None:
        raise LookupError(f"Batch '{batch_id}' not found.")

    if (db.scalar(select(func.count(AnomalyRecord.id))) or 0) == 0:
        run_anomaly_detection(db)

    rules = get_rules_map(db)
    missing_stages = list(timeline_data["missing_stages"])
    missing_evidence = [
        f"Missing required '{stage}' stage record for {batch_id}." for stage in missing_stages
    ]

    all_anomalies = db.scalars(
        select(AnomalyRecord).order_by(AnomalyRecord.batch_id.asc(), AnomalyRecord.id.asc())
    ).all()

    batch_anomalies = [
        a
        for a in all_anomalies
        if a.batch_id == batch_id and a.detection_method not in ("recurrence_48h", "missing_stage")
    ]
    recurring_entities = {
        a.entity_id
        for a in all_anomalies
        if a.detection_method == "recurrence_48h"
    }
    entity_anomaly_counts: dict[str, int] = {}
    for a in all_anomalies:
        if a.detection_method not in ("recurrence_48h", "missing_stage"):
            entity_anomaly_counts[a.entity_id] = entity_anomaly_counts.get(a.entity_id, 0) + 1

    passing_batches = (
        db.scalars(
            select(Batch)
            .options(
                joinedload(Batch.raw_material_lot),
                joinedload(Batch.furnace_run),
                joinedload(Batch.assembly_run),
            )
            .where(Batch.status == "pass")
        )
        .unique()
        .all()
    )

    scored_candidates: list[dict[str, Any]] = []
    for anomaly in batch_anomalies:
        spec_breach_score = rules["weight_spec_breach"] if anomaly.detection_method == "spec_breach" else 0.0
        abs_dev_pct = abs(anomaly.deviation_pct or 0.0)
        deviation_score = round(min(1.0, abs_dev_pct / 5.0) * rules["weight_deviation"], 2)
        abs_z = abs(anomaly.z_score or 0.0)
        zscore_score = round(min(1.0, abs_z / 3.0) * rules["weight_zscore"], 2)
        has_recurrence = (
            anomaly.entity_id in recurring_entities or entity_anomaly_counts.get(anomaly.entity_id, 0) >= 2
        )
        recurrence_score = rules["weight_recurrence"] if has_recurrence else 0.0

        contradictions = _find_contradictory_evidence(
            passing_batches,
            stage=anomaly.stage,
            entity_id=anomaly.entity_id,
            metric_name=anomaly.metric_name,
            actual_value=anomaly.actual_value,
        )
        contradictory_penalty = -round(
            min(rules["penalty_contradictory_cap"], len(contradictions) * rules["penalty_contradictory"]),
            2,
        )

        raw_score = spec_breach_score + deviation_score + zscore_score + recurrence_score + contradictory_penalty
        final_score = round(max(0.0, min(100.0, raw_score)), 2)

        tier = _priority_tier_from_score(final_score, rules)
        if missing_stages and tier == "high":
            tier = "moderate"

        explanation_parts = [
            f"{anomaly.entity_id} ({anomaly.stage}) scored {final_score:.1f}/100 "
            f"[spec={spec_breach_score:.1f}, dev={deviation_score:.1f}, z={zscore_score:.1f}, "
            f"rec={recurrence_score:.1f}, contra={contradictory_penalty:.1f}]."
        ]
        if contradictions:
            explanation_parts.append(
                f"{len(contradictions)} passing batch(es) showed comparable/worse values; penalty applied."
            )
        if missing_stages:
            explanation_parts.append(
                f"Guardrail active: missing stage(s) {missing_stages} cap tier below 'high'."
            )

        scored_candidates.append(
            {
                "anomaly": anomaly,
                "score": final_score,
                "priority_tier": tier,
                "score_breakdown": {
                    "spec_breach_score": spec_breach_score,
                    "deviation_score": deviation_score,
                    "zscore_score": zscore_score,
                    "recurrence_score": recurrence_score,
                    "contradictory_penalty": contradictory_penalty,
                    "final_score": final_score,
                },
                "contradictory_evidence": contradictions,
                "ranking_explanation": " ".join(explanation_parts),
            }
        )

    scored_candidates.sort(key=lambda item: (-item["score"], item["anomaly"].stage, item["anomaly"].entity_id))

    if not scored_candidates and missing_stages:
        overall_tier = "insufficient_evidence"
        status = "insufficient_evidence"
        top_score = None
        summary = (
            f"Insufficient evidence for {batch_id}: missing upstream stage record(s) "
            f"{', '.join(missing_stages)} and no qualifying metric anomalies found."
        )
    elif not scored_candidates:
        overall_tier = "insufficient_evidence"
        status = "completed"
        top_score = None
        summary = f"No upstream anomalies detected for {batch_id}; unable to rank root-cause candidates."
    else:
        top = scored_candidates[0]
        top_score = float(top["score"])
        overall_tier = str(top["priority_tier"])
        if missing_stages and overall_tier == "high":
            overall_tier = "moderate"
        status = "completed"
        summary = (
            f"Top candidate for {batch_id}: {top['anomaly'].entity_id} ({top['anomaly'].stage}, "
            f"{top['anomaly'].anomaly_code}) with score {top_score:.1f}/100 ({overall_tier} priority)."
        )

    now = _utcnow_naive()
    inv_id = f"INV-{uuid.uuid4().hex[:8].upper()}"
    total_contradictions = sum(len(c["contradictory_evidence"]) for c in scored_candidates)

    investigation = Investigation(
        id=inv_id,
        batch_id=batch_id,
        status=status,
        priority_tier=overall_tier,
        top_candidate_score=top_score,
        missing_evidence=missing_evidence,
        contradictory_evidence_count=total_contradictions,
        summary=summary,
        rules_snapshot=rules,
        created_at=now,
        updated_at=now,
    )
    db.add(investigation)
    db.flush()

    evidence_rows: list[EvidenceLink] = []

    for rank, item in enumerate(scored_candidates, start=1):
        a: AnomalyRecord = item["anomaly"]
        cand = InvestigationCandidate(
            investigation_id=inv_id,
            rank=rank,
            anomaly_id=a.id,
            anomaly_code=a.anomaly_code,
            stage=a.stage,
            entity_id=a.entity_id,
            metric_name=a.metric_name,
            score=item["score"],
            priority_tier=item["priority_tier"],
            score_breakdown=item["score_breakdown"],
            contradictory_evidence=item["contradictory_evidence"],
            ranking_explanation=item["ranking_explanation"],
        )
        db.add(cand)
        db.flush()

        evidence_rows.append(
            EvidenceLink(
                investigation_id=inv_id,
                candidate_id=cand.id,
                evidence_type="supporting",
                stage=a.stage,
                entity_id=a.entity_id,
                source_record_id=a.source_record_id,
                reference_batch_id=batch_id,
                summary=a.explanation,
                payload={
                    "anomaly_code": a.anomaly_code,
                    "metric_name": a.metric_name,
                    "actual_value": a.actual_value,
                    "expected_range": a.expected_range,
                    "z_score": a.z_score,
                },
                created_at=now,
            )
        )

        for contra in item["contradictory_evidence"]:
            evidence_rows.append(
                EvidenceLink(
                    investigation_id=inv_id,
                    candidate_id=cand.id,
                    evidence_type="contradictory",
                    stage=contra["stage"],
                    entity_id=contra["entity_id"],
                    source_record_id=contra["source_record_id"],
                    reference_batch_id=contra["reference_batch_id"],
                    summary=contra["summary"],
                    payload=contra,
                    created_at=now,
                )
            )

    for stage in missing_stages:
        evidence_rows.append(
            EvidenceLink(
                investigation_id=inv_id,
                candidate_id=None,
                evidence_type="missing",
                stage=stage,
                entity_id=f"MISSING:{stage.upper()}",
                source_record_id=None,
                reference_batch_id=batch_id,
                summary=f"Missing required '{stage}' stage record prevents full causal attribution for {batch_id}.",
                payload={"stage": stage, "batch_id": batch_id},
                created_at=now,
            )
        )

    if evidence_rows:
        db.add_all(evidence_rows)

    db.add(
        AuditEvent(
            action="create_investigation",
            resource_type="investigation",
            resource_id=inv_id,
            details={
                "batch_id": batch_id,
                "priority_tier": overall_tier,
                "candidates": len(scored_candidates),
                "contradictory_evidence_count": total_contradictions,
                "missing_stages": missing_stages,
            },
            created_at=now,
        )
    )
    db.commit()
    db.refresh(investigation)
    return investigation
