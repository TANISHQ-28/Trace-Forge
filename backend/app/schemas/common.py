from typing import Any

from pydantic import BaseModel, Field


class ErrorEnvelope(BaseModel):
    """Consistent JSON error envelope across all API endpoints."""

    error: str = Field(..., description="Short machine-readable error code.")
    detail: str = Field(..., description="Human-readable error explanation.")
    status_code: int = Field(..., description="HTTP status code.")
    errors: list[dict[str, Any]] | None = Field(default=None, description="Optional field-level details.")


class ValidationErrorItem(BaseModel):
    """Row-level validation error recorded during dataset ingestion."""

    row_index: int
    field: str | None = None
    message: str
    raw_row: dict[str, Any] = Field(default_factory=dict)
