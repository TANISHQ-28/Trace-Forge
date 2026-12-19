"""ReportLab PDF exporter for TRACEFORGE investigation reports."""

import io
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.entities import InvestigationReport

DARK_BG = colors.HexColor("#101211")
SURFACE_BG = colors.HexColor("#181C19")
LIME = colors.HexColor("#C7F36B")
AMBER = colors.HexColor("#E8AD52")
TEXT_LIGHT = colors.HexColor("#F0F2EC")
MUTED = colors.HexColor("#4B564E")


def _draw_page_chrome(canvas: Any, doc: Any, is_synthetic: bool, report_id: str) -> None:
    canvas.saveState()
    width, height = LETTER
    # Top bar
    canvas.setFillColor(DARK_BG)
    canvas.rect(0, height - 0.55 * inch, width, 0.55 * inch, fill=1, stroke=0)
    canvas.setFillColor(LIME)
    canvas.setFont("Helvetica-Bold", 10)
    canvas.drawString(0.6 * inch, height - 0.35 * inch, "TRACEFORGE · IND06")
    canvas.setFillColor(TEXT_LIGHT)
    canvas.setFont("Courier", 8)
    canvas.drawRightString(width - 0.6 * inch, height - 0.35 * inch, f"REPORT {report_id}")

    # Synthetic demo diagonal watermark
    if is_synthetic:
        canvas.saveState()
        canvas.setFont("Helvetica-Bold", 38)
        canvas.setFillColor(colors.Color(0.91, 0.68, 0.32, alpha=0.12))
        canvas.translate(width / 2, height / 2)
        canvas.rotate(35)
        canvas.drawCentredString(0, 0, "SYNTHETIC DEMO DATA")
        canvas.restoreState()

    # Footer
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 7)
    canvas.drawString(0.6 * inch, 0.35 * inch, "Engineering review required · Decision-support output only.")
    canvas.drawRightString(width - 0.6 * inch, 0.35 * inch, f"Page {doc.page}")
    canvas.restoreState()


