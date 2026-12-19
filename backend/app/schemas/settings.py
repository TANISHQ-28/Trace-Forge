from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProcessRuleItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    rule_key: str
    category: str
    value: float
    description: str
    updated_at: datetime


class ProcessRulesResponse(BaseModel):
    count: int
    rules: list[ProcessRuleItem]


class ProcessRuleUpdateItem(BaseModel):
    rule_key: str = Field(..., min_length=1, max_length=64)
    value: float


class ProcessRulesUpdateRequest(BaseModel):
    rules: list[ProcessRuleUpdateItem] = Field(..., min_length=1)
