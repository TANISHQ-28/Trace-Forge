from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class BatchSummaryItem(BaseModel):
    id: str
    product_code: str | None = None
    lot_code: str | None = None
    supplier_id: str | None = None
    quantity: int | None = None
    status: str
    evidence_status: str
    scenario_tag: str | None = None
    defect_code: str | None = None
    has_raw_material: bool = True
    has_furnace_record: bool
    has_assembly_record: bool
    has_quality_control: bool = True
    missing_stages: list[str] = Field(default_factory=list)
    finding_count: int = 0


class BatchListResponse(BaseModel):
    count: int
    batches: list[BatchSummaryItem]


class BatchTimelineEvent(BaseModel):
    stage: str
    status: str  # "recorded" | "missing"
    entity_id: str | None = None
    timestamp: datetime | None = None
    metrics: dict[str, Any] = Field(default_factory=dict)
    source_record_id: str | None = None


class BatchTimelineResponse(BaseModel):
    batch_id: str
    evidence_status: str
    missing_stages: list[str]
    timeline: list[BatchTimelineEvent]


class BatchDetailResponse(BaseModel):
    id: str
    product_code: str | None = None
    quantity: int | None = None
    status: str
    evidence_status: str
    scenario_tag: str | None = None
    created_at: str | None = None
    missing_stages: list[str] = Field(default_factory=list)
    raw_material_lot: dict[str, Any] | None = None
    furnace_run: dict[str, Any] | None = None
    assembly_run: dict[str, Any] | None = None
    inspection: dict[str, Any] | None = None
    findings: list[dict[str, Any]] = Field(default_factory=list)
    timeline: list[BatchTimelineEvent] = Field(default_factory=list)
