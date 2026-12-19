# TRACEFORGE — System Architecture

## 1. High-Level Topology

```
[ Browser / Industrial Editorial Dark UI ]
          React 19 + Vite + Tailwind
          Hosted on: Vercel
                    |
                    | HTTPS JSON (CORS restricted via CORS_ORIGINS)
                    v
[ TRACEFORGE Backend API ]
          FastAPI + Pydantic v2 + SQLAlchemy 2.0
          Hosted on: Render
                    |
                    | SQLAlchemy 2.0 Dual-Mode Engine
          +---------+---------+
          |                   |
          v                   v
 [ SQLite (Local/QA) ]   [ Supabase PostgreSQL (Prod) ]
  sqlite:///./traceforge.db   DATABASE_URL (psycopg)
```

## 2. Repository Structure

```
traceforge/
├── .gitignore
├── .env.example
├── PROJECT_PRD.md
├── ARCHITECTURE.md
├── DATABASE_SCHEMA.md
├── API_CONTRACT.md
├── IMPLEMENTATION_PLAN.md
├── PROGRESS.md
├── TESTING.md
├── DEPLOYMENT.md
├── backend/
│   ├── requirements.txt
│   ├── .env.example
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   │   └── config.py
│   │   ├── database/
│   │   │   └── session.py
│   │   ├── models/
│   │   │   └── entities.py
│   │   └── services/
│   │       └── ingestion/
│   │           └── demo_seed.py
│   └── tests/
│       └── test_phase1_smoke.py
└── frontend/
    ├── package.json
    ├── index.html
    ├── tsconfig.json
    ├── vite.config.ts
    └── src/
        ├── index.css
        ├── main.tsx
        └── App.tsx
```

## 3. Design Decisions
1. **Dual-Mode SQLAlchemy 2.0:** `session.py` inspects `DATABASE_URL`. SQLite uses `check_same_thread=False` for FastAPI compatibility; PostgreSQL uses `pool_pre_ping=True` for resilient serverless/Render connections to Supabase.
2. **No Auth in P0:** Single-Plant Workspace Mode reduces setup friction for hackathon judging and solo development. Auth middleware can be added later at the API router boundary without altering domain tables.
3. **Deterministic Seed First:** `demo_seed.py` uses `random.Random(42)` and explicit scenario overrides so every developer and QA run sees identical batch IDs, lots, temperatures, hardness values, and pressures.
4. **Honest Evidence Modeling:** Missing process records (`BT-2061` furnace step) are represented by the absence of a `FurnaceRun` row and flagged via `evidence_status = "insufficient_evidence"` rather than imputed values.
5. **Secrets Hygiene:** Environment variables are loaded via `pydantic-settings` in `backend/app/core/config.py`. No API keys or database credentials are hardcoded or committed.

## 4. UI Visual System (Industrial Editorial Dark)
| Token | Hex | Usage |
| :--- | :--- | :--- |
| `--tf-canvas` | `#101211` | Primary app backdrop |
| `--tf-surface` | `#181C19` | Cards, panels, tables |
| `--tf-elevated` | `#202622` | Active rows, borders, elevated headers |
| `--tf-accent` | `#C7F36B` | Primary signal, active focus, pass/action highlight |
| Font UI | `Inter` | Headings, labels, narrative copy |
| Font Mono | `IBM Plex Mono` | Batch IDs, equipment codes, telemetry metrics, timestamps |
