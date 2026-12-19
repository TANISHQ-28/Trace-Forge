from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.database.session import build_engine, get_db, init_db
from app.main import app
from app.models.entities import AuditEvent
from app.services.ai.assistant import filter_citations
from app.services.anomaly.detector import run_anomaly_detection
from app.services.correlation.correlator import correlate_batches
from app.services.ingestion.demo_seed import seed_demo_data


@pytest.fixture()
def phase5_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[tuple[TestClient, sessionmaker[Session]], None, None]:
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()

    db_file = tmp_path / "test_phase5.db"
    test_engine = build_engine(f"sqlite:///{db_file}")
    init_db(test_engine)
    TestingSession = sessionmaker(bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False)

    with TestingSession() as db:
        seed_demo_data(db, seed=42)
        correlate_batches(db)
        run_anomaly_detection(db)

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, TestingSession
    app.dependency_overrides.clear()
    test_engine.dispose()
    get_settings.cache_clear()


def test_deterministic_fallback_when_gemini_key_empty(
    phase5_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, SessionCls = phase5_client
    inv = client.post("/api/v1/investigations", json={"batch_id": "BT-2048"}).json()

    res = client.post("/api/v1/ai/explain", json={"investigation_id": inv["id"]})
    assert res.status_code == 200
    body = res.json()
    assert body["ai_mode"] == "deterministic"
    assert "not configured" in (body["fallback_reason"] or "").lower()
    assert "confirmed" not in body["summary"].lower() or "unconfirmed" in body["summary"].lower()
    assert inv["id"] in body["cited_record_ids"]
    assert "BT-2048" in body["cited_record_ids"]
    assert body["engineering_disclaimer"]

    with SessionCls() as db:
        actions = {ev.action for ev in db.scalars(select(AuditEvent)).all()}
        assert "ai_explain" in actions


def test_citation_filtering_strips_ungrounded_ids() -> None:
    allowed = {"INV-1234", "BT-2048", "FR-02", "THERMAL_OVERSHOOT"}
    valid, invalid = filter_citations(
        ["INV-1234", "FR-02", "FAKE-9999", "HALLUCINATED-ID", "FR-02"],
        allowed,
    )
    assert valid == ["INV-1234", "FR-02"]
    assert invalid == ["FAKE-9999", "HALLUCINATED-ID"]


def test_ai_query_compare_two_investigations(
    phase5_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, SessionCls = phase5_client
    inv_a = client.post("/api/v1/investigations", json={"batch_id": "BT-2048"}).json()
    inv_b = client.post("/api/v1/investigations", json={"batch_id": "BT-2061"}).json()

    res = client.post(
        "/api/v1/ai/query",
        json={
            "investigation_id": inv_a["id"],
            "compare_investigation_id": inv_b["id"],
            "question": "Compare root-cause evidence between these two batches.",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["ai_mode"] == "deterministic"
    assert body["compare_investigation_id"] == inv_b["id"]
    assert "BT-2048" in body["summary"]
    assert "BT-2061" in body["summary"]
    assert inv_a["id"] in body["cited_record_ids"]
    assert inv_b["id"] in body["cited_record_ids"]

    with SessionCls() as db:
        actions = {ev.action for ev in db.scalars(select(AuditEvent)).all()}
        assert "ai_query" in actions


def test_report_generation_11_sections_and_valid_pdf_bytes(
    phase5_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, SessionCls = phase5_client
    inv = client.post("/api/v1/investigations", json={"batch_id": "BT-2058"}).json()

    gen = client.post("/api/v1/reports/generate", json={"investigation_id": inv["id"]})
    assert gen.status_code == 201
    report = gen.json()
    assert report["is_synthetic_demo"] is True
    assert "SYNTHETIC DEMO" in report["synthetic_disclosure"]
    assert len(report["sections"]) == 11
    expected_sections = {
        "executive_summary",
        "batch_profile",
        "timeline_and_coverage",
        "anomaly_summary",
        "ranked_candidates",
        "score_breakdown_table",
        "supporting_evidence",
        "contradictory_evidence",
        "missing_evidence_and_limitations",
        "recommended_next_checks",
        "audit_and_rules_snapshot",
    }
    assert set(report["sections"].keys()) == expected_sections

    # List & Detail endpoints
    listing = client.get("/api/v1/reports")
    assert listing.status_code == 200
    assert listing.json()["count"] == 1

    detail = client.get(f"/api/v1/reports/{report['id']}")
    assert detail.status_code == 200

    # Valid PDF download
    pdf_res = client.get(f"/api/v1/reports/{report['id']}/pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-")
    assert len(pdf_res.content) > 1000

    with SessionCls() as db:
        actions = {ev.action for ev in db.scalars(select(AuditEvent)).all()}
        assert "generate_report" in actions


def test_pdf_for_missing_furnace_batch_bt2061(
    phase5_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, _ = phase5_client
    inv = client.post("/api/v1/investigations", json={"batch_id": "BT-2061"}).json()
    report = client.post("/api/v1/reports/generate", json={"investigation_id": inv["id"]}).json()
    assert report["priority_tier"] == "insufficient_evidence"
    assert report["is_synthetic_demo"] is True

    pdf_res = client.get(f"/api/v1/reports/{report['id']}/pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF-")
