"""Grounded Gemini AI assistant with deterministic fallback and citation validation."""

from datetime import datetime, timezone
import json
import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.models.entities import AnomalyRecord, AuditEvent, Investigation
from app.schemas.ai import AiResponse, AiStructuredOutput

ENGINEERING_DISCLAIMER = (
    "Engineering review required: outputs are decision-support hypotheses grounded in "
    "recorded telemetry and must never be treated as confirmed root causes without physical verification."
)


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _sanitize_no_confirmed(text: str) -> str:
    """Prevent AI or fallback prose from claiming a hypothesis is 'confirmed'."""
    return re.sub(r"\bconfirmed\b", "prioritized (unconfirmed)", text, flags=re.IGNORECASE)


def filter_citations(raw_citations: list[str], allowed_ids: set[str]) -> tuple[list[str], list[str]]:
    """Keep only cited record IDs verified against retrieved investigation records."""
    valid: list[str] = []
    invalid: list[str] = []
    seen: set[str] = set()
    for cid in raw_citations:
        cleaned = str(cid).strip()
        if not cleaned or cleaned in seen:
            continue
        seen.add(cleaned)
        if cleaned in allowed_ids:
            valid.append(cleaned)
        else:
            invalid.append(cleaned)
    return valid, invalid


def _collect_context(db: Session, investigation_id: str) -> tuple[Investigation, dict[str, Any], set[str]] | None:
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

    anomalies = db.scalars(
        select(AnomalyRecord)
        .where(AnomalyRecord.batch_id == inv.batch_id)
        .order_by(AnomalyRecord.id.asc())
    ).all()

    allowed_ids: set[str] = {inv.id, inv.batch_id}
    ordered_candidates = sorted(inv.candidates, key=lambda c: c.rank)
    ordered_evidence = sorted(inv.evidence_links, key=lambda e: e.id)

    for a in anomalies:
        allowed_ids.add(f"anomaly:{a.id}")
        allowed_ids.add(a.anomaly_code)
        allowed_ids.add(a.entity_id)
        if a.source_record_id:
            allowed_ids.add(a.source_record_id)

    for c in ordered_candidates:
        allowed_ids.add(f"candidate:{c.id}")
        allowed_ids.add(c.entity_id)
        allowed_ids.add(c.anomaly_code)

    for ev in ordered_evidence:
        allowed_ids.add(f"evidence:{ev.id}")
        if ev.entity_id:
            allowed_ids.add(ev.entity_id)
        if ev.source_record_id:
            allowed_ids.add(ev.source_record_id)
        if ev.reference_batch_id:
            allowed_ids.add(ev.reference_batch_id)

    context = {
        "investigation_id": inv.id,
        "batch_id": inv.batch_id,
        "status": inv.status,
        "priority_tier": inv.priority_tier,
        "top_candidate_score": inv.top_candidate_score,
        "missing_evidence": inv.missing_evidence,
        "contradictory_evidence_count": inv.contradictory_evidence_count,
        "summary": inv.summary,
        "candidates": [
            {
                "id": f"candidate:{c.id}",
                "rank": c.rank,
                "stage": c.stage,
                "entity_id": c.entity_id,
                "anomaly_code": c.anomaly_code,
                "score": c.score,
                "priority_tier": c.priority_tier,
                "score_breakdown": c.score_breakdown,
                "contradictory_count": len(c.contradictory_evidence or []),
                "explanation": c.ranking_explanation,
            }
            for c in ordered_candidates
        ],
        "anomalies": [
            {
                "id": f"anomaly:{a.id}",
                "code": a.anomaly_code,
                "stage": a.stage,
                "entity_id": a.entity_id,
                "source_record_id": a.source_record_id,
                "actual_value": a.actual_value,
                "expected_range": a.expected_range,
                "z_score": a.z_score,
                "explanation": a.explanation,
            }
            for a in anomalies
        ],
        "evidence_links": [
            {
                "id": f"evidence:{e.id}",
                "evidence_type": e.evidence_type,
                "stage": e.stage,
                "entity_id": e.entity_id,
                "source_record_id": e.source_record_id,
                "reference_batch_id": e.reference_batch_id,
                "summary": e.summary,
            }
            for e in ordered_evidence
        ],
    }
    return inv, context, allowed_ids


