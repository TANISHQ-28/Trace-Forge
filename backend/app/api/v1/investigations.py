from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database.session import get_db
from app.models.entities import EvidenceLink, Investigation
from app.schemas.investigations import (
    CandidateItem,
    EvidenceLinkItem,
    EvidenceListResponse,
    GraphEdge,
    GraphNode,
    GraphResponse,
    InvestigationCreateRequest,
    InvestigationDetail,
    InvestigationListResponse,
    InvestigationSummary,
)
from app.services.graph.builder import build_investigation_graph
from app.services.root_cause.ranker import run_investigation

router = APIRouter(prefix="/investigations", tags=["investigations"])


def _load_investigation_detail(db: Session, investigation_id: str) -> InvestigationDetail | None:
    inv = (
        db.scalars(
            select(Investigation)
            .options(
                joinedload(Investigation.candidates),
                joinedload(Investigation.evidence_links),
            )
            .where(Investigation.id == investigation_id)
        )
        .unique()
        .first()
    )
    if inv is None:
        return None
    ordered_candidates = sorted(inv.candidates, key=lambda c: c.rank)
    ordered_evidence = sorted(inv.evidence_links, key=lambda e: e.id)
    return InvestigationDetail(
        id=inv.id,
        batch_id=inv.batch_id,
        status=inv.status,
        priority_tier=inv.priority_tier,  # type: ignore[arg-type]
        top_candidate_score=inv.top_candidate_score,
        missing_evidence=inv.missing_evidence,
        contradictory_evidence_count=inv.contradictory_evidence_count,
        summary=inv.summary,
        rules_snapshot=inv.rules_snapshot,
        created_at=inv.created_at,
        updated_at=inv.updated_at,
        candidates=[CandidateItem.model_validate(c) for c in ordered_candidates],
        evidence_links=[EvidenceLinkItem.model_validate(e) for e in ordered_evidence],
    )


@router.post("", response_model=InvestigationDetail, status_code=201)
def create_investigation(
    payload: InvestigationCreateRequest,
    db: Session = Depends(get_db),
) -> InvestigationDetail:
    try:
        inv = run_investigation(db, payload.batch_id.strip())
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    detail = _load_investigation_detail(db, inv.id)
    assert detail is not None
    return detail


@router.get("", response_model=InvestigationListResponse)
def list_investigations(
    batch_id: str | None = Query(default=None),
    priority_tier: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> InvestigationListResponse:
    stmt = select(Investigation).order_by(Investigation.created_at.desc())
    if batch_id:
        stmt = stmt.where(Investigation.batch_id == batch_id)
    if priority_tier:
        stmt = stmt.where(Investigation.priority_tier == priority_tier)
    rows = db.scalars(stmt).all()
    return InvestigationListResponse(
        count=len(rows),
        investigations=[InvestigationSummary.model_validate(r) for r in rows],
    )


@router.get("/{investigation_id}", response_model=InvestigationDetail)
def get_investigation(investigation_id: str, db: Session = Depends(get_db)) -> InvestigationDetail:
    detail = _load_investigation_detail(db, investigation_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Investigation '{investigation_id}' not found.")
    return detail


@router.get("/{investigation_id}/graph", response_model=GraphResponse)
def get_investigation_graph(investigation_id: str, db: Session = Depends(get_db)) -> GraphResponse:
    graph = build_investigation_graph(db, investigation_id)
    if graph is None:
        raise HTTPException(status_code=404, detail=f"Investigation '{investigation_id}' not found.")
    return GraphResponse(
        investigation_id=str(graph["investigation_id"]),
        batch_id=str(graph["batch_id"]),
        priority_tier=graph["priority_tier"],  # type: ignore[arg-type]
        missing_stages=list(graph["missing_stages"]),
        nodes=[GraphNode(**n) for n in graph["nodes"]],
        edges=[GraphEdge(**e) for e in graph["edges"]],
    )


@router.get("/{investigation_id}/evidence", response_model=EvidenceListResponse)
def get_investigation_evidence(investigation_id: str, db: Session = Depends(get_db)) -> EvidenceListResponse:
    inv = db.get(Investigation, investigation_id)
    if inv is None:
        raise HTTPException(status_code=404, detail=f"Investigation '{investigation_id}' not found.")
    rows = db.scalars(
        select(EvidenceLink)
        .where(EvidenceLink.investigation_id == investigation_id)
        .order_by(EvidenceLink.id.asc())
    ).all()
    return EvidenceListResponse(
        investigation_id=investigation_id,
        count=len(rows),
        evidence_links=[EvidenceLinkItem.model_validate(r) for r in rows],
    )
