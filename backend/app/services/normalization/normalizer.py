"""Timestamp and stage-row normalization helpers (UTC, raw_payload preserved)."""

from datetime import datetime, timezone
from typing import Any

VALID_STAGES = ("raw_material", "furnace", "assembly", "quality_control")

STAGE_TIMESTAMP_KEYS: dict[str, tuple[str, ...]] = {
    "raw_material": ("received_at", "timestamp", "recorded_at"),
    "furnace": ("recorded_at", "timestamp"),
    "assembly": ("recorded_at", "timestamp"),
    "quality_control": ("inspected_at", "timestamp", "recorded_at"),
}

STAGE_ENTITY_KEYS: dict[str, tuple[str, ...]] = {
    "raw_material": ("supplier_id", "entity_id"),
    "furnace": ("machine_id", "entity_id"),
    "assembly": ("machine_id", "entity_id"),
    "quality_control": ("inspector_id", "entity_id"),
}


def normalize_timestamp_to_utc(value: Any) -> datetime:
    """Parse common timestamp strings into naive UTC datetime objects.

    SQLite and the Phase 1 ORM store UTC timestamps as naive datetime values.
    """
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            return value.astimezone(timezone.utc).replace(tzinfo=None)
        return value

    if not isinstance(value, str) or not value.strip():
        raise ValueError("Missing or empty timestamp.")

    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"

    try:
        dt = datetime.fromisoformat(raw)
        if dt.tzinfo is not None:
            dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
        return dt
    except ValueError:
        pass

    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%d/%m/%Y %H:%M"):
        try:
            return datetime.strptime(value.strip(), fmt)
        except ValueError:
            continue

    raise ValueError(f"Unparseable timestamp: {value!r}")


def _parse_float(raw_row: dict[str, Any], field: str, errors: list[tuple[str, str]]) -> float | None:
    if field not in raw_row or raw_row[field] in (None, ""):
        errors.append((field, f"Missing required numeric field '{field}'."))
        return None
    try:
        return float(raw_row[field])
    except (TypeError, ValueError):
        errors.append((field, f"Invalid numeric value for '{field}': {raw_row[field]!r}."))
        return None


def _parse_bool(raw_row: dict[str, Any], field: str, errors: list[tuple[str, str]]) -> bool | None:
    if field not in raw_row or raw_row[field] in (None, ""):
        errors.append((field, f"Missing required boolean field '{field}'."))
        return None
    val = raw_row[field]
    if isinstance(val, bool):
        return val
    text = str(val).strip().lower()
    if text in ("true", "1", "yes", "pass", "passed"):
        return True
    if text in ("false", "0", "no", "fail", "failed"):
        return False
    errors.append((field, f"Invalid boolean value for '{field}': {val!r}."))
    return None


def normalize_stage_row(stage: str, raw_row: dict[str, Any]) -> tuple[dict[str, Any] | None, list[tuple[str, str]]]:
    """Validate and normalize a single raw CSV/JSON row for the given stage.

    Returns (normalized_dict_or_none, list_of_(field, message)_errors).
    """
    errors: list[tuple[str, str]] = []

    if stage not in VALID_STAGES:
        return None, [("stage", f"Unsupported stage '{stage}'.")]

    batch_id = str(raw_row.get("batch_id", "")).strip()
    if not batch_id:
        errors.append(("batch_id", "Missing required field 'batch_id'."))

    ts_raw = None
    ts_field = STAGE_TIMESTAMP_KEYS[stage][0]
    for candidate in STAGE_TIMESTAMP_KEYS[stage]:
        if candidate in raw_row and raw_row[candidate] not in (None, ""):
            ts_raw = raw_row[candidate]
            ts_field = candidate
            break

    event_ts: datetime | None = None
    try:
        event_ts = normalize_timestamp_to_utc(ts_raw)
    except ValueError as exc:
        errors.append((ts_field, str(exc)))

    entity_id: str | None = None
    for candidate in STAGE_ENTITY_KEYS[stage]:
        if raw_row.get(candidate) not in (None, ""):
            entity_id = str(raw_row[candidate]).strip()
            break

    metrics: dict[str, Any] = {}
    if stage == "raw_material":
        if not entity_id:
            errors.append(("supplier_id", "Missing required field 'supplier_id'."))
        hardness = _parse_float(raw_row, "hardness_hrc", errors)
        if hardness is not None:
            metrics["hardness_hrc"] = hardness
        if raw_row.get("lot_code"):
            metrics["lot_code"] = str(raw_row["lot_code"]).strip()

    elif stage == "furnace":
        if not entity_id:
            errors.append(("machine_id", "Missing required field 'machine_id'."))
        peak_temp = _parse_float(raw_row, "peak_temp_c", errors)
        if peak_temp is not None:
            metrics["peak_temp_c"] = peak_temp
        if raw_row.get("target_temp_c") not in (None, ""):
            target_temp = _parse_float(raw_row, "target_temp_c", errors)
            if target_temp is not None:
                metrics["target_temp_c"] = target_temp
        if raw_row.get("dwell_minutes") not in (None, ""):
            dwell = _parse_float(raw_row, "dwell_minutes", errors)
            if dwell is not None:
                metrics["dwell_minutes"] = int(dwell)

    elif stage == "assembly":
        if not entity_id:
            errors.append(("machine_id", "Missing required field 'machine_id'."))
        pressure = _parse_float(raw_row, "peak_pressure_bar", errors)
        if pressure is not None:
            metrics["peak_pressure_bar"] = pressure
        if raw_row.get("target_pressure_bar") not in (None, ""):
            target_p = _parse_float(raw_row, "target_pressure_bar", errors)
            if target_p is not None:
                metrics["target_pressure_bar"] = target_p
        if raw_row.get("cycle_time_s") not in (None, ""):
            cycle = _parse_float(raw_row, "cycle_time_s", errors)
            if cycle is not None:
                metrics["cycle_time_s"] = cycle

    elif stage == "quality_control":
        passed = _parse_bool(raw_row, "passed", errors)
        if passed is not None:
            metrics["passed"] = passed
        if raw_row.get("defect_code") not in (None, ""):
            metrics["defect_code"] = str(raw_row["defect_code"]).strip()
        if raw_row.get("measured_defect_rate_pct") not in (None, ""):
            rate = _parse_float(raw_row, "measured_defect_rate_pct", errors)
            if rate is not None:
                metrics["measured_defect_rate_pct"] = rate
        if raw_row.get("notes") not in (None, ""):
            metrics["notes"] = str(raw_row["notes"]).strip()

    if errors or event_ts is None:
        return None, errors

    normalized = {
        "batch_id": batch_id,
        "stage": stage,
        "entity_id": entity_id,
        "event_timestamp": event_ts,
        "metrics": metrics,
    }
    return normalized, []
