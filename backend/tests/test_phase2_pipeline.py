from collections.abc import Generator
import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.database.session import build_engine, get_db, init_db
from app.main import app
from app.models.entities import AuditEvent, StageRecord
from app.services.anomaly.detector import run_anomaly_detection
from app.services.correlation.correlator import correlate_batches
from app.services.ingestion.demo_seed import seed_demo_data


@pytest.fixture()
def phase2_client(tmp_path: Path) -> Generator[tuple[TestClient, sessionmaker[Session]], None, None]:
    db_file = tmp_path / "test_phase2.db"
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


def test_csv_upload_partial_ingestion_and_audit(phase2_client: tuple[TestClient, sessionmaker[Session]]) -> None:
    client, SessionCls = phase2_client
    csv_content = (
        "batch_id,machine_id,peak_temp_c,target_temp_c,dwell_minutes,recorded_at\n"
        "BT-3001,FR-01,842.5,840.0,60,2026-11-10T10:30:00Z\n"
        "BT-3002,FR-02,not-a-number,840.0,55,2026-11-10T11:00:00Z\n"
        "BT-3003,FR-03,839.0,840.0,58,bad-timestamp\n"
        "BT-3001,FR-01,842.5,840.0,60,2026-11-10T10:30:00Z\n"
    ).encode("utf-8")

    expected_hash = hashlib.sha256(csv_content).hexdigest()
    res = client.post(
        "/api/v1/datasets/upload",
        data={"stage": "furnace", "name": "Furnace Upload Test"},
        files={"file": ("furnace_batch.csv", csv_content, "text/csv")},
    )
    assert res.status_code == 201
    body = res.json()
    assert body["sha256_hash"] == expected_hash
    assert body["total_rows"] == 4
    assert body["valid_rows"] == 1
    assert body["invalid_rows"] == 2
    assert body["duplicate_rows"] == 1
    assert body["status"] == "partial"
    assert body["partial_ingestion"] is True
    assert len(body["validation_errors"]) == 3

    # Verify raw_payload preserved and timestamp normalized to UTC naive
    with SessionCls() as db:
        rec = db.scalar(select(StageRecord).where(StageRecord.batch_id == "BT-3001"))
        assert rec is not None
        assert rec.raw_payload["recorded_at"] == "2026-11-10T10:30:00Z"
        assert rec.event_timestamp.year == 2026
        assert rec.event_timestamp.hour == 10

    detail = client.get(f"/api/v1/datasets/{body['id']}")
    assert detail.status_code == 200
    assert detail.json()["sha256_hash"] == expected_hash


