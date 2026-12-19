# TRACEFORGE — QA & Testing Workflow (`TESTING.md`)

This guide supports the separate QA/testing workflow for the teammate validating TRACEFORGE.

## 1. Local Backend Verification
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -v
```

*(On Windows systems where `python` points to the Microsoft Store alias, invoke your installed Python path directly to create `.venv`.)*

## 2. Local Frontend Verification
```powershell
cd frontend
npm install
npm run build
```

## 3. Canonical Seed Scenarios Checklist (`seed=42`)
Verify all 24 batches (`BT-2040` through `BT-2063`) are present and idempotent:

| Batch ID | Expected Status | Evidence Status | Expected Core Signal |
| :--- | :--- | :--- | :--- |
| `BT-2048` | `defective` | `complete` | Furnace `FR-02` thermal overshoot: `882.0°C` vs `850.0°C` spec |
| `BT-2051` | `defective` | `complete` | Raw material `SUP-05` hardness breach: `64.6 HRC` vs `58–62 HRC` spec |
| `BT-2054` | `defective` | `complete` | Assembly `MC-08` over-pressure: `14.6 bar` vs `12.0 bar` spec |
| `BT-2058` | `defective` | `complete` | Multi-factor compounding defect (multiple findings across supplier/furnace/assembly) |
| `BT-2061` | `defective` | `insufficient_evidence` | `furnace_run` is `null`; explicit `missing_record` finding present |
| Remaining 19 batches | `pass` | `complete` | All process metrics inside spec bounds |

## 4. API Smoke Checks
- `GET /health` returns HTTP `200` with `status: "ok"`.
- `GET /api/v1/batches` returns `count: 24`.
- `GET /api/v1/batches?status=defective` returns `count: 5`.
- `GET /api/v1/batches/BT-2061` returns `furnace_run: null` and `evidence_status: "insufficient_evidence"`.
- `GET /api/v1/batches/BT-9999` returns HTTP `404`.

---

## 5. Phase 2 QA Checklist (Backend Core Pipeline)

### Run Full Backend Suite
```powershell
backend\.venv\Scripts\pytest.exe -v backend
```
Expected: **11 passed, 0 failed** (1 non-blocking `StarletteDeprecationWarning` on `httpx` vs `httpx2`).

### Dataset Upload & Partial Ingestion Checks
- [ ] `POST /api/v1/datasets/upload` with `stage=furnace` CSV containing valid, malformed numeric, malformed timestamp, and duplicate rows returns HTTP `201`, `status: "partial"`, `partial_ingestion: true`, accurate `valid_rows`/`invalid_rows`/`duplicate_rows`, and row-level `validation_errors`.
- [ ] `GET /api/v1/datasets/{id}` returns the exact `sha256_hash` matching the uploaded file bytes.
- [ ] `POST /api/v1/datasets/upload` with `stage=raw_material` JSON containing timezone offsets (e.g. `+05:30`) stores normalized UTC timestamp in `stage_records` while preserving original `raw_payload`.
- [ ] Re-uploading the exact same JSON/CSV file flags rows as `duplicate_rows` without creating duplicate `stage_records`.

### Workspace Controls & Audit Checks
- [ ] `POST /api/v1/datasets/seed-demo` returns `seeded: false` when already seeded (idempotent).
- [ ] `POST /api/v1/datasets/reset` clears workspace data tables and writes a `reset_workspace` entry to `audit_events`.
- [ ] Calling `POST /api/v1/datasets/seed-demo` after reset returns `seeded: true`, `batches: 24`.

### Correlation, Timeline & Anomaly Checks
- [ ] `GET /api/v1/batches/BT-2061/timeline` returns `evidence_status: "insufficient_evidence"`, `missing_stages: ["furnace"]`, and an explicit `status: "missing"` event for `furnace`.
- [ ] `GET /api/v1/anomalies?batch_id=BT-2048` includes `THERMAL_OVERSHOOT` on `FR-02` with computed `z_score`, `deviation_value`, and `deviation_pct`.
- [ ] `GET /api/v1/anomalies?batch_id=BT-2051` includes `HARDNESS_HIGH_BREACH` on `SUP-05`.
- [ ] `GET /api/v1/anomalies?batch_id=BT-2054` includes `OVER_PRESSURE` on `MC-08`.
- [ ] `GET /api/v1/anomalies?batch_id=BT-2058` flags all 3 stages (`raw_material`, `furnace`, `assembly`).
- [ ] `GET /api/v1/anomalies?batch_id=BT-2061` includes `detection_method: "missing_stage"` on `furnace`.
- [ ] `GET /api/v1/analytics/overview` reports `total_batches: 24`, `defective_batches: 5`, `passing_batches: 19`, `insufficient_evidence_batches: 1`, and 4-stage coverage.
- [ ] `GET /api/v1/batches/BT-9999` returns HTTP `404` with consistent error envelope (`error`, `detail`, `status_code`).

---

## 6. Phase 3 QA Checklist (Root-Cause Engine, Evidence & Graph API)

### Run Full Backend Suite
```powershell
backend\.venv\Scripts\pytest.exe -v backend
```
Expected: **16 passed, 0 failed** (1 non-blocking `StarletteDeprecationWarning`).

### Root-Cause Investigations & Guardrails
- [ ] `POST /api/v1/investigations` with `{"batch_id": "BT-2048"}` returns HTTP `201`, `priority_tier: "high"` (never `"confirmed"`), top candidate `FR-02` (`furnace`), itemized `score_breakdown`, and `ranking_explanation`.
- [ ] `POST /api/v1/investigations` with `{"batch_id": "BT-2051"}` ranks `SUP-05` (`raw_material`) #1 with `priority_tier: "high"`.
- [ ] `POST /api/v1/investigations` with `{"batch_id": "BT-2054"}` ranks `MC-08` (`assembly`) #1 with `priority_tier: "high"`.
- [ ] `POST /api/v1/investigations` with `{"batch_id": "BT-2058"}` returns 3 ranked candidates across `raw_material`, `furnace`, and `assembly` sorted descending by `score`.
- [ ] `POST /api/v1/investigations` with `{"batch_id": "BT-2061"}` returns `priority_tier: "insufficient_evidence"`, `status: "insufficient_evidence"`, explicit `missing_evidence` referencing `furnace`, and a `missing` evidence link.

### Investigation Graph & Evidence Links
- [ ] `GET /api/v1/investigations/{id}/graph` returns deterministic layered React Flow `nodes` and `edges` across batch, stage records, anomalies, candidates, and evidence links.
- [ ] On `BT-2061`, the graph contains a `missing_stage` node with dashed border styling (`border: "1px dashed #F59E0B"`).
- [ ] `GET /api/v1/investigations/{id}/evidence` returns supporting, contradictory (if applicable), and missing evidence links.

### Contradictory Evidence & Live Rule Re-scoring
- [ ] Adding a passing batch on `FR-02` with temp >= `BT-2048` (`882.0°C`) attaches `contradictory` evidence and reduces the candidate score via `contradictory_penalty`.
- [ ] `GET /api/v1/settings/rules` returns default weights and thresholds.
- [ ] `PUT /api/v1/settings/rules` rejects invalid ranges (`min >= max`) with HTTP `400` and consistent error envelope (`error: "http_400"`).
- [ ] Valid `PUT /api/v1/settings/rules` changes immediately affect subsequent `POST /api/v1/investigations` scores/tiers and log an `update_rules` entry in `audit_events`.

---

## 7. Phase 4 QA Checklist (Frontend Workspaces)

### Build & Regression Checks
```powershell
frontend\node_modules\.bin\tsc.cmd -p frontend\tsconfig.json --noEmit
npm --prefix frontend run build
backend\.venv\Scripts\pytest.exe -v backend
```
Expected: `tsc` exits `0`, Vite build succeeds, pytest reports **16 passed, 0 failed**.

### Local End-to-End UI Checks
Start backend (`uvicorn app.main:app --port 8000` in `backend/`) and frontend (`npm run dev` in `frontend/`):
- [ ] Top bar shows live `API Online (sqlite)` health indicator (and cleanly shows `API Unreachable` if backend is stopped).
- [ ] Mobile viewport (`< 1024px`) opens/closes the responsive navigation drawer cleanly.
- [ ] `/dashboard`: KPI strip, defective queue (`BT-2048`, `BT-2051`, `BT-2054`, `BT-2058`, `BT-2061`), and 4-stage coverage bars render live API data; `DEMO SEED · 42` label is visible.
- [ ] `/datasets`: Upload a CSV/JSON file, verify SHA-256 and `V/I/D` counts; test `SEED DEMO (SEED=42)` idempotency and `RESET WORKSPACE`.
- [ ] `/batches` & `/batches/:batchId`: Filter by `defective` / `insufficient_evidence`; open `BT-2061` and verify dashed `furnace` missing stage card.
- [ ] `/investigations` & `/investigations/:investigationId`:
  - [ ] Run investigation on `BT-2048`, `BT-2051`, `BT-2054`, `BT-2058`, and `BT-2061`.
  - [ ] React Flow graph renders layered nodes/edges directly from `/api/v1/investigations/{id}/graph` with pan/zoom Controls.
  - [ ] `BT-2061` highlights the dashed amber `missing_stage` node and shows the `Insufficient Evidence Guardrail Active` banner.
  - [ ] Clicking a graph node OR selecting from the mobile-friendly `Inspect Node` dropdown opens the node/evidence inspector drawer.
  - [ ] Candidate cards display itemized `score_breakdown` (`spec_breach_score`, `deviation_score`, `zscore_score`, `recurrence_score`, `contradictory_penalty`, `final_score`) and any `contradictory_evidence`.
- [ ] `/evidence`, `/analytics`, `/reports` (JSON export), and `/settings` (live rule updates + `400` validation banner for `min >= max`) work cleanly.

---

## 8. Phase 5 QA Checklist (Grounded AI Assistant & ReportLab PDF Reports)

### Build & Regression Checks
```powershell
backend\.venv\Scripts\pytest.exe -v backend
frontend\node_modules\.bin\tsc.cmd -p frontend\tsconfig.json --noEmit
npm --prefix frontend run build
```
Expected: **21 passed, 0 failed, 0 warnings**; `tsc` exits `0`; Vite build succeeds.

### Grounded AI Assistant Checks (`/investigations/:id`)
- [ ] With `GEMINI_API_KEY` unset, clicking `EXPLAIN INVESTIGATION` returns `ai_mode: "deterministic"` with the amber badge, fallback reason, cited record IDs, and engineering review disclaimer.
- [ ] Asking a grounded question (e.g. `Why is furnace evidence missing?` on `BT-2061`) surfaces the missing furnace evidence explicitly without fabricating values.
- [ ] Selecting a second investigation in `Optional: compare with…` and clicking `ASK AI` compares both investigations and cites IDs from both.
- [ ] AI prose never marks hypotheses as `"confirmed"`.
- [ ] `ai_explain` and `ai_query` events are recorded in `audit_events`.

### ReportLab PDF Reports Checks (`/reports`)
- [ ] Selecting an investigation and clicking `GENERATE REPORT` creates a persisted `InvestigationReport` snapshot with all 11 required sections.
- [ ] Demo batches (`BT-2040`–`BT-2063`) display the `SYNTHETIC DEMO` badge and synthetic disclosure banner in both the UI preview and generated PDF.
- [ ] Clicking `PDF` / `DOWNLOAD PDF` (`GET /api/v1/reports/{id}/pdf`) returns `Content-Type: application/pdf` with valid `%PDF-` bytes and watermark/banner.
- [ ] `generate_report` event is recorded in `audit_events`.

---

## 9. Phase 6 QA Checklist (Deployment Configs & Live E2E Smoke)

### Deployment & Repo Hygiene
- [ ] `render.yaml` configures `healthCheckPath: /api/v1/health` and `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- [ ] `frontend/vercel.json` contains SPA fallback rewrite `/(.*) -> /index.html`.
- [ ] `git status` confirms no `.env`, `backend/.venv`, `*.db`, `*.sqlite3`, `node_modules`, or API keys are tracked.

### Live API E2E Smoke Flow
- [ ] `GET /api/v1/health` -> HTTP `200`, `status: "ok"`.
- [ ] `POST /api/v1/datasets/seed-demo` -> seeds 24 batches (`seed=42`).
- [ ] `GET /api/v1/batches` -> `count: 24`.
- [ ] `POST /api/v1/investigations` for `BT-2048` (`priority_tier: "high"`, `FR-02`) and `BT-2061` (`priority_tier: "insufficient_evidence"`, missing `furnace`).
- [ ] `POST /api/v1/ai/explain` -> HTTP `200`, valid citations, engineering disclaimer.
- [ ] `POST /api/v1/reports/generate` -> HTTP `201`, 11 sections persisted.
- [ ] `GET /api/v1/reports/{id}/pdf` -> HTTP `200`, `application/pdf`, starts with `%PDF-`.
- [ ] `POST /api/v1/datasets/reset` -> `POST /api/v1/datasets/seed-demo` restores clean baseline.
