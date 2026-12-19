# TRACEFORGE — Deployment Guide (`DEPLOYMENT.md`)

**Target Stack:**
- **Frontend:** Vercel (`frontend/`)
- **Backend:** Render (`backend/`)
- **Database:** Supabase PostgreSQL

## 1. Supabase (Database)
1. Create a new Supabase project.
2. Copy the PostgreSQL connection string (prefer Session Pooler or Direct connection with SSL).
3. Convert the SQLAlchemy scheme to `postgresql+psycopg://USER:PASSWORD@HOST:5432/postgres?sslmode=require`.
4. Never commit this URL to git. Store it only in Render environment variables.

## 2. Render (Backend Web Service)
- **Root Directory:** `backend`
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Environment Variables:**
  - `DATABASE_URL`: Supabase `postgresql+psycopg://...` URL
  - `CORS_ORIGINS`: `https://<your-vercel-app>.vercel.app,http://localhost:5173`
  - `AUTO_SEED_DEMO`: `true` (idempotent; only seeds if `batches` table is empty)
  - `ENVIRONMENT`: `production`
- **Health Check Path:** `/api/v1/health` (also aliased at `/health`)
- **Python Runtime Note:** Local development uses Python `3.14.0`; `backend/runtime.txt` pins `python-3.12.8` for broad wheel compatibility on Render. Verify Render's build logs confirm wheel installation (`psycopg[binary]`, `reportlab`, `google-genai`) and bump to `3.14.x` if desired later.

## 3. Vercel (Frontend Static App)
- **Root Directory:** `frontend`
- **Framework Preset:** Vite
- **Build Command:** `npm run build`
- **Output Directory:** `dist`
- **Environment Variables:**
  - `VITE_API_BASE_URL`: `https://<your-render-service>.onrender.com`

## 4. Security Notes
- Never expose `DATABASE_URL`, `GEMINI_API_KEY`, or service-role keys in `VITE_*` variables.
- P0 runs in Single-Plant Workspace Mode (no auth); restrict `CORS_ORIGINS` to your exact Vercel domain in production.
