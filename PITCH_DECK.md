# TRACEFORGE — Pitch Deck Outline (HACKDAY 2.0 | IND06)

## Slide 1: Problem
- Discrete manufacturing genealogy lives in fragmented supplier certs, furnace logs, assembly press telemetry, and QC sheets.
- Root-cause investigations take hours and routinely miss compounding multi-factor deviations or missing process records.
- Generic AI chatbots hallucinate causes when upstream telemetry is absent.

## Slide 2: Solution — TRACEFORGE
- Industrial Editorial Dark root-cause intelligence workbench connecting **RM -> FN -> AS -> QC**.
- Deterministic 0–100 candidate ranker with itemized score breakdowns, contradictory-evidence penalties across passing batches, and explicit `insufficient_evidence` guardrails.
- Interactive React Flow lineage graph + grounded Gemini AI assistant (with deterministic fallback) + 11-section ReportLab PDF audit reports.

## Slide 3: Target Users
- **Primary:** Manufacturing Quality & Reliability Engineers investigating batch failures.
- **Secondary:** Plant Operations Leads tracking asset drift (`FR-02`, `MC-08`) and supplier lots (`SUP-05`).
- **QA / Compliance Teams:** Validating reproducible, citation-backed reports.

## Slide 4: Technical Approach
- **Frontend:** React 19, Vite, TypeScript, Tailwind CSS v4, `@xyflow/react`, `recharts`, TanStack Query, Zod.
- **Backend:** FastAPI, SQLAlchemy 2.0 (dual-mode SQLite / Supabase PostgreSQL), Pydantic v2.
- **Trust & Guardrails:** SHA-256 dataset hashing, partial ingestion row audit, `audit_events` logging, citation post-validation (`filter_citations()`), zero `"confirmed"` claims.

## Slide 5: Market & Business Potential
- Targets mid-to-large discrete manufacturing (automotive Tier-1/2, aerospace fasteners, industrial hydraulics, precision forging).
- Cuts root-cause triage from hours to minutes while reducing false corrective actions caused by missing or ignored telemetry.
- Monetization path: per-plant SaaS subscription + enterprise MES/ERP connector add-ons.

## Slide 6: Scalability & Future Scope
- Stateless FastAPI container on Render + Supabase PostgreSQL pooling + Vercel edge-served SPA.
- Planned: auth/RBAC & multi-plant isolation, live OPC-UA / MQTT ingestion, automated CAPA workflow integration, statistical SPC control charts.

## Slide 7: If We Had More Time
- Real-time anomaly alerting (Slack/email/webhook) on live furnace drift.
- Fine-grained batch-to-batch similarity clustering for faster cross-shift diagnostics.
- Full Alembic migration pipeline + Playwright browser E2E suite in CI.

---

## Live Demo Backup Plan
If external internet or Render cold-start delays occur during judging:
1. Run backend locally: `backend\.venv\Scripts\uvicorn.exe app.main:app --port 8000`
2. Run frontend locally: `npm --prefix frontend run dev`
3. Use `POST /api/v1/datasets/reset` followed by `POST /api/v1/datasets/seed-demo` to return to the clean `seed=42` baseline in <2 seconds.
4. Keep one pre-downloaded PDF report from `BT-2058` and `BT-2061` open as offline backup.
