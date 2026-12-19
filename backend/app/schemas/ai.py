from typing import Literal

from pydantic import BaseModel, Field

AiMode = Literal["gemini", "deterministic"]


class AiExplainRequest(BaseModel):
    investigation_id: str = Field(..., min_length=1, max_length=32)


class AiQueryRequest(BaseModel):
    investigation_id: str = Field(..., min_length=1, max_length=32)
    question: str = Field(..., min_length=2, max_length=1000)
    compare_investigation_id: str | None = Field(default=None, max_length=32)


class AiStructuredOutput(BaseModel):
    summary: str
    key_findings: list[str] = Field(default_factory=list)
    cited_record_ids: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    recommended_checks: list[str] = Field(default_factory=list)


class AiResponse(BaseModel):
    investigation_id: str
    compare_investigation_id: str | None = None
    batch_id: str
    ai_mode: AiMode
    model: str
    fallback_reason: str | None = None
    summary: str
    key_findings: list[str] = Field(default_factory=list)
    cited_record_ids: list[str] = Field(default_factory=list)
    filtered_invalid_citations: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    recommended_checks: list[str] = Field(default_factory=list)
    engineering_disclaimer: str
