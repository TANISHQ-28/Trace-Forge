"""Deterministic anomaly detection engine for TRACEFORGE.

Implements:
- Spec-range breaches (raw_material, furnace, assembly)
- Target deviation % calculation
- Peer Z-score analysis (when n >= 5)
- 48-hour asset/supplier recurrence detection
- Missing stage evidence flags (e.g. BT-2061 missing furnace record)
"""

from datetime import datetime, timedelta, timezone
import math
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, joinedload

from app.models.entities import AnomalyRecord, Batch

SPECS: dict[str, dict[str, Any]] = {
    "hardness_hrc": {
        "stage": "raw_material",
        "min": 58.0,
        "max": 62.0,
        "target": 60.0,
        "unit": "HRC",
        "expected_range": "58.0 - 62.0 HRC",
        "code_high": "HARDNESS_HIGH_BREACH",
        "code_low": "HARDNESS_LOW_BREACH",
    },
    "peak_temp_c": {
        "stage": "furnace",
        "min": 810.0,
        "max": 850.0,
        "target": 840.0,
        "unit": "°C",
        "expected_range": "810.0 - 850.0 °C",
        "code_high": "THERMAL_OVERSHOOT",
        "code_low": "THERMAL_UNDERSHOOT",
    },
    "peak_pressure_bar": {
        "stage": "assembly",
        "min": 9.5,
        "max": 12.0,
        "target": 11.2,
        "unit": "bar",
        "expected_range": "9.5 - 12.0 bar",
        "code_high": "OVER_PRESSURE",
        "code_low": "UNDER_PRESSURE",
    },
}

PEER_Z_MIN_SAMPLE = 5
PEER_Z_THRESHOLD = 2.0
RECURRENCE_WINDOW_HOURS = 48


def _compute_stats(values: list[float]) -> tuple[float, float] | None:
    if len(values) < PEER_Z_MIN_SAMPLE:
        return None
    mean = sum(values) / len(values)
    variance = sum((v - mean) ** 2 for v in values) / len(values)
    std = math.sqrt(variance)
    if std == 0.0:
        return None
    return mean, std


