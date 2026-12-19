# TRACEFORGE — Database Schema

ORM: **SQLAlchemy 2.0 Declarative (`Mapped[]` / `mapped_column`)**  
Compatibility: **SQLite (local dev / pytest)** & **PostgreSQL (Supabase production)**

## 1. Entity Relationship Overview

```
suppliers (1) ────< raw_material_lots (1) ────< batches
                                                  │
                       ┌──────────────────────────┼──────────────────────┐
                       ▼                          ▼                      ▼
                 furnace_runs (0..1)       assembly_runs (1)      inspection_results (1)
                       ▲                          ▲
                       │                          │
                 machines (FR-01..03)       machines (MC-07..09)

batches (1) ────< investigation_findings (0..N)
```

## 2. Tables

### `suppliers`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | String(32) | PK | e.g. `SUP-01`, `SUP-05` |
| `name` | String(120) | NOT NULL | Supplier display name |
| `material_grade` | String(64) | NOT NULL | Alloy / steel grade |
| `reliability_tier` | String(16) | NOT NULL | `A`, `B`, `C` |

### `machines`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | String(32) | PK | e.g. `FR-01`, `FR-02`, `MC-08` |
| `name` | String(120) | NOT NULL | Asset label |
| `stage` | String(32) | NOT NULL | `furnace` or `assembly` |
| `spec_metric` | String(64) | NOT NULL | `temperature_c` or `pressure_bar` |
| `spec_min` | Float | NULLABLE | Lower spec limit |
| `spec_max` | Float | NULLABLE | Upper spec limit |

### `raw_material_lots`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `lot_code` | String(48) | PK | e.g. `LOT-2051-SUP05` |
| `supplier_id` | String(32) | FK -> `suppliers.id`, NOT NULL | |
| `hardness_hrc` | Float | NOT NULL | Spec: `58.0 - 62.0 HRC` |
| `received_at` | DateTime | NOT NULL | UTC timestamp |

### `batches`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | String(32) | PK | `BT-2040` .. `BT-2063` |
| `product_code` | String(64) | NOT NULL | e.g. `AXLE-740` |
| `lot_code` | String(48) | FK -> `raw_material_lots.lot_code`, NOT NULL | |
| `quantity` | Integer | NOT NULL | Units in batch |
| `status` | String(24) | NOT NULL | `pass`, `defective`, `review` |
| `evidence_status` | String(32) | NOT NULL | `complete`, `insufficient_evidence` |
| `scenario_tag` | String(64) | NULLABLE | Canonical scenario label for defective batches |
| `created_at` | DateTime | NOT NULL | UTC timestamp |

### `furnace_runs`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | Integer | PK, autoincrement | |
| `batch_id` | String(32) | FK -> `batches.id`, UNIQUE, NOT NULL | Intentionally absent for `BT-2061` |
| `machine_id` | String(32) | FK -> `machines.id`, NOT NULL | e.g. `FR-01`, `FR-02` |
| `peak_temp_c` | Float | NOT NULL | Spec max: `850.0°C` |
| `target_temp_c` | Float | NOT NULL | Default `840.0°C` |
| `dwell_minutes` | Integer | NOT NULL | Heat-treat soak duration |
| `recorded_at` | DateTime | NOT NULL | UTC timestamp |

### `assembly_runs`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | Integer | PK, autoincrement | |
| `batch_id` | String(32) | FK -> `batches.id`, UNIQUE, NOT NULL | |
| `machine_id` | String(32) | FK -> `machines.id`, NOT NULL | e.g. `MC-07`, `MC-08` |
| `peak_pressure_bar` | Float | NOT NULL | Spec max: `12.0 bar` |
| `target_pressure_bar` | Float | NOT NULL | Default `11.2 bar` |
| `cycle_time_s` | Float | NOT NULL | Cycle duration in seconds |
| `recorded_at` | DateTime | NOT NULL | UTC timestamp |

### `inspection_results`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | Integer | PK, autoincrement | |
| `batch_id` | String(32) | FK -> `batches.id`, UNIQUE, NOT NULL | |
| `passed` | Boolean | NOT NULL | Final QA verdict |
| `defect_code` | String(48) | NULLABLE | e.g. `THERMAL_OVERSHOOT`, `UNKNOWN_MISSING_LOG` |
| `measured_defect_rate_pct` | Float | NOT NULL | Scrap / reject percentage |
| `notes` | Text | NOT NULL | Inspection summary |
| `inspected_at` | DateTime | NOT NULL | UTC timestamp |

### `investigation_findings`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | Integer | PK, autoincrement | |
| `batch_id` | String(32) | FK -> `batches.id`, NOT NULL | |
| `factor_type` | String(48) | NOT NULL | `furnace`, `raw_material`, `assembly`, `missing_record` |
| `entity_id` | String(48) | NOT NULL | e.g. `FR-02`, `SUP-05`, `MC-08`, `MISSING:FR` |
| `metric_name` | String(64) | NOT NULL | e.g. `peak_temp_c`, `hardness_hrc`, `peak_pressure_bar` |
| `observed_value` | Float | NULLABLE | `None` when record is missing |
| `spec_limit` | Float | NULLABLE | Upper/lower spec threshold |
| `severity` | String(24) | NOT NULL | `low`, `medium`, `high`, `critical` |
| `confidence` | Float | NOT NULL | `0.0 - 1.0` |
| `summary` | Text | NOT NULL | Deterministic evidence narrative |
