from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import InvestigationReport
from app.schemas.reports import (
    ReportDetail,
    ReportGenerateRequest,
    ReportListResponse,
    ReportSummary,
)
from app.services.reports.generator import generate_investigation_report
from app.services.reports.pdf_exporter import render_report_pdf

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("/generate", response_model=ReportDetail, status_code=201)
def generate_report(
    payload: ReportGenerateRequest,
    db: Session = Depends(get_db),
) -> ReportDetail:
    try:
        report = generate_investigation_report(
            db,
            investigation_id=payload.investigation_id,
            title=payload.title,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return ReportDetail.model_validate(report)


@router.get("", response_model=ReportListResponse)
def list_reports(db: Session = Depends(get_db)) -> ReportListResponse:
    rows = db.scalars(select(InvestigationReport).order_by(InvestigationReport.created_at.desc())).all()
    return ReportListResponse(
        count=len(rows),
        reports=[ReportSummary.model_validate(r) for r in rows],
    )


@router.get("/{report_id}", response_model=ReportDetail)
def get_report(report_id: str, db: Session = Depends(get_db)) -> ReportDetail:
    report = db.get(InvestigationReport, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail=f"Report '{report_id}' not found.")
    return ReportDetail.model_validate(report)


@router.get("/{report_id}/pdf")
def download_report_pdf(report_id: str, db: Session = Depends(get_db)) -> Response:
    report = db.get(InvestigationReport, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail=f"Report '{report_id}' not found.")
    pdf_bytes = render_report_pdf(report)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{report.id}.pdf"'},
    )
