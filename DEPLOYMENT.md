# TRACEFORGE — Deployment Guide (`DEPLOYMENT.md`)

**Target Stack:**
- **Frontend:** Vercel (`frontend/`)
- **Backend:** Render (`backend/`)
- **Database:** Supabase PostgreSQL

## 1. Supabase (Database)
1. Create a new Supabase project.
2. Open **SQL Editor → New Query**, paste the full contents of [`backend/app/database/schema.sql`](backend/app/database/schema.sql), and click **Run**.
   - This creates all 18 tables and indexes with `IF NOT EXISTS` (FK-safe order, compiled directly from `backend/app/models/entities.py`).
   - FastAPI also calls `Base.metadata.create_all()` on startup as a safety net.
3. Copy the PostgreSQL connection string (**Project Settings → Database → Connection string → URI**, prefer Session Pooler on IPv4 networks).
4. Convert the SQLAlchemy scheme to `psycopg` v3:
   ```text
   postgresql+psycopg://USER:PASSWORD@HOST:5432/postgres?sslmode=require
   ```
5. Never commit this URL to git. Store it only in Render environment variables.

## 2. Render (Backend Web Service)
Connect `https://github.com/pawarrudraj0-collab/Trace-Forge` via `render.yaml` Blueprint (or create a Web Service manually):
- **Root Directory:** `backend`
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path:** `/api/v1/health` (also aliased at `/health`)
- **Python Runtime Note:** Local dev uses Python `3.14.0`; `backend/runtime.txt` pins `python-3.12.8` for broad wheel compatibility on Render.
- **Environment Variables:**
  | Key | Value |
  | :--- | :--- |
  | `ENVIRONMENT` | `production` |
  | `WORKSPACE_MODE` | `single-plant` |
  | `AUTO_SEED_DEMO` | `true` |
  | `SEED_VALUE` | `42` |
  | `GEMINI_MODEL` | `gemini-2.5-flash` |
  | `DATABASE_URL` | `postgresql+psycopg://USER:PASSWORD@HOST:5432/postgres?sslmode=require` |
  | `CORS_ORIGINS` | `https://<your-vercel-domain>.vercel.app,http://localhost:5173` |
  | `GEMINI_API_KEY` | *(optional — leave empty to use deterministic AI fallback)* |

## 3. Vercel (Frontend Static App)
Import `https://github.com/pawarrudraj0-collab/Trace-Forge`:
- **Root Directory:** `frontend`
- **Framework Preset:** Vite
- **Build Command:** `npm run build`
- **Output Directory:** `dist`
- **SPA Routing:** Configured in `frontend/vercel.json` (`/(.*) -> /index.html`).
- **Environment Variables:**
  | Key | Value |
  | :--- | :--- |
  | `VITE_API_BASE_URL` | `https://<your-render-service>.onrender.com` *(trailing `/` or `/api/v1` is safely normalized)* |
- **SEO / Sitemap Note:** Update the placeholder domain `https://trace-forge.vercel.app` in `frontend/index.html` and `frontend/public/sitemap.xml` if your deployed Vercel domain differs.

## 4. Post-Deploy Verification Checklist
- [ ] `GET https://<your-render-service>.onrender.com/api/v1/health` returns `{"status":"ok",...,"database_backend":"postgresql"}`.
- [ ] Open your Vercel URL: top bar displays `API Online (postgresql)` and custom TRACEFORGE favicon loads.
- [ ] `/dashboard` shows 24 seeded batches (`BT-2040`–`BT-2063`) and 5 defective batches.
- [ ] Investigate `BT-2058` (3 ranked candidates) and `BT-2061` (dashed `missing_stage` node, `insufficient_evidence` guardrail).
- [ ] Click `EXPLAIN INVESTIGATION` and verify grounded citations + `gemini` or `deterministic` badge.
- [ ] Generate a report on `/reports` and confirm `/api/v1/reports/{id}/pdf` downloads a valid PDF with the `SYNTHETIC DEMO DATA` watermark.

## 5. Security Notes
- Never expose `DATABASE_URL`, `GEMINI_API_KEY`, or Supabase service-role keys in `VITE_*` variables.
- P0 runs in Single-Plant Workspace Mode (no auth); restrict `CORS_ORIGINS` to your exact Vercel domain in production.
