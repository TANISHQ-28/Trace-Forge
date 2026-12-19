from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

PriorityTier = Literal["high", "moderate", "low", "insufficient_evidence"]


class InvestigationCreateRequest(BaseModel):
    batch_id: str = Field(..., min_length=1, max_length=32)


class CandidateItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rank: int
    anomaly_id: int | None = None
    anomaly_code: str
    stage: str
    entity_id: str
    metric_name: str
    score: float
    priority_tier: PriorityTier
    score_breakdown: dict[str, float] = Field(default_factory=dict)
    contradictory_evidence: list[dict[str, Any]] = Field(default_factory=list)
    ranking_explanation: str


class EvidenceLinkItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    investigation_id: str
    candidate_id: int | None = None
    evidence_type: str  # supporting | contradictory | missing
    stage: str
    entity_id: str | None = None
    source_record_id: str | None = None
    reference_batch_id: str | None = None
    summary: str
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class EvidenceListResponse(BaseModel):
    investigation_id: str
    count: int
    evidence_links: list[EvidenceLinkItem]


class InvestigationSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    batch_id: str
    status: str
    priority_tier: PriorityTier
    top_candidate_score: float | None = None
    missing_evidence: list[str] = Field(default_factory=list)
    contradictory_evidence_count: int = 0
    summary: str
    created_at: datetime
    updated_at: datetime


class InvestigationDetail(InvestigationSummary):
    rules_snapshot: dict[str, float] = Field(default_factory=dict)
    candidates: list[CandidateItem] = Field(default_factory=list)
    evidence_links: list[EvidenceLinkItem] = Field(default_factory=list)


class InvestigationListResponse(BaseModel):
    count: int
    investigations: list[InvestigationSummary]


class GraphNode(BaseModel):
    id: str
    type: str
    position: dict[str, float]
    data: dict[str, Any]
    style: dict[str, Any] | None = None


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    label: str | None = None
    animated: bool = False
    style: dict[str, Any] | None = None
    data: dict[str, Any] = Field(default_factory=dict)


class GraphResponse(BaseModel):
    investigation_id: str
    batch_id: str
    priority_tier: PriorityTier
    missing_stages: list[str] = Field(default_factory=list)
    nodes: list[GraphNode]
    edges: list[GraphEdge]