def test_json_upload_with_timezone_offset_and_cross_upload_dedup(
    phase2_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, SessionCls = phase2_client
    rows = [
        {
            "batch_id": "BT-3010",
            "supplier_id": "SUP-01",
            "hardness_hrc": 60.2,
            "lot_code": "LOT-3010",
            "received_at": "2026-11-11T15:30:00+05:30",
        }
    ]
    payload = json.dumps(rows).encode("utf-8")

    first = client.post(
        "/api/v1/datasets/upload",
        data={"stage": "raw_material"},
        files={"file": ("raw_lots.json", payload, "application/json")},
    )
    assert first.status_code == 201
    assert first.json()["valid_rows"] == 1
    assert first.json()["duplicate_rows"] == 0
    assert first.json()["status"] == "completed"

    # +05:30 normalized to UTC -> 10:00
    with SessionCls() as db:
        rec = db.scalar(select(StageRecord).where(StageRecord.batch_id == "BT-3010"))
        assert rec is not None
        assert rec.event_timestamp.hour == 10
        assert rec.event_timestamp.minute == 0

    # Re-upload identical file -> duplicate caught
    second = client.post(
        "/api/v1/datasets/upload",
        data={"stage": "raw_material"},
        files={"file": ("raw_lots.json", payload, "application/json")},
    )
    assert second.status_code == 201
    assert second.json()["valid_rows"] == 0
    assert second.json()["duplicate_rows"] == 1


def test_seed_demo_idempotency_and_reset_audit(phase2_client: tuple[TestClient, sessionmaker[Session]]) -> None:
    client, SessionCls = phase2_client

    # Already seeded -> seeded should be False
    res_again = client.post("/api/v1/datasets/seed-demo")
    assert res_again.status_code == 200
    assert res_again.json()["seeded"] is False
    assert res_again.json()["batches"] == 24

    # Reset workspace
    reset_res = client.post("/api/v1/datasets/reset")
    assert reset_res.status_code == 200
    assert reset_res.json()["reset"] is True
    assert reset_res.json()["deleted_counts"]["batches"] == 24

    # Verify audit event written
    with SessionCls() as db:
        actions = [ev.action for ev in db.scalars(select(AuditEvent).order_by(AuditEvent.id.asc())).all()]
        assert "seed_demo" in actions
        assert "reset_workspace" in actions

    # Re-seed cleanly -> seeded should be True
    reseed_res = client.post("/api/v1/datasets/seed-demo")
    assert reseed_res.status_code == 200
    assert reseed_res.json()["seeded"] is True
    assert reseed_res.json()["batches"] == 24


def test_batch_timeline_bt2061_missing_furnace_stage(phase2_client: tuple[TestClient, sessionmaker[Session]]) -> None:
    client, _ = phase2_client
    res = client.get("/api/v1/batches/BT-2061/timeline")
    assert res.status_code == 200
    body = res.json()
    assert body["batch_id"] == "BT-2061"
    assert body["evidence_status"] == "insufficient_evidence"
    assert body["missing_stages"] == ["furnace"]
    stages = {item["stage"]: item for item in body["timeline"]}
    assert stages["raw_material"]["status"] == "recorded"
    assert stages["furnace"]["status"] == "missing"
    assert stages["assembly"]["status"] == "recorded"
    assert stages["quality_control"]["status"] == "recorded"


def test_anomaly_detection_canonical_scenarios(phase2_client: tuple[TestClient, sessionmaker[Session]]) -> None:
    client, _ = phase2_client

    # BT-2048: furnace FR-02 thermal overshoot
    a2048 = client.get("/api/v1/anomalies?batch_id=BT-2048").json()["anomalies"]
    assert any(a["anomaly_code"] == "THERMAL_OVERSHOOT" and a["entity_id"] == "FR-02" and a["z_score"] is not None for a in a2048)

    # BT-2051: raw_material SUP-05 hardness breach
    a2051 = client.get("/api/v1/anomalies?batch_id=BT-2051").json()["anomalies"]
    assert any(a["anomaly_code"] == "HARDNESS_HIGH_BREACH" and a["entity_id"] == "SUP-05" for a in a2051)

    # BT-2054: assembly MC-08 over-pressure
    a2054 = client.get("/api/v1/anomalies?batch_id=BT-2054").json()["anomalies"]
    assert any(a["anomaly_code"] == "OVER_PRESSURE" and a["entity_id"] == "MC-08" for a in a2054)

    # BT-2058: multi-factor compounding defect (all 3 stages flagged)
    a2058 = client.get("/api/v1/anomalies?batch_id=BT-2058").json()["anomalies"]
    stages_2058 = {a["stage"] for a in a2058}
    assert {"raw_material", "furnace", "assembly"}.issubset(stages_2058)

    # BT-2061: explicit missing stage anomaly
    a2061 = client.get("/api/v1/anomalies?batch_id=BT-2061").json()["anomalies"]
    assert any(a["detection_method"] == "missing_stage" and a["stage"] == "furnace" for a in a2061)

    # Detail endpoint check
    first_id = a2048[0]["id"]
    detail = client.get(f"/api/v1/anomalies/{first_id}")
    assert detail.status_code == 200
    assert detail.json()["explanation"]


def test_analytics_overview_and_error_envelope(phase2_client: tuple[TestClient, sessionmaker[Session]]) -> None:
    client, _ = phase2_client
    res = client.get("/api/v1/analytics/overview")
    assert res.status_code == 200
    body = res.json()
    assert body["total_batches"] == 24
    assert body["defective_batches"] == 5
    assert body["passing_batches"] == 19
    assert body["insufficient_evidence_batches"] == 1
    assert body["total_anomalies"] >= 7
    assert len(body["stage_coverage"]) == 4
    furnace_cov = next(item for item in body["stage_coverage"] if item["stage"] == "furnace")
    assert furnace_cov["missing_batches"] == 1

    # Consistent error envelope on 404
    missing = client.get("/api/v1/batches/BT-9999")
    assert missing.status_code == 404
    err = missing.json()
    assert err["error"] == "http_404"
    assert err["status_code"] == 404
    assert "not found" in err["detail"].lower()
