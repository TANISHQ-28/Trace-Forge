# TRACEFORGE — Product Requirements Document (PRD)

**Event:** HACKDAY 2.0 | **Problem Code:** IND06  
**Build Mode:** Solo-developer build + separate QA/testing workflow (1 teammate)  
**Workspace Mode (P0):** Single-Plant Workspace Mode (authentication intentionally deferred out of P0)

## 1. Problem Statement
Discrete manufacturing plants generate fragmented genealogy records across raw material suppliers, heat-treatment furnaces, assembly machines, and end-of-line quality inspections. When a batch fails QA, engineers spend hours cross-referencing spreadsheets and SCADA logs to isolate the root cause—and often miss compounding multi-factor deviations or missing records.

## 2. Vision & Core Value
**TRACEFORGE** is an Industrial Editorial Dark root-cause intelligence workbench that ingests batch genealogy, runs deterministic spec-compliance and causal attribution checks, visualizes upstream-to-downstream lineage graphs, and surfaces evidence-backed findings without black-box hallucinations.

## 3. Target Users
- **Manufacturing Quality Engineer (Primary):** Investigates failed batches, inspects telemetry deviations, verifies supplier lot provenance, and exports corrective actions.
- **Plant Operations Lead (Secondary):** Monitors batch yield, equipment drift (`FR-02`, `MC-08`), and supplier lot quality (`SUP-05`).
- **QA / Test Teammate:** Validates deterministic seed scenarios, API contracts, edge cases (including missing records), and UI regressions against `TESTING.md`.

## 4. P0 Scope (Hackathon Core)
- **Single-Plant Workspace Mode:** No login wall or RBAC in P0 so judges and testers land directly in the live investigation workbench.
- **Deterministic Synthetic Dataset (`seed=42`):** 24 batches (`BT-2040` to `BT-2063`) with 5 canonical defective scenarios:
  - `BT-2048`: Furnace thermal overshoot (`FR-02`, `882°C` vs `850°C` upper spec)
  - `BT-2051`: Raw material hardness breach (`SUP-05`, `64.6 HRC` vs `58–62 HRC` spec)
  - `BT-2054`: Assembly over-pressure (`MC-08`, `14.6 bar` vs `12.0 bar` upper spec)
  - `BT-2058`: Multi-factor compounding defect (supplier hardness + furnace overshoot + assembly pressure)
  - `BT-2061`: Missing furnace record (flagged explicitly as `insufficient_evidence`, never fabricated)
- **Backend API (FastAPI + SQLAlchemy 2.0):** Dual-mode DB (SQLite local/pytest, Supabase PostgreSQL via `DATABASE_URL` in production), health check, idempotent seed bootstrap, and future investigation endpoints per `API_CONTRACT.md`.
- **Frontend UI (Vite + React 19 + TypeScript + Tailwind):**
  - Industrial Editorial Dark design tokens:
    - Canvas: `#101211`
    - Surface: `#181C19`
    - Elevated Surface / Border Accent: `#202622`
    - Signal Accent (Lime): `#C7F36B`
    - Typography: `Inter` (UI) + `IBM Plex Mono` (IDs, telemetry, timestamps, metrics)
  - Graph visualization (`@xyflow/react`), telemetry charts (`recharts`), icons (`lucide-react`), client schema validation (`zod`), data fetching (`@tanstack/react-query`), routing (`react-router-dom`).

## 5. Out of Scope for P0
- User authentication / SSO / multi-tenant plant isolation.
- Live PLC/OPC-UA streaming ingestion.
- Automated write-back to MES/ERP systems.
- LLM-only root cause guessing without deterministic evidence backing.

## 6. Success Criteria
- Clean clone -> backend venv install -> `pytest -v` passes.
- Clean frontend `npm run build` succeeds with zero TypeScript/Vite errors.
- Seeded database is 100% deterministic (`seed=42`) and idempotent across repeated runs.
- All 5 defective scenarios are queryable with unambiguous evidence trails (and `BT-2061` explicitly reports missing furnace evidence).
