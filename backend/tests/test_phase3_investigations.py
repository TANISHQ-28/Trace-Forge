from collections.abc import Generator
from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.database.session import build_engine, get_db, init_db
from app.main import app
from app.models.entities import (
    AssemblyRun,
    AuditEvent,
    Batch,
    FurnaceRun,
    InspectionResult,
    RawMaterialLot,
)
from app.services.anomaly.detector import run_anomaly_detection
from app.services.correlation.correlator import correlate_batches
from app.services.ingestion.demo_seed import seed_demo_data


@pytest.fixture()
def phase3_client(tmp_path: Path) -> Generator[tuple[TestClient, sessionmaker[Session]], None, None]:
    db_file = tmp_path / "test_phase3.db"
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


def test_single_factor_scenarios_high_priority(phase3_client: tuple[TestClient, sessionmaker[Session]]) -> None:
    client, _ = phase3_client

    for batch_id, expected_stage, expected_entity in (
        ("BT-2048", "furnace", "FR-02"),
        ("BT-2051", "raw_material", "SUP-05"),
        ("BT-2054", "assembly", "MC-08"),
    ):
        res = client.post("/api/v1/investigations", json={"batch_id": batch_id})
        assert res.status_code == 201
        body = res.json()
        assert body["batch_id"] == batch_id
        assert body["priority_tier"] == "high"
        assert body["priority_tier"] != "confirmed"
        assert len(body["candidates"]) >= 1
        top = body["candidates"][0]
        assert top["rank"] == 1
        assert top["stage"] == expected_stage
        assert top["entity_id"] == expected_entity
        assert 0.0 <= top["score"] <= 100.0
        assert "spec_breach_score" in top["score_breakdown"]
        assert "contradictory_penalty" in top["score_breakdown"]
        assert top["ranking_explanation"]

        # Verify graph & evidence endpoints
        g = client.get(f"/api/v1/investigations/{body['id']}/graph")
        assert g.status_code == 200
        g_body = g.json()
        assert len(g_body["nodes"]) >= 5
        assert len(g_body["edges"]) >= 4

        ev = client.get(f"/api/v1/investigations/{body['id']}/evidence")
        assert ev.status_code == 200
        assert ev.json()["count"] >= 1


def test_bt2058_multifactor_ranked_candidates(phase3_client: tuple[TestClient, sessionmaker[Session]]) -> None:
    client, _ = phase3_client
    res = client.post("/api/v1/investigations", json={"batch_id": "BT-2058"})
    assert res.status_code == 201
    body = res.json()
    assert len(body["candidates"]) == 3
    stages = {c["stage"] for c in body["candidates"]}
    assert stages == {"raw_material", "furnace", "assembly"}
    scores = [c["score"] for c in body["candidates"]]
    assert scores == sorted(scores, reverse=True)
    ranks = [c["rank"] for c in body["candidates"]]
    assert ranks == [1, 2, 3]


