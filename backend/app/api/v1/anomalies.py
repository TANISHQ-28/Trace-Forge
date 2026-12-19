from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import AnomalyRecord
from app.schemas.anomalies import (
    AnomalyDetail,
    AnomalyItem,
    AnomalyListResponse,
    AnomalyScanResponse,
)
from app.services.anomaly.detector import run_anomaly_detection

router = APIRouter(prefix="/anomalies", tags=["anomalies"])


@router.get("", response_model=AnomalyListResponse)
def list_anomalies(
    batch_id: str | None = Query(default=None),
    stage: str | None = Query(default=None),
    severity: str | None = Query(default=None),
    detection_method: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> AnomalyListResponse:
    stmt = select(AnomalyRecord).order_by(AnomalyRecord.batch_id.asc(), AnomalyRecord.id.asc())
    if batch_id:
        stmt = stmt.where(AnomalyRecord.batch_id == batch_id)
    if stage:
        stmt = stmt.where(AnomalyRecord.stage == stage)
    if severity:
        stmt = stmt.where(AnomalyRecord.severity == severity)
    if detection_method:
        stmt = stmt.where(AnomalyRecord.detection_method == detection_method)

    rows = db.scalars(stmt).all()
    return AnomalyListResponse(
        count=len(rows),
        anomalies=[AnomalyItem.model_validate(row) for row in rows],
    )


@router.post("/scan", response_model=AnomalyScanResponse)
def scan_anomalies(db: Session = Depends(get_db)) -> AnomalyScanResponse:
    result = run_anomaly_detection(db)
    return AnomalyScanResponse(**result)


@router.get("/{anomaly_id}", response_model=AnomalyDetail)
def get_anomaly_detail(anomaly_id: int, db: Session = Depends(get_db)) -> AnomalyDetail:
    row = db.get(AnomalyRecord, anomaly_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Anomaly '{anomaly_id}' not found.")
    return AnomalyDetail.model_validate(row)
