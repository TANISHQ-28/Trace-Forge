from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import ai, analytics, anomalies, batches, datasets, investigations, reports, settings as settings_router
from app.core.config import get_settings
from app.database.session import SessionLocal, init_db
from app.services.anomaly.detector import run_anomaly_detection
from app.services.correlation.correlator import correlate_batches
from app.services.ingestion.demo_seed import seed_demo_data

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    if settings.auto_seed_demo:
        with SessionLocal() as db:
            seed_demo_data(db, seed=settings.seed_value)
            correlate_batches(db)
            run_anomaly_detection(db)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

_cors_origins = settings.cors_origin_list
_allow_credentials = "*" not in _cors_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": f"http_{exc.status_code}",
            "detail": str(exc.detail),
            "status_code": exc.status_code,
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "error": "validation_error",
            "detail": "Request validation failed.",
            "status_code": 422,
            "errors": exc.errors(),
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, __: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_server_error",
            "detail": "An unexpected server error occurred.",
            "status_code": 500,
        },
    )


@app.get("/health")
@app.get("/api/v1/health")
def health_check() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "traceforge-api",
        "version": settings.app_version,
        "workspace_mode": settings.workspace_mode,
        "database_backend": settings.database_backend,
    }


app.include_router(datasets.router, prefix="/api/v1")
app.include_router(batches.router, prefix="/api/v1")
app.include_router(anomalies.router, prefix="/api/v1")
app.include_router(analytics.router, prefix="/api/v1")
app.include_router(investigations.router, prefix="/api/v1")
app.include_router(settings_router.router, prefix="/api/v1")
app.include_router(ai.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")
