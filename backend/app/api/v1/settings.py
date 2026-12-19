from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.settings import (
    ProcessRuleItem,
    ProcessRulesResponse,
    ProcessRulesUpdateRequest,
)
from app.services.root_cause.rules import ensure_default_rules, update_rules

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("/rules", response_model=ProcessRulesResponse)
def get_process_rules(db: Session = Depends(get_db)) -> ProcessRulesResponse:
    rules = ensure_default_rules(db)
    return ProcessRulesResponse(
        count=len(rules),
        rules=[ProcessRuleItem.model_validate(r) for r in rules],
    )


@router.put("/rules", response_model=ProcessRulesResponse)
def put_process_rules(
    payload: ProcessRulesUpdateRequest,
    db: Session = Depends(get_db),
) -> ProcessRulesResponse:
    try:
        updated = update_rules(db, [(item.rule_key, item.value) for item in payload.rules])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ProcessRulesResponse(
        count=len(updated),
        rules=[ProcessRuleItem.model_validate(r) for r in updated],
    )