def _severity_from_deviation(abs_dev_pct: float, is_spec_breach: bool) -> str:
    if is_spec_breach and abs_dev_pct >= 4.5:
        return "critical"
    if is_spec_breach:
        return "high"
    if abs_dev_pct >= 5.0:
        return "medium"
    return "low"


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def run_anomaly_detection(db: Session) -> dict[str, Any]:
    """Recompute deterministic anomalies across all batches and persist to anomaly_records."""
    batches = (
        db.scalars(
            select(Batch)
            .options(
                joinedload(Batch.raw_material_lot),
                joinedload(Batch.furnace_run),
                joinedload(Batch.assembly_run),
                joinedload(Batch.inspection_result),
            )
            .order_by(Batch.created_at.asc(), Batch.id.asc())
        )
        .unique()
        .all()
    )

    # Clear previous scan results for idempotent deterministic output
    db.execute(delete(AnomalyRecord))
    db.flush()

    observations: list[dict[str, Any]] = []
    metric_pools: dict[str, list[float]] = {k: [] for k in SPECS}

    for batch in batches:
        if batch.raw_material_lot is not None:
            val = float(batch.raw_material_lot.hardness_hrc)
            metric_pools["hardness_hrc"].append(val)
            observations.append(
                {
                    "batch_id": batch.id,
                    "metric_name": "hardness_hrc",
                    "entity_id": batch.raw_material_lot.supplier_id,
                    "source_record_id": f"raw_material_lot:{batch.raw_material_lot.lot_code}",
                    "actual_value": val,
                    "timestamp": batch.raw_material_lot.received_at,
                }
            )

        if batch.furnace_run is not None:
            val = float(batch.furnace_run.peak_temp_c)
            metric_pools["peak_temp_c"].append(val)
            observations.append(
                {
                    "batch_id": batch.id,
                    "metric_name": "peak_temp_c",
                    "entity_id": batch.furnace_run.machine_id,
                    "source_record_id": f"furnace_run:{batch.furnace_run.id}",
                    "actual_value": val,
                    "timestamp": batch.furnace_run.recorded_at,
                }
            )

        if batch.assembly_run is not None:
            val = float(batch.assembly_run.peak_pressure_bar)
            metric_pools["peak_pressure_bar"].append(val)
            observations.append(
                {
                    "batch_id": batch.id,
                    "metric_name": "peak_pressure_bar",
                    "entity_id": batch.assembly_run.machine_id,
                    "source_record_id": f"assembly_run:{batch.assembly_run.id}",
                    "actual_value": val,
                    "timestamp": batch.assembly_run.recorded_at,
                }
            )

    stats_by_metric = {m: _compute_stats(vals) for m, vals in metric_pools.items()}
    now = _utcnow_naive()
    created: list[AnomalyRecord] = []
    entity_events: dict[str, list[tuple[datetime, str, str, str]]] = {}

    # 1. Spec breaches + target deviation % + peer Z-score
    for obs in observations:
        metric = obs["metric_name"]
        spec = SPECS[metric]
        actual = obs["actual_value"]
        target = float(spec["target"])
        spec_min = float(spec["min"])
        spec_max = float(spec["max"])

        deviation_value = round(actual - target, 2)
        deviation_pct = round(((actual - target) / target) * 100.0, 2) if target else 0.0

        z_score: float | None = None
        stats = stats_by_metric[metric]
        if stats is not None:
            mean, std = stats
            z_score = round((actual - mean) / std, 2)

        is_high = actual > spec_max
        is_low = actual < spec_min
        is_spec_breach = is_high or is_low
        is_z_outlier = z_score is not None and abs(z_score) >= PEER_Z_THRESHOLD

        if is_spec_breach:
            code = spec["code_high"] if is_high else spec["code_low"]
            limit = spec_max if is_high else spec_min
            delta_limit = round(actual - limit, 2)
            severity = _severity_from_deviation(abs(deviation_pct), True)
            direction = "above" if is_high else "below"
            z_note = f", peer z={z_score:+.2f}" if z_score is not None else ""
            rec = AnomalyRecord(
                anomaly_code=code,
                batch_id=obs["batch_id"],
                stage=spec["stage"],
                entity_id=obs["entity_id"],
                source_record_id=obs["source_record_id"],
                metric_name=metric,
                expected_range=spec["expected_range"],
                actual_value=actual,
                deviation_value=deviation_value,
                deviation_pct=deviation_pct,
                z_score=z_score,
                severity=severity,
                detection_method="spec_breach",
                explanation=(
                    f"{obs['entity_id']} recorded {actual} {spec['unit']} on {obs['batch_id']} "
                    f"({delta_limit:+.2f} {spec['unit']} {direction} limit {limit}, "
                    f"{deviation_pct:+.2f}% vs target {target}{z_note})."
                ),
                detected_at=now,
            )
            created.append(rec)
            entity_events.setdefault(obs["entity_id"], []).append(
                (obs["timestamp"], obs["batch_id"], spec["stage"], metric)
            )
        elif is_z_outlier and z_score is not None:
            severity = _severity_from_deviation(abs(deviation_pct), False)
            rec = AnomalyRecord(
                anomaly_code=f"{metric.upper()}_PEER_OUTLIER",
                batch_id=obs["batch_id"],
                stage=spec["stage"],
                entity_id=obs["entity_id"],
                source_record_id=obs["source_record_id"],
                metric_name=metric,
                expected_range=spec["expected_range"],
                actual_value=actual,
                deviation_value=deviation_value,
                deviation_pct=deviation_pct,
                z_score=z_score,
                severity=severity,
                detection_method="peer_zscore",
                explanation=(
                    f"{obs['entity_id']} on {obs['batch_id']} is a peer outlier ({actual} {spec['unit']}, "
                    f"z={z_score:+.2f}, {deviation_pct:+.2f}% vs target {target})."
                ),
                detected_at=now,
            )
            created.append(rec)
            entity_events.setdefault(obs["entity_id"], []).append(
                (obs["timestamp"], obs["batch_id"], spec["stage"], metric)
            )

    # 2. Missing stage record anomalies (e.g. BT-2061 missing furnace_run)
    for batch in batches:
        if batch.furnace_run is None:
            created.append(
                AnomalyRecord(
                    anomaly_code="MISSING_FURNACE_RECORD",
                    batch_id=batch.id,
                    stage="furnace",
                    entity_id="MISSING:FR",
                    source_record_id=None,
                    metric_name="furnace_run",
                    expected_range="required_stage_record",
                    actual_value=None,
                    deviation_value=None,
                    deviation_pct=None,
                    z_score=None,
                    severity="medium",
                    detection_method="missing_stage",
                    explanation=(
                        f"Insufficient evidence for {batch.id}: furnace stage record is missing. "
                        "Cannot attribute root cause from furnace telemetry."
                    ),
                    detected_at=now,
                )
            )

    # 3. 48-hour recurrence detection per asset/supplier
    window = timedelta(hours=RECURRENCE_WINDOW_HOURS)
    for entity_id, events in entity_events.items():
        if len(events) < 2:
            continue
        ordered = sorted(events, key=lambda item: item[0])
        for i in range(1, len(ordered)):
            prev_ts, prev_batch, _, _ = ordered[i - 1]
            curr_ts, curr_batch, stage, metric = ordered[i]
            if (curr_ts - prev_ts) <= window:
                created.append(
                    AnomalyRecord(
                        anomaly_code="RECURRENCE_48H",
                        batch_id=curr_batch,
                        stage=stage,
                        entity_id=entity_id,
                        source_record_id=f"recurrence:{prev_batch}->{curr_batch}",
                        metric_name=metric,
                        expected_range=f"<2 anomalies per {RECURRENCE_WINDOW_HOURS}h",
                        actual_value=2.0,
                        deviation_value=1.0,
                        deviation_pct=None,
                        z_score=None,
                        severity="high",
                        detection_method="recurrence_48h",
                        explanation=(
                            f"Recurring anomaly on {entity_id}: flagged on {prev_batch} and {curr_batch} "
                            f"within {RECURRENCE_WINDOW_HOURS} hours."
                        ),
                        detected_at=now,
                    )
                )

    if created:
        db.add_all(created)
    db.commit()

    by_method: dict[str, int] = {}
    by_severity: dict[str, int] = {}
    for item in created:
        by_method[item.detection_method] = by_method.get(item.detection_method, 0) + 1
        by_severity[item.severity] = by_severity.get(item.severity, 0) + 1

    return {
        "scanned_batches": len(batches),
        "anomalies_created": len(created),
        "by_method": by_method,
        "by_severity": by_severity,
    }
