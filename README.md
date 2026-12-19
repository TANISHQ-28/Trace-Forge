# TRACEFORGE

**HACKDAY 2.0 | Problem Code: IND06**  
Deterministic Batch Genealogy, Root-Cause Investigation & Grounded Evidence Workbench.

> **Workspace Mode (P0):** Single-Plant Workspace Mode (authentication deferred out of P0).  
> **Synthetic Data Notice:** Demo batches `BT-2040`–`BT-2063` are deterministically generated (`seed=42`) for demonstration and QA.  
> **Non-Autonomous Disclaimer:** All scores, graphs, and AI narratives are decision-support hypotheses requiring physical engineering review—never auto-labeled `"confirmed"`.

---

## Architecture

```mermaid
flowchart LR
    UI["Frontend: React 19 + Vite + Tailwind\n(Vercel)"]
    API["Backend: FastAPI + SQLAlchemy 2.0\n(Render)"]
    DB[("SQLite (Local/QA)\nSupabase PostgreSQL (Prod)")]
    AI["Gemini API (google-genai)\n+ Deterministic Fallback"]
    PDF["ReportLab PDF Exporter\n11-Section Snapshot"]

    UI -->|HTTPS JSON| API
    API --> DB
    API --> AI
    API --> PDF
```

## Entity-Relationship Diagram

```mermaid
erDiagram
    SUPPLIERS ||--o{ RAW_MATERIAL_LOTS : supplies
    RAW_MATERIAL_LOTS ||--o{ BATCHES : feeds
    BATCHES ||--o| FURNACE_RUNS : heat_treated_in
    BATCHES ||--o| ASSEMBLY_RUNS : assembled_in
    BATCHES ||--o| INSPECTION_RESULTS : inspected_by
    BATCHES ||--o{ INVESTIGATION_FINDINGS : flagged_in
    DATASETS ||--o{ STAGE_RECORDS : contains
    INVESTIGATIONS ||--o{ INVESTIGATION_CANDIDATES : ranks
    INVESTIGATIONS ||--o{ EVIDENCE_LINKS : cites
    INVESTIGATIONS ||--o{ INVESTIGATION_REPORTS : exports
```

---

## Local Setup

### Backend (`backend/`)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
*(On Windows where `python` invokes the Microsoft Store stub, create `.venv` using your installed Python binary path.)*

### Frontend (`frontend/`)
```powershell
cd frontend
npm install
npm run dev
```

### Run Verification
```powershell
backend\.venv\Scripts\pytest.exe -v backend
frontend\node_modules\.bin\tsc.cmd -p frontend\tsconfig.json --noEmit
npm --prefix frontend run build
```

---

## API Summary (P0)
- **Health:** `GET /health`, `GET /api/v1/health`
- **Datasets:** `POST /api/v1/datasets/upload`, `GET /api/v1/datasets`, `GET /api/v1/datasets/{id}`, `POST /api/v1/datasets/seed-demo`, `POST /api/v1/datasets/reset`
- **Batches & Timelines:** `GET /api/v1/batches`, `GET /api/v1/batches/{batch_id}`, `GET /api/v1/batches/{batch_id}/timeline`
- **Anomalies & Analytics:** `GET /api/v1/anomalies`, `POST /api/v1/anomalies/scan`, `GET /api/v1/analytics/overview`
- **Investigations & Graph:** `POST /api/v1/investigations`, `GET /api/v1/investigations`, `GET /api/v1/investigations/{id}`, `GET /api/v1/investigations/{id}/graph`, `GET /api/v1/investigations/{id}/evidence`
- **Rules Settings:** `GET /api/v1/settings/rules`, `PUT /api/v1/settings/rules`
- **AI Assistant:** `POST /api/v1/ai/explain`, `POST /api/v1/ai/query` (deterministic fallback when `GEMINI_API_KEY` is empty)
- **Reports & PDF:** `POST /api/v1/reports/generate`, `GET /api/v1/reports`, `GET /api/v1/reports/{report_id}`, `GET /api/v1/reports/{report_id}/pdf`

---

## 2-Minute Judge Demo Script
1. Open `/dashboard` — show KPI strip, 4-stage coverage (`furnace` flagged for 1 missing batch), and defective queue (`BT-2048`, `BT-2051`, `BT-2054`, `BT-2058`, `BT-2061`).
2. Click **Investigate** on `BT-2058` — show the layered `@xyflow/react` graph and 3 ranked candidates with itemized `score_breakdown`.
3. Click **Explain Investigation** — show grounded citations and `deterministic` / `gemini` badge + engineering disclaimer.
4. Open `BT-2061` — highlight the dashed amber `missing_stage` node and `INSUFFICIENT EVIDENCE` guardrail (no fabricated telemetry, never `"confirmed"`).
5. Open `/reports` — generate an 11-section report and download the ReportLab PDF with the `SYNTHETIC DEMO DATA` watermark.
6. Open `/settings` — tweak `weight_spec_breach` or `tier_high_min` to demonstrate live rule re-scoring.

## Deployment
- **Backend:** Render (`render.yaml`, `backend/runtime.txt`, health check `/api/v1/health`).
- **Frontend:** Vercel (`frontend/vercel.json`, SPA rewrites).
- **Database:** Supabase PostgreSQL via `DATABASE_URL` (`postgresql+psycopg://...`). See [DEPLOYMENT.md](DEPLOYMENT.md).
