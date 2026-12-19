# TRACEFORGE — Implementation Plan

## Phase 1: Foundation & Contracts (Current)
- Establish documentation suite (`PROJECT_PRD`, `ARCHITECTURE`, `DATABASE_SCHEMA`, `API_CONTRACT`, `IMPLEMENTATION_PLAN`, `PROGRESS`, `TESTING`, `DEPLOYMENT`).
- Configure dual-mode SQLAlchemy 2.0 backend (`SQLite` local/pytest, `Supabase PostgreSQL` prod via `DATABASE_URL`).
- Implement relational schema in `backend/app/models/entities.py`.
- Implement deterministic `seed=42` generator in `backend/app/services/ingestion/demo_seed.py` covering `BT-2040` to `BT-2063` and all 5 defective scenarios.
- Build FastAPI entrypoint with `/health`, `/api/v1/batches`, `/api/v1/batches/{batch_id}` and idempotent startup seed.
- Write `backend/tests/test_phase1_smoke.py` and verify via `pytest -v`.
- Scaffold `frontend/` with Vite + React 19 + TypeScript + Tailwind CSS and core dependencies.
- Verify `npm run build`.

## Phase 2: Root-Cause Engine & Lineage API
- Implement deterministic anomaly detector service (`furnace`, `raw_material`, `assembly`, `missing_record`).
- Add `/api/v1/batches/{batch_id}/lineage` endpoint shaped for `@xyflow/react`.
- Add `/api/v1/analytics/overview` and CSV ingestion endpoint.
- Expand pytest coverage to validate causal scoring and graph integrity.

## Phase 3: Industrial Editorial Dark UI Workbench
- Batch explorer table with status/evidence filter pills and search.
- Interactive lineage graph view (`@xyflow/react`) highlighting root-cause edges in `#C7F36B` / alert amber / muted dashed for missing records.
- Telemetry deviation charts (`recharts`) comparing observed vs. spec limits.
- Explicit `INSUFFICIENT EVIDENCE` state card for `BT-2061`.

## Phase 4: QA Handoff, Polish & Deployment
- Teammate runs full QA checklist in `TESTING.md`.
- Deploy DB on Supabase, backend on Render, frontend on Vercel per `DEPLOYMENT.md`.
- End-to-end smoke check on deployed URLs.
