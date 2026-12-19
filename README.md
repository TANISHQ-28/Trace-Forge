# TRACEFORGE

**HACKDAY 2.0 | Problem Code: IND06**  
Deterministic cross-system manufacturing batch genealogy, root-cause ranking, and citation-guarded AI investigation workbench.

[![Live Frontend](https://img.shields.io/badge/Frontend-Vercel-C7F36B?style=flat-square&logo=vercel&logoColor=101211)](https://frontend-hxfm.vercel.app/dashboard)
[![Backend Health](https://img.shields.io/badge/API%20Health-Render-46E3B7?style=flat-square&logo=render&logoColor=101211)](https://traceforge-api-9ad8.onrender.com/api/v1/health)
[![Code Freeze](https://img.shields.io/badge/Code%20Freeze-77113cc-181C19?style=flat-square&logo=github)](https://github.com/pawarrudraj0-collab/Trace-Forge/commit/77113cc)
[![pytest](https://img.shields.io/badge/pytest-21%2F21%20passed-C7F36B?style=flat-square&logo=pytest&logoColor=101211)](backend/tests/)

> **Cold-Start Notice:** The backend runs on **Render's free tier (Frankfurt)** connected to **Supabase PostgreSQL (`eu-west-1` pooler `:6543`)**. If the service has gone idle, the very first request may take **~30–50 seconds** to wake up. Once warm, subsequent requests respond in milliseconds.

---

## Live Links

| Resource | Link |
| :--- | :--- |
| **Live Web App (Vercel)** | [https://frontend-hxfm.vercel.app/dashboard](https://frontend-hxfm.vercel.app/dashboard) |
| **Backend Health (Render)** | [https://traceforge-api-9ad8.onrender.com/api/v1/health](https://traceforge-api-9ad8.onrender.com/api/v1/health) |
| **GitHub Repository** | [https://github.com/pawarrudraj0-collab/Trace-Forge](https://github.com/pawarrudraj0-collab/Trace-Forge) |
| **Demo Walkthrough Video** | `TODO: Add link to recorded demo walkthrough video` |
| **7-Slide Pitch Deck (PPT)** | `TODO: Add link to HACKDAY 2.0 7-slide PPT` (outline in [`PITCH_DECK.md`](PITCH_DECK.md)) |

---

## Problem & Differentiators

### Problem
Discrete manufacturing records are fragmented across raw-material supplier lots, heat-treatment furnaces, assembly presses, and end-of-line QC inspections. When a batch fails quality inspection, engineers spend hours manually cross-referencing spreadsheets—often missing multi-factor compounding deviations or silently filling gaps when telemetry logs are absent.

### Key Differentiators
- **Deterministic Candidate Ranking (`score_breakdown`):** Every upstream anomaly is scored `0–100` using transparent, live-editable rules: `spec_breach_score`, `deviation_score`, `zscore_score` (`n ≥ 5`), `recurrence_score` (48h window), and `contradictory_penalty`.
- **Contradiction & Gap Detection:** Passing batches on the same asset/supplier with comparable or worse deviations attach as `contradictory_evidence` with a visible penalty. Missing upstream records explicitly set `status: "insufficient_evidence"` and `missing_stages`—never fabricating sensor data or labeling hypotheses `"confirmed"`.
- **Citation-Guarded Gemini Explanations:** Uses `google-genai` (`gemini-3.5-flash-lite` in live judging) with Pydantic structured outputs, `filter_citations()` post-validation against retrieved DB records, `"confirmed"` language sanitization, and automatic fallback to `ai_mode: "deterministic"` on missing key, timeout, or quota error.
- **What-If Re-Scoring & Audit Exports:** Inline What-If Scoring Drawer on every investigation updates live weights via `PUT /api/v1/settings/rules` and re-runs scoring in place, alongside formula-safe **LEDGER JSON/CSV** exports and 11-section **ReportLab PDF** reports (with `SYNTHETIC DEMO DATA` watermark for demo batches `BT-2040`–`BT-2063`).
- **Hardened File Uploads:** Bounded streaming read (`max_upload_size_bytes + 1`), extension allowlist (`.csv`/`.json`), and filename sanitization reject oversized (`>10 MB`) and unsupported (e.g., `.exe`) uploads with clean HTTP `400` JSON errors.

---

## 60-Second Judge Walkthrough

Use the **Judge Jump** pills at the top of `/dashboard` or `/investigations`:

| Step | Route / Batch | What to Verify |
| :--- | :--- | :--- |
| **1** | **`BT-2048`** | `high` priority tier, top candidate **`FR-02`** (thermal overshoot `882°C` vs `850°C` limit), itemized `score_breakdown`. Click **Explain Investigation** → **`GEMINI LIVE`** badge citing **`furnace_run:9`**. |
| **2** | **`BT-2058`** | Multi-factor compounding defect ranking **3 stages** (`assembly`, `raw_material`, `furnace`). Expand the **Inline "What-If" Scoring Drawer** to tweak weights live and export **LEDGER JSON / CSV**. |
| **3** | **`BT-2061`** | Missing furnace telemetry log. Returns `status: "insufficient_evidence"`, `missing_stages: ["furnace"]`, dashed amber `missing_stage` node in React Flow, and refuses to guess or fabricate readings. |
| **4** | **`/reports`** | Generate an 11-section investigation snapshot and click **PDF** → returns `200 OK`, `application/pdf`, valid `%PDF-` bytes with `SYNTHETIC DEMO DATA` watermark and engineering disclaimer. |

---

## Architecture

```text
+-----------------------------------+          HTTPS JSON          +-----------------------------------+
|      TRACEFORGE Frontend          | <--------------------------> |        TRACEFORGE Backend         |
|  React 19 + Vite + TypeScript     |    CORS-restricted origins   |  FastAPI + SQLAlchemy 2.0         |
|  Tailwind v4 + React Flow + Zod   |                              |  Pydantic v2 + ReportLab PDF      |
|  Hosted on: Vercel                |                              |  Hosted on: Render (Frankfurt)    |
+-----------------------------------+                              +----------------+------------------+
                                                                                    |
                                                     +------------------------------+------------------------------+
                                                     |                                                             |
                                                     v                                                             v
                                    +----------------------------------+                        +----------------------------------+
                                    |  Supabase PostgreSQL (eu-west-1) |                        |  Gemini API (google-genai)       |
                                    |  Pooler :6543 (psycopg v3 SSL)   |                        |  gemini-3.5-flash-lite           |
                                    |  (SQLite default for local dev)  |                        |  + filter_citations() guard      |
                                    +----------------------------------+                        |  + deterministic fallback        |
                                                                                                +----------------------------------+
```

---

## Repository Layout

```text
traceforge/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # datasets, batches, anomalies, analytics, investigations, settings, ai, reports
│   │   ├── core/            # Pydantic settings (config.py)
│   │   ├── database/        # Dual-mode SQLAlchemy session & Supabase schema.sql
│   │   ├── models/          # SQLAlchemy 2.0 ORM entities (18 tables)
│   │   ├── schemas/         # Request/response Pydantic v2 contracts
│   │   ├── services/        # ingestion, normalization, correlation, anomaly, root_cause, graph, ai, reports
│   │   └── main.py          # FastAPI entrypoint, CORS, JSON error envelope, /health & /api/v1/health
│   ├── tests/               # Phase 1–5 pytest suites (21 tests)
│   ├── requirements.txt
│   └── runtime.txt
├── frontend/
│   ├── public/              # favicon.svg, site.webmanifest, robots.txt, sitemap.xml
│   ├── src/
│   │   ├── components/      # AppShell, MethodologyModal, JudgeJumpPills, ErrorBoundary, StateViews
│   │   ├── features/        # dashboard, datasets, batches, investigations, evidence, analytics, reports, settings
│   │   ├── hooks/           # TanStack Query hooks
│   │   ├── services/        # Typed fetch client with URL normalization & Zod validation
│   │   └── types/           # Zod schemas & inferred TypeScript types
│   ├── vercel.json          # SPA rewrite fallback
│   └── package.json
├── render.yaml              # Render deployment Blueprint
├── DEPLOYMENT.md            # Supabase SQL, Render & Vercel setup guide
├── TESTING.md               # QA checklists (Phases 1–6)
└── PITCH_DECK.md            # 7-slide HACKDAY 2.0 outline + offline backup plan
```

---

## Local Development Setup

> Never commit `.env` files, `*.db` files, `backend/.venv/`, `node_modules/`, or real API keys.

### Backend (`backend/`)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

| Backend Env Var | Local Default / Placeholder |
| :--- | :--- |
| `DATABASE_URL` | `sqlite:///./traceforge.db` *(prod: `postgresql+psycopg://USER:PASSWORD@HOST:6543/postgres?sslmode=require`)* |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` |
| `AUTO_SEED_DEMO` | `true` *(idempotent `seed=42`, 24 batches)* |
| `GEMINI_API_KEY` | *(optional — leave blank for deterministic fallback)* |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` *(code default: `gemini-3.1-flash-lite`)* |

### Frontend (`frontend/`)
```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

| Frontend Env Var | Local Default / Placeholder |
| :--- | :--- |
| `VITE_API_BASE_URL` | `http://localhost:8000` *(prod: `https://traceforge-api-9ad8.onrender.com`)* |

---

## Verification & QA Summary (Code Freeze `77113cc`)

| Check | Command / Endpoint | Result |
| :--- | :--- | :--- |
| **Backend Tests** | `backend\.venv\Scripts\pytest.exe -v backend` | **PASS** — `21 passed, 0 failed, 0 warnings` |
| **TypeScript Check** | `frontend\node_modules\.bin\tsc.cmd -p frontend\tsconfig.json --noEmit` | **PASS** — Exit `0`, `0` errors |
| **Vite Production Build** | `npm --prefix frontend run build` | **PASS** — Clean code-split build (`index` `437.82 kB`, `0` warnings) |
| **Upload Guards** | `POST /api/v1/datasets/upload` (`>10 MB` & `.exe`) | **PASS** — Clean HTTP `400` JSON error envelope |
| **Live AI Explain** | `POST /api/v1/ai/explain` (`BT-2048`) | **PASS** — `200 OK`, `ai_mode: "gemini"`, cites `furnace_run:9` |
| **PDF Export** | `GET /api/v1/reports/{id}/pdf` | **PASS** — `200 OK`, `application/pdf`, valid `%PDF-` bytes |

---

## Security Notes
- **No Auth in P0:** Intentionally runs in Single-Plant Workspace Mode for frictionless hackathon judging; `CORS_ORIGINS` is restricted and `allow_credentials` is automatically disabled if `*` is present.
- **No Secrets in Client/Repo:** API keys and database URLs stay strictly in server environment variables. `.gitignore` excludes `.env`, `*.db`, `backend/.venv`, `node_modules`, and `dist/`.
- **Safe Error Envelope & Exports:** Catch-all `500` handler prevents leaking stack traces or DB URIs; CSV Evidence Ledger exports neutralize spreadsheet formula prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`).
