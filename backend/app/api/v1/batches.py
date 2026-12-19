from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database.session import get_db
from app.models.entities import Batch, ProductionBatch
from app.schemas.batches import (
    BatchDetailResponse,
    BatchListResponse,
    BatchSummaryItem,
    BatchTimelineEvent,
    BatchTimelineResponse,
)
from app.services.correlation.correlator import build_batch_timeline

router = APIRouter(prefix="/batches", tags=["batches"])


@router.get("", response_model=BatchListResponse)
def list_batches(
    status: str | None = Query(default=None, description="Optional status filter: pass or defective"),
    evidence_status: str | None = Query(default=None, description="Optional filter: complete or insufficient_evidence"),
    db: Session = Depends(get_db),
) -> BatchListResponse:
    stmt = (
        select(Batch)
        .options(
            joinedload(Batch.raw_material_lot),
            joinedload(Batch.furnace_run),
            joinedload(Batch.assembly_run),
            joinedload(Batch.inspection_result),
            joinedload(Batch.findings),
        )
        .order_by(Batch.id.asc())
    )
    if status:
        stmt = stmt.where(Batch.status == status)
    if evidence_status:
        stmt = stmt.where(Batch.evidence_status == evidence_status)

    rows = db.scalars(stmt).unique().all()
    pb_map = {pb.batch_id: pb for pb in db.scalars(select(ProductionBatch)).all()}

    items: list[BatchSummaryItem] = []
    for b in rows:
        pb = pb_map.get(b.id)
        missing = pb.missing_stages if pb else ([] if b.furnace_run is not None else ["furnace"])
        items.append(
            BatchSummaryItem(
                id=b.id,
                product_code=b.product_code,
                lot_code=b.lot_code,
                supplier_id=b.raw_material_lot.supplier_id,
                quantity=b.quantity,
                status=b.status,
                evidence_status=b.evidence_status,
                scenario_tag=b.scenario_tag,
                defect_code=b.inspection_result.defect_code if b.inspection_result else None,
                has_raw_material=pb.has_raw_material if pb else (b.raw_material_lot is not None),
                has_furnace_record=b.furnace_run is not None,
                has_assembly_record=b.assembly_run is not None,
                has_quality_control=pb.has_quality_control if pb else (b.inspection_result is not None),
                missing_stages=missing,
                finding_count=len(b.findings),
            )
        )
    return BatchListResponse(count=len(items), batches=items)


@router.get("/{batch_id}", response_model=BatchDetailResponse)
def get_batch_detail(batch_id: str, db: Session = Depends(get_db)) -> BatchDetailResponse:
    stmt = (
        select(Batch)
        .options(
            joinedload(Batch.raw_material_lot),
            joinedload(Batch.furnace_run),
            joinedload(Batch.assembly_run),
            joinedload(Batch.inspection_result),
            joinedload(Batch.findings),
        )
        .where(Batch.id == batch_id)
    )
    batch = db.scalars(stmt).unique().first()
    timeline_data = build_batch_timeline(db, batch_id)

    if batch is None and timeline_data is None:
        raise HTTPException(status_code=404, detail=f"Batch '{batch_id}' not found.")

    timeline_events = [
        BatchTimelineEvent(**evt) for evt in (timeline_data["timeline"] if timeline_data else [])
    ]
    missing_stages = list(timeline_data["missing_stages"]) if timeline_data else []

    if batch is None:
        return BatchDetailResponse(
            id=batch_id,
            status="unknown",
            evidence_status=str(timeline_data["evidence_status"]) if timeline_data else "insufficient_evidence",
            missing_stages=missing_stages,
            timeline=timeline_events,
        )

    return BatchDetailResponse(
        id=batch.id,
        product_code=batch.product_code,
        quantity=batch.quantity,
        status=batch.status,
        evidence_status=batch.evidence_status,
        scenario_tag=batch.scenario_tag,
        created_at=batch.created_at.isoformat(),
        missing_stages=missing_stages,
        raw_material_lot={
            "lot_code": batch.raw_material_lot.lot_code,
            "supplier_id": batch.raw_material_lot.supplier_id,
            "hardness_hrc": batch.raw_material_lot.hardness_hrc,
        },
        furnace_run=(
            {
                "machine_id": batch.furnace_run.machine_id,
                "peak_temp_c": batch.furnace_run.peak_temp_c,
                "target_temp_c": batch.furnace_run.target_temp_c,
                "dwell_minutes": batch.furnace_run.dwell_minutes,
            }
            if batch.furnace_run
            else None
        ),
        assembly_run=(
            {
                "machine_id": batch.assembly_run.machine_id,
                "peak_pressure_bar": batch.assembly_run.peak_pressure_bar,
                "target_pressure_bar": batch.assembly_run.target_pressure_bar,
                "cycle_time_s": batch.assembly_run.cycle_time_s,
            }
            if batch.assembly_run
            else None
        ),
        inspection=(
            {
                "passed": batch.inspection_result.passed,
                "defect_code": batch.inspection_result.defect_code,
                "measured_defect_rate_pct": batch.inspection_result.measured_defect_rate_pct,
                "notes": batch.inspection_result.notes,
            }
            if batch.inspection_result
            else None
        ),
        findings=[
            {
                "factor_type": f.factor_type,
                "entity_id": f.entity_id,
                "metric_name": f.metric_name,
                "observed_value": f.observed_value,
                "spec_limit": f.spec_limit,
                "severity": f.severity,
                "confidence": f.confidence,
                "summary": f.summary,
            }
            for f in batch.findings
        ],
        timeline=timeline_events,
    )


@router.get("/{batch_id}/timeline", response_model=BatchTimelineResponse)
def get_batch_timeline(batch_id: str, db: Session = Depends(get_db)) -> BatchTimelineResponse:
    timeline_data = build_batch_timeline(db, batch_id)
    if timeline_data is None:
        raise HTTPException(status_code=404, detail=f"Batch '{batch_id}' not found.")
    return BatchTimelineResponse(
        batch_id=str(timeline_data["batch_id"]),
        evidence_status=str(timeline_data["evidence_status"]),
        missing_stages=list(timeline_data["missing_stages"]),
        timeline=[BatchTimelineEvent(**evt) for evt in timeline_data["timeline"]],
    )
