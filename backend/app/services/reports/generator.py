"""Investigation report snapshot generator with all 11 required sections."""

from datetime import datetime, timezone
import re
from typing import Any
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.entities import AnomalyRecord, AuditEvent, Investigation, InvestigationReport
from app.services.ai.assistant import ENGINEERING_DISCLAIMER
from app.services.correlation.correlator import build_batch_timeline

SYNTHETIC_DISCLOSURE = (
    "SYNTHETIC DEMO DATA DISCLOSURE: Batch IDs BT-2040 through BT-2063 are generated "
    "deterministically (seed=42) for demonstration and QA validation. Do not use for real production release."
)


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def is_demo_batch_id(batch_id: str) -> bool:
    match = re.fullmatch(r"BT-(\d+)", batch_id.strip())
    if not match:
        return False
    num = int(match.group(1))
    return 2040 <= num <= 2063


def generate_investigation_report(
    db: Session,
    *,
    investigation_id: str,
    title: str | None = None,
) -> InvestigationReport:
    """Persist an InvestigationReport snapshot containing all 11 required sections."""
    inv = (
        db.scalars(
            select(Investigation)
            .options(
                joinedload(Investigation.candidates),
                joinedload(Investigation.evidence_links),
            )
            .where(Investigation.id == investigation_id)
        )
        .unique()
        .first()
    )
    if inv is None:
        raise LookupError(f"Investigation '{investigation_id}' not found.")

    timeline_data = build_batch_timeline(db, inv.batch_id) or {
        "evidence_status": inv.status,
        "missing_stages": [],
        "timeline": [],
    }
    anomalies = db.scalars(
        select(AnomalyRecord)
        .where(AnomalyRecord.batch_id == inv.batch_id)
        .order_by(AnomalyRecord.id.asc())
    ).all()

    ordered_candidates = sorted(inv.candidates, key=lambda c: c.rank)
    ordered_evidence = sorted(inv.evidence_links, key=lambda e: e.id)

    supporting = [e for e in ordered_evidence if e.evidence_type == "supporting"]
    contradictory = [e for e in ordered_evidence if e.evidence_type == "contradictory"]
    missing = [e for e in ordered_evidence if e.evidence_type == "missing"]

    recommended_checks: list[str] = []
    if ordered_candidates:
        top = ordered_candidates[0]
        recommended_checks.append(
            f"Inspect asset/supplier {top.entity_id} ({top.stage}) calibration, maintenance, and incoming certificates."
        )
    if missing:
        recommended_checks.append("Recover missing upstream telemetry records before final disposition.")
    if contradictory:
        recommended_checks.append("Cross-check contradictory passing batches to isolate confounding variables.")
    if not recommended_checks:
        recommended_checks.append("Perform physical metallurgical inspection and verify SCADA log completeness.")

    sections: dict[str, Any] = {
        "executive_summary": {
            "investigation_id": inv.id,
            "batch_id": inv.batch_id,
            "status": inv.status,
            "priority_tier": inv.priority_tier,
            "top_candidate_score": inv.top_candidate_score,
            "summary": inv.summary,
        },
        "batch_profile": {
            "batch_id": inv.batch_id,
            "evidence_status": timeline_data["evidence_status"],
            "missing_stages": timeline_data["missing_stages"],
            "is_synthetic_demo": is_demo_batch_id(inv.batch_id),
        },
        "timeline_and_coverage": [
            {
                "stage": evt["stage"],
                "status": evt["status"],
                "entity_id": evt.get("entity_id"),
                "timestamp": evt["timestamp"].isoformat() if evt.get("timestamp") else None,
                "metrics": evt.get("metrics", {}),
            }
            for evt in timeline_data["timeline"]
        ],
        "anomaly_summary": [
            {
                "anomaly_code": a.anomaly_code,
                "stage": a.stage,
                "entity_id": a.entity_id,
                "severity": a.severity,
                "detection_method": a.detection_method,
                "actual_value": a.actual_value,
                "expected_range": a.expected_range,
                "z_score": a.z_score,
                "explanation": a.explanation,
            }
            for a in anomalies
        ],
        "ranked_candidates": [
            {
                "rank": c.rank,
                "entity_id": c.entity_id,
                "stage": c.stage,
                "anomaly_code": c.anomaly_code,
                "score": c.score,
                "priority_tier": c.priority_tier,
                "ranking_explanation": c.ranking_explanation,
            }
            for c in ordered_candidates
        ],
        "score_breakdown_table": [
            {
                "entity_id": c.entity_id,
                "stage": c.stage,
                **c.score_breakdown,
            }
            for c in ordered_candidates
        ],
        "supporting_evidence": [
            {"stage": e.stage, "entity_id": e.entity_id, "summary": e.summary}
            for e in supporting
        ],
        "contradictory_evidence": [
            {
                "stage": e.stage,
                "entity_id": e.entity_id,
                "reference_batch_id": e.reference_batch_id,
                "summary": e.summary,
            }
            for e in contradictory
        ],
        "missing_evidence_and_limitations": {
            "missing_evidence": inv.missing_evidence,
            "missing_links": [
                {"stage": e.stage, "entity_id": e.entity_id, "summary": e.summary}
                for e in missing
            ],
            "note": "Hypotheses are never marked 'confirmed' automatically.",
        },
        "recommended_next_checks": recommended_checks,
        "audit_and_rules_snapshot": {
            "rules_snapshot": inv.rules_snapshot,
            "generated_at_utc": _utcnow_naive().isoformat(),
            "workspace_mode": "single-plant",
        },
    }

    now = _utcnow_naive()
    is_demo = is_demo_batch_id(inv.batch_id)
    report_id = f"RPT-{uuid.uuid4().hex[:8].upper()}"
    report = InvestigationReport(
        id=report_id,
        investigation_id=inv.id,
        batch_id=inv.batch_id,
        title=title or f"TRACEFORGE Root-Cause Report · {inv.batch_id}",
        is_synthetic_demo=is_demo,
        priority_tier=inv.priority_tier,
        ai_mode="deterministic",
        sections=sections,
        synthetic_disclosure=(
            SYNTHETIC_DISCLOSURE if is_demo else "Dataset source: uploaded workspace records."
        ),
        engineering_disclaimer=ENGINEERING_DISCLAIMER,
        created_at=now,
    )
    db.add(report)
    db.add(
        AuditEvent(
            action="generate_report",
            resource_type="report",
            resource_id=report_id,
            details={"investigation_id": inv.id, "batch_id": inv.batch_id, "is_synthetic_demo": is_demo},
            created_at=now,
        )
    )
    db.commit()
    db.refresh(report)
    return report