def test_bt2061_missing_furnace_guardrail_and_dashed_graph_node(
    phase3_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, _ = phase3_client
    res = client.post("/api/v1/investigations", json={"batch_id": "BT-2061"})
    assert res.status_code == 201
    body = res.json()
    assert body["priority_tier"] == "insufficient_evidence"
    assert body["status"] == "insufficient_evidence"
    assert body["priority_tier"] != "confirmed"
    assert len(body["missing_evidence"]) == 1
    assert "furnace" in body["missing_evidence"][0].lower()

    ev = client.get(f"/api/v1/investigations/{body['id']}/evidence").json()
    assert any(e["evidence_type"] == "missing" and e["stage"] == "furnace" for e in ev["evidence_links"])

    g = client.get(f"/api/v1/investigations/{body['id']}/graph").json()
    missing_nodes = [n for n in g["nodes"] if n["type"] == "missing_stage"]
    assert len(missing_nodes) == 1
    assert "dashed" in missing_nodes[0]["style"]["border"]


def test_contradictory_evidence_attachment_and_penalty(
    phase3_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, SessionCls = phase3_client

    baseline = client.post("/api/v1/investigations", json={"batch_id": "BT-2048"}).json()
    base_score = baseline["candidates"][0]["score"]
    assert baseline["contradictory_evidence_count"] == 0

    # Insert a PASSING batch on FR-02 with worse temperature (885.0 C vs 882.0 C)
    now = datetime(2026, 11, 20, 8, 0, tzinfo=timezone.utc).replace(tzinfo=None)
    with SessionCls() as db:
        db.add(
            RawMaterialLot(
                lot_code="LOT-CONTRA-1",
                supplier_id="SUP-01",
                hardness_hrc=60.0,
                received_at=now,
            )
        )
        db.add(
            Batch(
                id="BT-9001",
                product_code="AXLE-740",
                lot_code="LOT-CONTRA-1",
                quantity=100,
                status="pass",
                evidence_status="complete",
                scenario_tag=None,
                created_at=now,
            )
        )
        db.flush()
        db.add(
            FurnaceRun(
                batch_id="BT-9001",
                machine_id="FR-02",
                peak_temp_c=885.0,
                target_temp_c=840.0,
                dwell_minutes=60,
                recorded_at=now,
            )
        )
        db.add(
            AssemblyRun(
                batch_id="BT-9001",
                machine_id="MC-07",
                peak_pressure_bar=11.0,
                target_pressure_bar=11.2,
                cycle_time_s=42.0,
                recorded_at=now,
            )
        )
        db.add(
            InspectionResult(
                batch_id="BT-9001",
                passed=True,
                defect_code=None,
                measured_defect_rate_pct=0.2,
                notes="Passed despite elevated FR-02 temp.",
                inspected_at=now,
            )
        )
        db.commit()

    after = client.post("/api/v1/investigations", json={"batch_id": "BT-2048"}).json()
    new_score = after["candidates"][0]["score"]
    assert after["contradictory_evidence_count"] >= 1
    assert after["candidates"][0]["score_breakdown"]["contradictory_penalty"] < 0
    assert new_score < base_score
    assert any(
        e["evidence_type"] == "contradictory" and e["reference_batch_id"] == "BT-9001"
        for e in after["evidence_links"]
    )


def test_live_rule_rescoring_and_validation(phase3_client: tuple[TestClient, sessionmaker[Session]]) -> None:
    client, SessionCls = phase3_client

    rules_res = client.get("/api/v1/settings/rules")
    assert rules_res.status_code == 200
    assert rules_res.json()["count"] >= 10

    # Invalid update: min >= max
    bad = client.put(
        "/api/v1/settings/rules",
        json={"rules": [{"rule_key": "furnace_temp_min", "value": 900.0}]},
    )
    assert bad.status_code == 400
    assert bad.json()["error"] == "http_400"

    # Baseline investigation on BT-2054
    before = client.post("/api/v1/investigations", json={"batch_id": "BT-2054"}).json()
    before_score = before["candidates"][0]["score"]

    # Lower spec_breach weight and raise high threshold -> live re-scoring changes score & tier
    upd = client.put(
        "/api/v1/settings/rules",
        json={
            "rules": [
                {"rule_key": "weight_spec_breach", "value": 10.0},
                {"rule_key": "tier_high_min", "value": 90.0},
            ]
        },
    )
    assert upd.status_code == 200

    after = client.post("/api/v1/investigations", json={"batch_id": "BT-2054"}).json()
    after_score = after["candidates"][0]["score"]
    assert after_score < before_score
    assert after["priority_tier"] != "high"

    # Verify audit events written
    with SessionCls() as db:
        actions = {ev.action for ev in db.scalars(select(AuditEvent)).all()}
        assert "update_rules" in actions
        assert "create_investigation" in actions
