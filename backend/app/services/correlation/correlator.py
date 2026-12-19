"""Cross-stage batch correlation and timeline builder."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.entities import Batch, ProductionBatch, StageRecord

ORDERED_STAGES = ("raw_material", "furnace", "assembly", "quality_control")


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def correlate_batches(db: Session) -> int:
    """Correlate seeded relational batches and uploaded StageRecords into production_batches."""
    now = _utcnow_naive()

    batches = (
        db.scalars(
            select(Batch).options(
                joinedload(Batch.raw_material_lot),
                joinedload(Batch.furnace_run),
                joinedload(Batch.assembly_run),
                joinedload(Batch.inspection_result),
            )
        )
        .unique()
        .all()
    )

    stage_records = db.scalars(select(StageRecord).order_by(StageRecord.event_timestamp.asc())).all()
    uploaded_by_batch: dict[str, dict[str, StageRecord]] = {}
    for rec in stage_records:
        uploaded_by_batch.setdefault(rec.batch_id, {})[rec.stage] = rec

    all_batch_ids = sorted({b.id for b in batches} | set(uploaded_by_batch.keys()))
    batch_map = {b.id: b for b in batches}
    existing_pb_map = {pb.batch_id: pb for pb in db.scalars(select(ProductionBatch)).all()}

    for batch_id in all_batch_ids:
        b = batch_map.get(batch_id)
        uploaded = uploaded_by_batch.get(batch_id, {})

        has_raw = bool((b and b.raw_material_lot) or ("raw_material" in uploaded))
        has_furnace = bool((b and b.furnace_run) or ("furnace" in uploaded))
        has_assembly = bool((b and b.assembly_run) or ("assembly" in uploaded))
        has_qc = bool((b and b.inspection_result) or ("quality_control" in uploaded))

        flags = {
            "raw_material": has_raw,
            "furnace": has_furnace,
            "assembly": has_assembly,
            "quality_control": has_qc,
        }
        missing = [s for s in ORDERED_STAGES if not flags[s]]
        evidence_status = "complete" if not missing else "insufficient_evidence"

        if b is not None:
            defect_status = b.status
            product_code = b.product_code
        elif "quality_control" in uploaded:
            qc_metrics = uploaded["quality_control"].normalized_payload.get("metrics", {})
            passed = qc_metrics.get("passed")
            defect_status = "pass" if passed is True else "defective" if passed is False else "unknown"
            product_code = None
        else:
            defect_status = "unknown"
            product_code = None

        pb = existing_pb_map.get(batch_id)
        if pb is None:
            pb = ProductionBatch(batch_id=batch_id)
            db.add(pb)

        pb.product_code = product_code
        pb.has_raw_material = has_raw
        pb.has_furnace = has_furnace
        pb.has_assembly = has_assembly
        pb.has_quality_control = has_qc
        pb.defect_status = defect_status
        pb.evidence_status = evidence_status
        pb.missing_stages = missing
        pb.updated_at = now

    db.commit()
    return len(all_batch_ids)


def build_batch_timeline(db: Session, batch_id: str) -> dict[str, object] | None:
    """Build an ordered 4-stage timeline with explicit missing_stages markers."""
    batch = (
        db.scalars(
            select(Batch)
            .options(
                joinedload(Batch.raw_material_lot),
                joinedload(Batch.furnace_run),
                joinedload(Batch.assembly_run),
                joinedload(Batch.inspection_result),
            )
            .where(Batch.id == batch_id)
        )
        .unique()
        .first()
    )

    uploaded_rows = db.scalars(
        select(StageRecord)
        .where(StageRecord.batch_id == batch_id)
        .order_by(StageRecord.event_timestamp.asc())
    ).all()
    uploaded_by_stage: dict[str, StageRecord] = {}
    for rec in uploaded_rows:
        uploaded_by_stage[rec.stage] = rec

    if batch is None and not uploaded_by_stage:
        return None

    events: list[dict[str, object]] = []
    missing_stages: list[str] = []

    for stage in ORDERED_STAGES:
        if stage == "raw_material":
            if batch and batch.raw_material_lot:
                lot = batch.raw_material_lot
                events.append(
                    {
                        "stage": stage,
                        "status": "recorded",
                        "entity_id": lot.supplier_id,
                        "timestamp": lot.received_at,
                        "metrics": {"lot_code": lot.lot_code, "hardness_hrc": lot.hardness_hrc},
                        "source_record_id": f"raw_material_lot:{lot.lot_code}",
                    }
                )
            elif stage in uploaded_by_stage:
                rec = uploaded_by_stage[stage]
                events.append(
                    {
                        "stage": stage,
                        "status": "recorded",
                        "entity_id": rec.entity_id,
                        "timestamp": rec.event_timestamp,
                        "metrics": rec.normalized_payload.get("metrics", {}),
                        "source_record_id": f"stage_record:{rec.id}",
                    }
                )
            else:
                missing_stages.append(stage)
                events.append(
                    {"stage": stage, "status": "missing", "entity_id": None, "timestamp": None, "metrics": {}, "source_record_id": None}
                )

        elif stage == "furnace":
            if batch and batch.furnace_run:
                fr = batch.furnace_run
                events.append(
                    {
                        "stage": stage,
                        "status": "recorded",
                        "entity_id": fr.machine_id,
                        "timestamp": fr.recorded_at,
                        "metrics": {
                            "peak_temp_c": fr.peak_temp_c,
                            "target_temp_c": fr.target_temp_c,
                            "dwell_minutes": fr.dwell_minutes,
                        },
                        "source_record_id": f"furnace_run:{fr.id}",
                    }
                )
            elif stage in uploaded_by_stage:
                rec = uploaded_by_stage[stage]
                events.append(
                    {
                        "stage": stage,
                        "status": "recorded",
                        "entity_id": rec.entity_id,
                        "timestamp": rec.event_timestamp,
                        "metrics": rec.normalized_payload.get("metrics", {}),
                        "source_record_id": f"stage_record:{rec.id}",
                    }
                )
            else:
                missing_stages.append(stage)
                events.append(
                    {"stage": stage, "status": "missing", "entity_id": None, "timestamp": None, "metrics": {}, "source_record_id": None}
                )

        elif stage == "assembly":
            if batch and batch.assembly_run:
                ar = batch.assembly_run
                events.append(
                    {
                        "stage": stage,
                        "status": "recorded",
                        "entity_id": ar.machine_id,
                        "timestamp": ar.recorded_at,
                        "metrics": {
                            "peak_pressure_bar": ar.peak_pressure_bar,
                            "target_pressure_bar": ar.target_pressure_bar,
                            "cycle_time_s": ar.cycle_time_s,
                        },
                        "source_record_id": f"assembly_run:{ar.id}",
                    }
                )
            elif stage in uploaded_by_stage:
                rec = uploaded_by_stage[stage]
                events.append(
                    {
                        "stage": stage,
                        "status": "recorded",
                        "entity_id": rec.entity_id,
                        "timestamp": rec.event_timestamp,
                        "metrics": rec.normalized_payload.get("metrics", {}),
                        "source_record_id": f"stage_record:{rec.id}",
                    }
                )
            else:
                missing_stages.append(stage)
                events.append(
                    {"stage": stage, "status": "missing", "entity_id": None, "timestamp": None, "metrics": {}, "source_record_id": None}
                )

        elif stage == "quality_control":
            if batch and batch.inspection_result:
                ir = batch.inspection_result
                events.append(
                    {
                        "stage": stage,
                        "status": "recorded",
                        "entity_id": "QC-LINE",
                        "timestamp": ir.inspected_at,
                        "metrics": {
                            "passed": ir.passed,
                            "defect_code": ir.defect_code,
                            "measured_defect_rate_pct": ir.measured_defect_rate_pct,
                            "notes": ir.notes,
                        },
                        "source_record_id": f"inspection_result:{ir.id}",
                    }
                )
            elif stage in uploaded_by_stage:
                rec = uploaded_by_stage[stage]
                events.append(
                    {
                        "stage": stage,
                        "status": "recorded",
                        "entity_id": rec.entity_id,
                        "timestamp": rec.event_timestamp,
                        "metrics": rec.normalized_payload.get("metrics", {}),
                        "source_record_id": f"stage_record:{rec.id}",
                    }
                )
            else:
                missing_stages.append(stage)
                events.append(
                    {"stage": stage, "status": "missing", "entity_id": None, "timestamp": None, "metrics": {}, "source_record_id": None}
                )

    evidence_status = "complete" if not missing_stages else "insufficient_evidence"
    return {
        "batch_id": batch_id,
        "evidence_status": evidence_status,
        "missing_stages": missing_stages,
        "timeline": events,
    }