def render_report_pdf(report: InvestigationReport) -> bytes:
    """Render an InvestigationReport snapshot to valid PDF bytes."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.6 * inch,
        title=report.title,
    )

    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("TFH1", parent=styles["Heading1"], fontSize=16, spaceAfter=6, textColor=DARK_BG)
    h2 = ParagraphStyle("TFH2", parent=styles["Heading2"], fontSize=11, spaceBefore=10, spaceAfter=4, textColor=DARK_BG)
    body = ParagraphStyle("TFBody", parent=styles["BodyText"], fontSize=8.5, leading=11)
    banner_style = ParagraphStyle(
        "TFBanner",
        parent=styles["BodyText"],
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#7C4A03"),
    )

    sections = report.sections or {}
    story: list[Any] = [Paragraph(report.title, h1)]
    story.append(
        Paragraph(
            f"<b>Report ID:</b> {report.id} &nbsp;|&nbsp; <b>Investigation:</b> {report.investigation_id} "
            f"&nbsp;|&nbsp; <b>Batch:</b> {report.batch_id} &nbsp;|&nbsp; "
            f"<b>Priority Tier:</b> {report.priority_tier.upper()}",
            body,
        )
    )
    story.append(Spacer(1, 8))

    if report.is_synthetic_demo:
        banner = Table([[Paragraph(f"<b>SYNTHETIC DEMO BANNER:</b> {report.synthetic_disclosure}", banner_style)]], colWidths=[7.3 * inch])
        banner.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFF4E0")),
                    ("BOX", (0, 0), (-1, -1), 1, AMBER),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(banner)
        story.append(Spacer(1, 8))

    # 1. Executive Summary
    exec_sum = sections.get("executive_summary", {})
    story.append(Paragraph("1. Executive Summary", h2))
    story.append(Paragraph(str(exec_sum.get("summary", "—")), body))

    # 2. Batch Profile
    bp = sections.get("batch_profile", {})
    story.append(Paragraph("2. Batch Profile", h2))
    story.append(
        Paragraph(
            f"Evidence Status: <b>{bp.get('evidence_status', '—')}</b> | "
            f"Missing Stages: {', '.join(bp.get('missing_stages') or []) or 'None'}",
            body,
        )
    )

    # 3. Timeline & Coverage
    story.append(Paragraph("3. Timeline &amp; Coverage", h2))
    t_rows = [["Stage", "Status", "Entity", "Timestamp"]]
    for item in sections.get("timeline_and_coverage", []):
        t_rows.append([str(item.get("stage")), str(item.get("status")), str(item.get("entity_id") or "MISSING"), str(item.get("timestamp") or "—")])
    if len(t_rows) > 1:
        tbl = Table(t_rows, colWidths=[1.4 * inch, 1.0 * inch, 1.3 * inch, 3.6 * inch])
        tbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), DARK_BG), ("TEXTCOLOR", (0, 0), (-1, 0), LIME), ("FONTSIZE", (0, 0), (-1, -1), 7.5), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey)]))
        story.append(tbl)

    # 4. Anomaly Summary
    story.append(Paragraph("4. Anomaly Summary", h2))
    anomalies = sections.get("anomaly_summary", [])
    if not anomalies:
        story.append(Paragraph("No anomalies recorded.", body))
    else:
        for a in anomalies:
            story.append(Paragraph(f"• <b>{a.get('anomaly_code')}</b> ({a.get('entity_id')}, {a.get('stage')}): {a.get('explanation')}", body))

    # 5. Ranked Candidates
    story.append(Paragraph("5. Ranked Candidates", h2))
    candidates = sections.get("ranked_candidates", [])
    if not candidates:
        story.append(Paragraph("No rankable upstream anomaly candidates (insufficient evidence).", body))
    else:
        for c in candidates:
            story.append(
                Paragraph(
                    f"#{c.get('rank')} <b>{c.get('entity_id')}</b> ({c.get('stage')}) — "
                    f"{c.get('score')}/100 [{c.get('priority_tier')}]: {c.get('ranking_explanation')}",
                    body,
                )
            )

    # 6. Score Breakdown Table
    story.append(Paragraph("6. Score Breakdown Table", h2))
    sb_list = sections.get("score_breakdown_table", [])
    if sb_list:
        sb_rows = [["Entity", "Spec", "Dev", "Z-Score", "Recur", "Contra", "Final"]]
        for row in sb_list:
            sb_rows.append(
                [
                    str(row.get("entity_id")),
                    str(row.get("spec_breach_score", 0)),
                    str(row.get("deviation_score", 0)),
                    str(row.get("zscore_score", 0)),
                    str(row.get("recurrence_score", 0)),
                    str(row.get("contradictory_penalty", 0)),
                    str(row.get("final_score", 0)),
                ]
            )
        sb_tbl = Table(sb_rows, colWidths=[1.3 * inch, 0.9 * inch, 0.9 * inch, 0.9 * inch, 0.9 * inch, 0.9 * inch, 1.0 * inch])
        sb_tbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), SURFACE_BG), ("TEXTCOLOR", (0, 0), (-1, 0), TEXT_LIGHT), ("FONTSIZE", (0, 0), (-1, -1), 7.5), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey)]))
        story.append(sb_tbl)
    else:
        story.append(Paragraph("No score breakdown available.", body))

    # 7. Supporting Evidence
    story.append(Paragraph("7. Supporting Evidence", h2))
    supp = sections.get("supporting_evidence", [])
    for e in supp or [{"summary": "None recorded."}]:
        story.append(Paragraph(f"• {e.get('summary')}", body))

    # 8. Contradictory Evidence
    story.append(Paragraph("8. Contradictory Evidence", h2))
    contra = sections.get("contradictory_evidence", [])
    for e in contra or [{"summary": "No contradictory passing batches found."}]:
        story.append(Paragraph(f"• {e.get('summary')}", body))

    # 9. Missing Evidence & Limitations
    story.append(Paragraph("9. Missing Evidence &amp; Limitations", h2))
    mel = sections.get("missing_evidence_and_limitations", {})
    for m in mel.get("missing_evidence") or ["No missing upstream stages detected."]:
        story.append(Paragraph(f"• {m}", body))

    # 10. Recommended Next Checks
    story.append(Paragraph("10. Recommended Next Checks", h2))
    for chk in sections.get("recommended_next_checks", []):
        story.append(Paragraph(f"• {chk}", body))

    # 11. Audit & Rules Snapshot + Disclaimer
    story.append(Paragraph("11. Audit, Rules Snapshot &amp; Disclaimer", h2))
    audit = sections.get("audit_and_rules_snapshot", {})
    story.append(Paragraph(f"Generated UTC: {audit.get('generated_at_utc', '—')} | Mode: {audit.get('workspace_mode', 'single-plant')}", body))
    story.append(Spacer(1, 6))
    story.append(Paragraph(f"<b>Disclaimer:</b> {report.engineering_disclaimer}", body))

    doc.build(
        story,
        onFirstPage=lambda c, d: _draw_page_chrome(c, d, report.is_synthetic_demo, report.id),
        onLaterPages=lambda c, d: _draw_page_chrome(c, d, report.is_synthetic_demo, report.id),
    )
    return buffer.getvalue()