def _build_deterministic_output(
    primary: dict[str, Any],
    *,
    question: str | None = None,
    compare: dict[str, Any] | None = None,
) -> AiStructuredOutput:
    batch_id = primary["batch_id"]
    cands = primary["candidates"]
    missing = primary["missing_evidence"]
    contra_count = primary["contradictory_evidence_count"]

    findings: list[str] = []
    citations: list[str] = [primary["investigation_id"], batch_id]
    limitations: list[str] = []
    checks: list[str] = []

    if cands:
        top = cands[0]
        findings.append(
            f"Top ranked hypothesis: {top['entity_id']} ({top['stage']}, {top['anomaly_code']}) "
            f"scored {top['score']:.1f}/100 ({top['priority_tier']} priority)."
        )
        citations.extend([top["id"], top["entity_id"], top["anomaly_code"]])
        for c in cands[1:]:
            findings.append(
                f"Secondary factor #{c['rank']}: {c['entity_id']} ({c['stage']}) scored {c['score']:.1f}/100."
            )
            citations.extend([c["id"], c["entity_id"]])
        checks.append(f"Inspect calibration and maintenance logs for {top['entity_id']} ({top['stage']}).")
    else:
        findings.append(
            f"No qualifying upstream metric anomalies were found for {batch_id}; causal attribution is blocked."
        )

    if missing:
        for m in missing:
            limitations.append(m)
        checks.append("Recover missing upstream telemetry records before escalating corrective actions.")

    if contra_count > 0:
        limitations.append(
            f"{contra_count} passing batch record(s) exhibited comparable or worse deviation on the same asset/supplier."
        )
        checks.append("Compare operating conditions against contradictory passing batches to isolate hidden factors.")

    if compare is not None:
        p_top = cands[0]["entity_id"] if cands else "none"
        c_cands = compare["candidates"]
        c_top = c_cands[0]["entity_id"] if c_cands else "none"
        summary = (
            f"Comparison of {batch_id} ({primary['priority_tier']}, top={p_top}) vs "
            f"{compare['batch_id']} ({compare['priority_tier']}, top={c_top})."
        )
        findings.append(
            f"{compare['batch_id']} has {len(c_cands)} ranked candidate(s) and "
            f"{len(compare['missing_evidence'])} missing stage warning(s)."
        )
        citations.extend([compare["investigation_id"], compare["batch_id"]])
        if c_cands:
            citations.append(c_cands[0]["entity_id"])
    elif question:
        q_lower = question.lower()
        if "missing" in q_lower or "furnace" in q_lower:
            if missing:
                summary = f"For {batch_id}, missing evidence is explicitly flagged: {'; '.join(missing)}"
            else:
                summary = f"For {batch_id}, all 4 upstream/downstream stages are recorded. {primary['summary']}"
        else:
            summary = f"Grounded answer for {batch_id} regarding '{question.strip()}': {primary['summary']}"
    else:
        summary = primary["summary"]

    if not limitations:
        limitations.append("Deterministic scores reflect recorded telemetry thresholds and peer Z-scores only.")
    if not checks:
        checks.append("Verify raw sensor logs and physical inspection coupons for final engineering sign-off.")

    return AiStructuredOutput(
        summary=_sanitize_no_confirmed(summary),
        key_findings=[_sanitize_no_confirmed(f) for f in findings],
        cited_record_ids=citations,
        limitations=[_sanitize_no_confirmed(l) for l in limitations],
        recommended_checks=[_sanitize_no_confirmed(c) for c in checks],
    )


