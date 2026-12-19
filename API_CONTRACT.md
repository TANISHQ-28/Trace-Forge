# TRACEFORGE — API Contract (P0)

Base URL (local): `http://localhost:8000`  
Content-Type: `application/json`  
Auth (P0): None (Single-Plant Workspace Mode)

## Phase 1 Implemented Endpoints

### `GET /health`
Returns service health and database connectivity status.

**Response `200 OK`:**
```json
{
  "status": "ok",
  "service": "traceforge-api",
  "version": "0.1.0",
  "workspace_mode": "single-plant",
  "database_backend": "sqlite"
}
```

### `GET /api/v1/batches`
Returns seeded batches ordered by `id` ascending. Supports optional query filter `?status=defective|pass`.

**Response `200 OK`:**
```json
{
  "count": 24,
  "batches": [
    {
      "id": "BT-2048",
      "product_code": "AXLE-740",
      "lot_code": "LOT-2048-SUP02",
      "supplier_id": "SUP-02",
      "quantity": 120,
      "status": "defective",
      "evidence_status": "complete",
      "scenario_tag": "furnace_thermal_overshoot",
      "defect_code": "THERMAL_OVERSHOOT",
      "has_furnace_record": true,
      "has_assembly_record": true,
      "finding_count": 1
    }
  ]
}
```

### `GET /api/v1/batches/{batch_id}`
Returns full genealogy details and deterministic findings for a single batch.

**Response `200 OK`:**
```json
{
  "id": "BT-2061",
  "product_code": "AXLE-740",
  "status": "defective",
  "evidence_status": "insufficient_evidence",
  "scenario_tag": "missing_furnace_record",
  "raw_material_lot": {
    "lot_code": "LOT-2061-SUP03",
    "supplier_id": "SUP-03",
    "hardness_hrc": 59.8
  },
  "furnace_run": null,
  "assembly_run": {
    "machine_id": "MC-07",
    "peak_pressure_bar": 11.4,
    "target_pressure_bar": 11.2,
    "cycle_time_s": 42.1
  },
  "inspection": {
    "passed": false,
    "defect_code": "MISSING_FURNACE_RECORD",
    "measured_defect_rate_pct": 8.4,
    "notes": "QA failure detected but furnace telemetry log is absent."
  },
  "findings": []
}
```

**Response `404 Not Found`:**
```json
{
  "detail": "Batch 'BT-9999' not found."
}
```

## Planned Phase 2+ Endpoints
- `POST /api/v1/ingestion/reseed` — Trigger idempotent reseed or CSV upload ingestion.
- `GET /api/v1/batches/{batch_id}/lineage` — Return `@xyflow/react` nodes/edges graph payload.
- `GET /api/v1/analytics/overview` — Aggregate yield, scrap trend, machine drift, supplier defect rates.
- `GET /api/v1/findings` — Cross-batch root-cause findings feed with severity and factor filters.
