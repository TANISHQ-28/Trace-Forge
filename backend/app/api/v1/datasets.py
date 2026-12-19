from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import get_db
from app.models.entities import Dataset
from app.schemas.datasets import (
    DatasetDetail,
    DatasetListResponse,
    DatasetSummary,
    DatasetUploadResponse,
    ResetWorkspaceResponse,
    SeedDemoResponse,
)
from app.services.ingestion.pipeline import (
    IngestionError,
    ingest_dataset,
    reset_workspace,
    seed_demo_with_audit,
)

router = APIRouter(prefix="/datasets", tags=["datasets"])


@router.post("/upload", response_model=DatasetUploadResponse, status_code=201)
async def upload_dataset(
    stage: str = Form(..., description="raw_material | furnace | assembly | quality_control"),
    name: str | None = Form(default=None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> DatasetUploadResponse:
    settings = get_settings()
    content_bytes = await file.read(settings.max_upload_size_bytes + 1)
    if len(content_bytes) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"Uploaded file exceeds max upload size ({settings.max_upload_size_bytes} bytes).",
        )
    filename = Path(file.filename or "upload.csv").name or "upload.csv"
    try:
        dataset = ingest_dataset(
            db,
            stage=stage,
            filename=filename,
            content_bytes=content_bytes,
            max_upload_bytes=settings.max_upload_size_bytes,
            name=name,
        )
    except IngestionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return DatasetUploadResponse(
        id=dataset.id,
        name=dataset.name,
        stage=dataset.stage,
        filename=dataset.filename,
        content_type=dataset.content_type,
        sha256_hash=dataset.sha256_hash,
        total_rows=dataset.total_rows,
        valid_rows=dataset.valid_rows,
        invalid_rows=dataset.invalid_rows,
        duplicate_rows=dataset.duplicate_rows,
        status=dataset.status,
        created_at=dataset.created_at,
        validation_errors=dataset.validation_errors,
        partial_ingestion=dataset.status == "partial",
    )


@router.get("", response_model=DatasetListResponse)
def list_datasets(db: Session = Depends(get_db)) -> DatasetListResponse:
    rows = db.scalars(select(Dataset).order_by(Dataset.created_at.desc())).all()
    return DatasetListResponse(
        count=len(rows),
        datasets=[DatasetSummary.model_validate(row) for row in rows],
    )


@router.get("/{dataset_id}", response_model=DatasetDetail)
def get_dataset_detail(dataset_id: str, db: Session = Depends(get_db)) -> DatasetDetail:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail=f"Dataset '{dataset_id}' not found.")
    return DatasetDetail.model_validate(dataset)


@router.post("/seed-demo", response_model=SeedDemoResponse)
def trigger_seed_demo(db: Session = Depends(get_db)) -> SeedDemoResponse:
    settings = get_settings()
    result = seed_demo_with_audit(db, seed=settings.seed_value)
    return SeedDemoResponse(**result)


@router.post("/reset", response_model=ResetWorkspaceResponse)
def trigger_reset_workspace(db: Session = Depends(get_db)) -> ResetWorkspaceResponse:
    deleted_counts = reset_workspace(db)
    return ResetWorkspaceResponse(reset=True, deleted_counts=deleted_counts)
