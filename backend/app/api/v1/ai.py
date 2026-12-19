from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.ai import AiExplainRequest, AiQueryRequest, AiResponse
from app.services.ai.assistant import run_ai_analysis

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/explain", response_model=AiResponse)
def ai_explain(payload: AiExplainRequest, db: Session = Depends(get_db)) -> AiResponse:
    try:
        return run_ai_analysis(db, investigation_id=payload.investigation_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/query", response_model=AiResponse)
def ai_query(payload: AiQueryRequest, db: Session = Depends(get_db)) -> AiResponse:
    try:
        return run_ai_analysis(
            db,
            investigation_id=payload.investigation_id,
            question=payload.question,
            compare_investigation_id=payload.compare_investigation_id,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