def _call_gemini_structured(
    prompt: str,
    api_key: str,
    model_name: str,
    timeout_seconds: float,
) -> AiStructuredOutput:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key, http_options={"timeout": int(timeout_seconds * 1000)})
    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=AiStructuredOutput,
            temperature=0.1,
        ),
    )
    text = response.text or ""
    parsed = json.loads(text)
    return AiStructuredOutput.model_validate(parsed)


def run_ai_analysis(
    db: Session,
    *,
    investigation_id: str,
    question: str | None = None,
    compare_investigation_id: str | None = None,
) -> AiResponse:
    """Explain, query, or compare investigations with strict citation validation & fallback."""
    primary_bundle = _collect_context(db, investigation_id)
    if primary_bundle is None:
        raise LookupError(f"Investigation '{investigation_id}' not found.")

    inv, primary_ctx, allowed_ids = primary_bundle
    compare_ctx: dict[str, Any] | None = None
    if compare_investigation_id:
        cmp_bundle = _collect_context(db, compare_investigation_id)
        if cmp_bundle is None:
            raise LookupError(f"Comparison investigation '{compare_investigation_id}' not found.")
        _, compare_ctx, cmp_allowed = cmp_bundle
        allowed_ids = allowed_ids | cmp_allowed

    settings = get_settings()
    ai_mode = "deterministic"
    model_used = "deterministic-rules-v1"
    fallback_reason: str | None = None

    if settings.gemini_api_key.strip():
        try:
            prompt = (
                "You are TRACEFORGE's grounded manufacturing investigation assistant.\n"
                "RULES:\n"
                "- Use ONLY facts present in the JSON context below.\n"
                "- Cite record IDs ONLY from the provided IDs.\n"
                "- NEVER fabricate missing data or mark any hypothesis as 'confirmed'.\n"
                f"TASK: {'Answer question: ' + question if question else 'Explain the investigation findings.'}\n"
                f"PRIMARY CONTEXT: {json.dumps(primary_ctx)}\n"
                + (f"COMPARE CONTEXT: {json.dumps(compare_ctx)}\n" if compare_ctx else "")
            )
            structured = _call_gemini_structured(
                prompt,
                api_key=settings.gemini_api_key.strip(),
                model_name=settings.gemini_model,
                timeout_seconds=settings.gemini_timeout_seconds,
            )
            ai_mode = "gemini"
            model_used = settings.gemini_model
        except Exception as exc:
            fallback_reason = f"Gemini unavailable ({type(exc).__name__}); used deterministic fallback."
            structured = _build_deterministic_output(primary_ctx, question=question, compare=compare_ctx)
    else:
        fallback_reason = "GEMINI_API_KEY not configured; used deterministic fallback."
        structured = _build_deterministic_output(primary_ctx, question=question, compare=compare_ctx)

    valid_citations, invalid_citations = filter_citations(structured.cited_record_ids, allowed_ids)

    db.add(
        AuditEvent(
            action="ai_query" if question else "ai_explain",
            resource_type="investigation",
            resource_id=investigation_id,
            details={
                "ai_mode": ai_mode,
                "model": model_used,
                "compare_investigation_id": compare_investigation_id,
                "valid_citations": len(valid_citations),
                "filtered_invalid_citations": len(invalid_citations),
            },
            created_at=_utcnow_naive(),
        )
    )
    db.commit()

    return AiResponse(
        investigation_id=inv.id,
        compare_investigation_id=compare_investigation_id,
        batch_id=inv.batch_id,
        ai_mode=ai_mode,  # type: ignore[arg-type]
        model=model_used,
        fallback_reason=fallback_reason,
        summary=_sanitize_no_confirmed(structured.summary),
        key_findings=[_sanitize_no_confirmed(f) for f in structured.key_findings],
        cited_record_ids=valid_citations,
        filtered_invalid_citations=invalid_citations,
        limitations=[_sanitize_no_confirmed(l) for l in structured.limitations],
        recommended_checks=[_sanitize_no_confirmed(c) for c in structured.recommended_checks],
        engineering_disclaimer=ENGINEERING_DISCLAIMER,
    )
