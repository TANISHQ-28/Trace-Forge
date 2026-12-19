from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import ValidationErrorItem

StageName = Literal["raw_material", "furnace", "assembly", "quality_control"]


class DatasetSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    stage: str
    filename: str
    content_type: str
    sha256_hash: str
    total_rows: int
    valid_rows: int
    invalid_rows: int
    duplicate_rows: int
    status: str
    created_at: datetime


class DatasetDetail(DatasetSummary):
    validation_errors: list[ValidationErrorItem] = Field(default_factory=list)


class DatasetUploadResponse(DatasetDetail):
    partial_ingestion: bool = False


class DatasetListResponse(BaseModel):
    count: int
    datasets: list[DatasetSummary]


class SeedDemoResponse(BaseModel):
    seeded: bool
    batches: int
    defective: int
    anomalies_detected: int
    seed: int = 42


class ResetWorkspaceResponse(BaseModel):
    reset: bool
    deleted_counts: dict[str, int]
