"""Dataset ingestion pipeline supporting CSV and JSON uploads with full row audit."""

import csv
from datetime import datetime, timezone
import hashlib
import io
import json
from typing import Any
import uuid

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.entities import (
    AnomalyRecord,
    AssemblyRun,
    AuditEvent,
    Batch,
    Dataset,
    FurnaceRun,
    InspectionResult,
    InvestigationFinding,
    Machine,
    ProductionBatch,
    RawMaterialLot,
    StageRecord,
    Supplier,
)
from app.services.anomaly.detector import run_anomaly_detection
from app.services.correlation.correlator import correlate_batches
from app.services.ingestion.demo_seed import seed_demo_data
from app.services.normalization.normalizer import VALID_STAGES, normalize_stage_row


class IngestionError(ValueError):
    """Raised on fatal upload-level errors (size, format, unsupported stage)."""


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _log_audit(
    db: Session,
    *,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    db.add(
        AuditEvent(
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {},
            created_at=_utcnow_naive(),
        )
    )


def _parse_rows(content_bytes: bytes, content_type: str) -> list[dict[str, Any]]:
    try:
        text = content_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise IngestionError(f"File must be UTF-8 encoded: {exc}") from exc

    if content_type == "csv":
        reader = csv.DictReader(io.StringIO(text))
        if not reader.fieldnames:
            raise IngestionError("CSV file is empty or missing header row.")
        return [dict(row) for row in reader]

    if content_type == "json":
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            raise IngestionError(f"Invalid JSON payload: {exc}") from exc
        if isinstance(payload, list):
            if not all(isinstance(item, dict) for item in payload):
                raise IngestionError("JSON array elements must be objects.")
            return payload
        if isinstance(payload, dict) and isinstance(payload.get("rows"), list):
            return payload["rows"]
        raise IngestionError("JSON payload must be an array of objects or {'rows': [...]}.")

    raise IngestionError(f"Unsupported file format: {content_type}")


def _detect_content_type(filename: str) -> str:
    lower = filename.lower()
    if lower.endswith(".csv"):
        return "csv"
    if lower.endswith(".json"):
        return "json"
    raise IngestionError("Only .csv and .json dataset files are supported.")


def _build_dedup_key(stage: str, batch_id: str, entity_id: str | None, event_ts: datetime) -> str:
    raw = f"{stage}|{batch_id}|{entity_id or ''}|{event_ts.isoformat()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:48]


def ingest_dataset(
    db: Session,
    *,
    stage: str,
    filename: str,
    content_bytes: bytes,
    max_upload_bytes: int,
    name: str | None = None,
) -> Dataset:
    """Ingest a CSV/JSON stage file with SHA-256 hashing, dedup, and partial ingestion."""
    if stage not in VALID_STAGES:
        raise IngestionError(f"Unsupported stage '{stage}'. Expected one of {VALID_STAGES}.")

    if len(content_bytes) == 0:
        raise IngestionError("Uploaded file is empty.")

    if len(content_bytes) > max_upload_bytes:
        raise IngestionError(
            f"Uploaded file ({len(content_bytes)} bytes) exceeds max upload size ({max_upload_bytes} bytes)."
        )

    content_type = _detect_content_type(filename)
    sha256_hash = hashlib.sha256(content_bytes).hexdigest()
    rows = _parse_rows(content_bytes, content_type)

    dataset_id = f"DS-{uuid.uuid4().hex[:8].upper()}"
    now = _utcnow_naive()

    existing_keys = set(db.scalars(select(StageRecord.dedup_key)).all())
    seen_keys: set[str] = set()

    valid_rows = 0
    invalid_rows = 0
    duplicate_rows = 0
    validation_errors: list[dict[str, Any]] = []
    new_records: list[StageRecord] = []

    for idx, raw_row in enumerate(rows, start=1):
        normalized, row_errors = normalize_stage_row(stage, raw_row)
        if row_errors or normalized is None:
            invalid_rows += 1
            for field, message in row_errors:
                validation_errors.append(
                    {
                        "row_index": idx,
                        "field": field,
                        "message": message,
                        "raw_row": raw_row,
                    }
                )
            continue

        dedup_key = _build_dedup_key(
            stage,
            normalized["batch_id"],
            normalized["entity_id"],
            normalized["event_timestamp"],
        )
        if dedup_key in existing_keys or dedup_key in seen_keys:
            duplicate_rows += 1
            validation_errors.append(
                {
                    "row_index": idx,
                    "field": "batch_id",
                    "message": f"Duplicate record skipped for batch '{normalized['batch_id']}' at {normalized['event_timestamp'].isoformat()}.",
                    "raw_row": raw_row,
                }
            )
            continue

        seen_keys.add(dedup_key)
        valid_rows += 1
        new_records.append(
            StageRecord(
                dataset_id=dataset_id,
                batch_id=normalized["batch_id"],
                stage=stage,
                entity_id=normalized["entity_id"],
                event_timestamp=normalized["event_timestamp"],
                dedup_key=dedup_key,
                raw_payload=raw_row,
                normalized_payload={
                    "batch_id": normalized["batch_id"],
                    "stage": stage,
                    "entity_id": normalized["entity_id"],
                    "event_timestamp": normalized["event_timestamp"].isoformat(),
                    "metrics": normalized["metrics"],
                },
                created_at=now,
            )
        )

    if valid_rows == 0 and (invalid_rows > 0 or duplicate_rows > 0):
        status = "failed" if invalid_rows > 0 else "completed"
    elif invalid_rows > 0 or duplicate_rows > 0:
        status = "partial"
    else:
        status = "completed"

    dataset = Dataset(
        id=dataset_id,
        name=name or filename,
        stage=stage,
        filename=filename,
        content_type=content_type,
        sha256_hash=sha256_hash,
        total_rows=len(rows),
        valid_rows=valid_rows,
        invalid_rows=invalid_rows,
        duplicate_rows=duplicate_rows,
        status=status,
        validation_errors=validation_errors,
        created_at=now,
    )
    db.add(dataset)
    db.flush()

    if new_records:
        db.add_all(new_records)
        db.flush()

    _log_audit(
        db,
        action="dataset_upload",
        resource_type="dataset",
        resource_id=dataset_id,
        details={
            "stage": stage,
            "filename": filename,
            "sha256_hash": sha256_hash,
            "valid_rows": valid_rows,
            "invalid_rows": invalid_rows,
            "duplicate_rows": duplicate_rows,
            "status": status,
        },
    )
    db.commit()

    if new_records:
        correlate_batches(db)

    db.refresh(dataset)
    return dataset


def seed_demo_with_audit(db: Session, seed: int = 42) -> dict[str, int | bool]:
    """Idempotently seed demo data, correlate batches, run anomaly scan, and log audit event."""
    result = seed_demo_data(db, seed=seed)
    correlate_batches(db)
    scan = run_anomaly_detection(db)

    _log_audit(
        db,
        action="seed_demo",
        resource_type="workspace",
        resource_id="default",
        details={
            "seeded": bool(result["seeded"]),
            "batches": int(result["batches"]),
            "anomalies_detected": int(scan["anomalies_created"]),
            "seed": seed,
        },
    )
    db.commit()
    return {
        "seeded": bool(result["seeded"]),
        "batches": int(result["batches"]),
        "defective": int(result["defective"]),
        "anomalies_detected": int(scan["anomalies_created"]),
        "seed": seed,
    }


def reset_workspace(db: Session) -> dict[str, int]:
    """Clear all workspace data tables in FK-safe order and write an audit_events record."""
    deletion_order = [
        ("anomaly_records", AnomalyRecord),
        ("investigation_findings", InvestigationFinding),
        ("inspection_results", InspectionResult),
        ("assembly_runs", AssemblyRun),
        ("furnace_runs", FurnaceRun),
        ("stage_records", StageRecord),
        ("datasets", Dataset),
        ("production_batches", ProductionBatch),
        ("batches", Batch),
        ("raw_material_lots", RawMaterialLot),
        ("machines", Machine),
        ("suppliers", Supplier),
    ]
    deleted_counts: dict[str, int] = {}
    for table_name, model in deletion_order:
        res = db.execute(delete(model))
        deleted_counts[table_name] = int(res.rowcount or 0)

    _log_audit(
        db,
        action="reset_workspace",
        resource_type="workspace",
        resource_id="default",
        details={"deleted_counts": deleted_counts},
    )
    db.commit()
    return deleted_counts
