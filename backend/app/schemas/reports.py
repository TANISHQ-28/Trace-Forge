from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ReportGenerateRequest(BaseModel):
    investigation_id: str = Field(..., min_length=1, max_length=32)
    title: str | None = Field(default=None, max_length=200)


class ReportSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    investigation_id: str
    batch_id: str
    title: str
    is_synthetic_demo: bool
    priority_tier: str
    ai_mode: str
    created_at: datetime


class ReportDetail(ReportSummary):
    sections: dict[str, Any] = Field(default_factory=dict)
    synthetic_disclosure: str
    engineering_disclaimer: str


class ReportListResponse(BaseModel):
    count: int
    reports: list[ReportSummary]
