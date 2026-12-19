from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.database.session import build_engine, get_db, init_db
from app.main import app
from app.models.entities import Batch
from app.services.ingestion.demo_seed import seed_demo_data


@pytest.fixture()
def seeded_client(tmp_path: Path) -> Generator[tuple[TestClient, sessionmaker[Session]], None, None]:
    db_file = tmp_path / "test_traceforge.db"
    test_engine = build_engine(f"sqlite:///{db_file}")
    init_db(test_engine)
    TestingSession = sessionmaker(bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False)

    with TestingSession() as db:
        result = seed_demo_data(db, seed=42)
        assert result["seeded"] is True
        # Idempotency check
        second = seed_demo_data(db, seed=42)
        assert second["seeded"] is False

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


def test_health_endpoint(seeded_client: tuple[TestClient, sessionmaker[Session]]) -> None:
    client, _ = seeded_client
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["workspace_mode"] == "single-plant"


def test_seed_contains_24_batches_and_5_defective(seeded_client: tuple[TestClient, sessionmaker[Session]]) -> None:
    client, _ = seeded_client
    all_res = client.get("/api/v1/batches")
    assert all_res.status_code == 200
    all_body = all_res.json()
    assert all_body["count"] == 24
    ids = [b["id"] for b in all_body["batches"]]
    assert ids[0] == "BT-2040"
    assert ids[-1] == "BT-2063"

    defective_res = client.get("/api/v1/batches?status=defective")
    assert defective_res.status_code == 200
    defective_body = defective_res.json()
    assert defective_body["count"] == 5
    defective_ids = {b["id"] for b in defective_body["batches"]}
    assert defective_ids == {"BT-2048", "BT-2051", "BT-2054", "BT-2058", "BT-2061"}


def test_canonical_defective_scenarios(seeded_client: tuple[TestClient, sessionmaker[Session]]) -> None:
    client, _ = seeded_client

    # BT-2048: Furnace thermal overshoot (FR-02, 882C vs 850C)
    b2048 = client.get("/api/v1/batches/BT-2048").json()
    assert b2048["furnace_run"]["machine_id"] == "FR-02"
    assert b2048["furnace_run"]["peak_temp_c"] == 882.0
    assert b2048["evidence_status"] == "complete"
    assert b2048["findings"][0]["entity_id"] == "FR-02"

    # BT-2051: Raw material hardness breach (SUP-05, 64.6 HRC vs 58-62)
    b2051 = client.get("/api/v1/batches/BT-2051").json()
    assert b2051["raw_material_lot"]["supplier_id"] == "SUP-05"
    assert b2051["raw_material_lot"]["hardness_hrc"] == 64.6
    assert b2051["findings"][0]["entity_id"] == "SUP-05"

    # BT-2054: Assembly over-pressure (MC-08, 14.6 bar vs 12.0)
    b2054 = client.get("/api/v1/batches/BT-2054").json()
    assert b2054["assembly_run"]["machine_id"] == "MC-08"
    assert b2054["assembly_run"]["peak_pressure_bar"] == 14.6
    assert b2054["findings"][0]["entity_id"] == "MC-08"

    # BT-2058: Multi-factor compounding defect
    b2058 = client.get("/api/v1/batches/BT-2058").json()
    factor_types = {f["factor_type"] for f in b2058["findings"]}
    assert factor_types == {"raw_material", "furnace", "assembly"}
    assert len(b2058["findings"]) == 3

    # BT-2061: Missing furnace record (insufficient evidence)
    b2061 = client.get("/api/v1/batches/BT-2061").json()
    assert b2061["furnace_run"] is None
    assert b2061["evidence_status"] == "insufficient_evidence"
    assert b2061["findings"][0]["factor_type"] == "missing_record"


def test_deterministic_seed_matches_across_fresh_dbs(tmp_path: Path) -> None:
    def run_seed(name: str) -> list[tuple[str, str, float]]:
        eng = build_engine(f"sqlite:///{tmp_path / name}")
        init_db(eng)
        Sess = sessionmaker(bind=eng, autoflush=False, autocommit=False, expire_on_commit=False)
        with Sess() as db:
            seed_demo_data(db, seed=42)
            rows = db.scalars(select(Batch).order_by(Batch.id.asc())).all()
            snapshot = [(r.id, r.lot_code, r.quantity) for r in rows]
        eng.dispose()
        return snapshot

    assert run_seed("a.db") == run_seed("b.db")


def test_unknown_batch_returns_404(seeded_client: tuple[TestClient, sessionmaker[Session]]) -> None:
    client, _ = seeded_client
    res = client.get("/api/v1/batches/BT-9999")
    assert res.status_code == 404
