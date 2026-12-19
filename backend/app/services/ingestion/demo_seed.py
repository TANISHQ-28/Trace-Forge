"""Deterministic synthetic seed generator for TRACEFORGE (seed=42).

Generates 24 batches (BT-2040 through BT-2063) with 5 canonical defective scenarios:
- BT-2048: Furnace thermal overshoot (FR-02, 882.0 C vs 850.0 C)
- BT-2051: Raw material hardness breach (SUP-05, 64.6 HRC vs 58-62 HRC)
- BT-2054: Assembly over-pressure (MC-08, 14.6 bar vs 12.0 bar)
- BT-2058: Multi-factor compounding defect
- BT-2061: Missing furnace record (insufficient evidence)
"""

from datetime import datetime, timedelta, timezone
import random

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.entities import (
    AssemblyRun,
    Batch,
    FurnaceRun,
    InspectionResult,
    InvestigationFinding,
    Machine,
    RawMaterialLot,
    Supplier,
)

BATCH_NUMBERS = list(range(2040, 2064))  # 24 batches: BT-2040 .. BT-2063

SPEC_HARDNESS_MIN = 58.0
SPEC_HARDNESS_MAX = 62.0
SPEC_FURNACE_TEMP_MAX = 850.0
SPEC_ASSEMBLY_PRESSURE_MAX = 12.0


def seed_demo_data(db: Session, seed: int = 42) -> dict[str, int | bool]:
    """Idempotently seed suppliers, machines, lots, 24 batches, runs, and findings."""
    existing_count = db.scalar(select(func.count(Batch.id))) or 0
    if existing_count > 0:
        return {"seeded": False, "batches": existing_count, "defective": 5}

    rng = random.Random(seed)
    base_time = datetime(2026, 11, 1, 6, 0, tzinfo=timezone.utc).replace(tzinfo=None)

    suppliers = [
        Supplier(id="SUP-01", name="Kestrel Alloy Works", material_grade="4140-CrMo", reliability_tier="A"),
        Supplier(id="SUP-02", name="Vanguard Steel Foundry", material_grade="4140-CrMo", reliability_tier="A"),
        Supplier(id="SUP-03", name="Helios Metals Ltd", material_grade="4340-NiCr", reliability_tier="B"),
        Supplier(id="SUP-04", name="Boreal Forgings", material_grade="4140-CrMo", reliability_tier="A"),
        Supplier(id="SUP-05", name="Meridian Raw Steel", material_grade="4340-NiCr", reliability_tier="C"),
    ]
    db.add_all(suppliers)

    machines = [
        Machine(id="FR-01", name="Heat-Treat Furnace 01", stage="furnace", spec_metric="temperature_c", spec_min=810.0, spec_max=SPEC_FURNACE_TEMP_MAX),
        Machine(id="FR-02", name="Heat-Treat Furnace 02", stage="furnace", spec_metric="temperature_c", spec_min=810.0, spec_max=SPEC_FURNACE_TEMP_MAX),
        Machine(id="FR-03", name="Heat-Treat Furnace 03", stage="furnace", spec_metric="temperature_c", spec_min=810.0, spec_max=SPEC_FURNACE_TEMP_MAX),
        Machine(id="MC-07", name="Hydraulic Press Cell 07", stage="assembly", spec_metric="pressure_bar", spec_min=9.5, spec_max=SPEC_ASSEMBLY_PRESSURE_MAX),
        Machine(id="MC-08", name="Hydraulic Press Cell 08", stage="assembly", spec_metric="pressure_bar", spec_min=9.5, spec_max=SPEC_ASSEMBLY_PRESSURE_MAX),
        Machine(id="MC-09", name="Hydraulic Press Cell 09", stage="assembly", spec_metric="pressure_bar", spec_min=9.5, spec_max=SPEC_ASSEMBLY_PRESSURE_MAX),
    ]
    db.add_all(machines)
    db.flush()

    nominal_suppliers = ["SUP-01", "SUP-02", "SUP-03", "SUP-04"]
    nominal_furnaces = ["FR-01", "FR-02", "FR-03"]
    nominal_presses = ["MC-07", "MC-08", "MC-09"]

    defective_count = 0

    for idx, num in enumerate(BATCH_NUMBERS):
        batch_id = f"BT-{num}"
        created_at = base_time + timedelta(hours=idx * 6)
        product_code = "AXLE-740" if idx % 2 == 0 else "HUB-910"
        quantity = rng.randint(96, 144)

        supplier_id = rng.choice(nominal_suppliers)
        hardness_hrc = round(rng.uniform(58.6, 61.4), 1)
        furnace_id = rng.choice(nominal_furnaces)
        peak_temp_c = round(rng.uniform(828.0, 847.5), 1)
        dwell_minutes = rng.randint(52, 66)
        assembly_id = rng.choice(nominal_presses)
        peak_pressure_bar = round(rng.uniform(10.5, 11.7), 1)
        cycle_time_s = round(rng.uniform(39.0, 46.0), 1)

        include_furnace_record = True
        status = "pass"
        evidence_status = "complete"
        scenario_tag: str | None = None
        passed = True
        defect_code: str | None = None
        defect_rate_pct = round(rng.uniform(0.1, 0.9), 2)
        notes = "All inspected units within dimensional and metallurgical specification."
        findings: list[InvestigationFinding] = []

        if batch_id == "BT-2048":
            furnace_id = "FR-02"
            peak_temp_c = 882.0
            status = "defective"
            scenario_tag = "furnace_thermal_overshoot"
            passed = False
            defect_code = "THERMAL_OVERSHOOT"
            defect_rate_pct = 11.8
            notes = "Grain coarsening and brittle fracture observed post heat-treatment on FR-02."
            findings.append(
                InvestigationFinding(
                    batch_id=batch_id,
                    factor_type="furnace",
                    entity_id="FR-02",
                    metric_name="peak_temp_c",
                    observed_value=882.0,
                    spec_limit=SPEC_FURNACE_TEMP_MAX,
                    severity="critical",
                    confidence=0.96,
                    summary="Furnace FR-02 peaked at 882.0 C, exceeding the 850.0 C upper spec limit by +32.0 C.",
                )
            )
        elif batch_id == "BT-2051":
            supplier_id = "SUP-05"
            hardness_hrc = 64.6
            status = "defective"
            scenario_tag = "raw_material_hardness_breach"
            passed = False
            defect_code = "HARDNESS_BREACH"
            defect_rate_pct = 9.4
            notes = "Incoming billet lot from SUP-05 exceeded HRC upper limit; micro-cracks at press fit."
            findings.append(
                InvestigationFinding(
                    batch_id=batch_id,
                    factor_type="raw_material",
                    entity_id="SUP-05",
                    metric_name="hardness_hrc",
                    observed_value=64.6,
                    spec_limit=SPEC_HARDNESS_MAX,
                    severity="high",
                    confidence=0.94,
                    summary="Raw material lot from SUP-05 measured 64.6 HRC, exceeding the 58-62 HRC specification.",
                )
            )
        elif batch_id == "BT-2054":
            assembly_id = "MC-08"
            peak_pressure_bar = 14.6
            status = "defective"
            scenario_tag = "assembly_over_pressure"
            passed = False
            defect_code = "OVER_PRESSURE"
            defect_rate_pct = 10.2
            notes = "Flange deformation linked to peak hydraulic over-pressure on press cell MC-08."
            findings.append(
                InvestigationFinding(
                    batch_id=batch_id,
                    factor_type="assembly",
                    entity_id="MC-08",
                    metric_name="peak_pressure_bar",
                    observed_value=14.6,
                    spec_limit=SPEC_ASSEMBLY_PRESSURE_MAX,
                    severity="high",
                    confidence=0.93,
                    summary="Assembly cell MC-08 peaked at 14.6 bar, exceeding the 12.0 bar upper spec limit by +2.6 bar.",
                )
            )
        elif batch_id == "BT-2058":
            supplier_id = "SUP-05"
            hardness_hrc = 63.4
            furnace_id = "FR-02"
            peak_temp_c = 869.0
            assembly_id = "MC-08"
            peak_pressure_bar = 13.4
            status = "defective"
            scenario_tag = "multi_factor_compounding_defect"
            passed = False
            defect_code = "COMPOUND_DEFECT"
            defect_rate_pct = 18.7
            notes = "Severe compounding failure across incoming material hardness, furnace overshoot, and press overload."
            findings.extend(
                [
                    InvestigationFinding(
                        batch_id=batch_id,
                        factor_type="raw_material",
                        entity_id="SUP-05",
                        metric_name="hardness_hrc",
                        observed_value=63.4,
                        spec_limit=SPEC_HARDNESS_MAX,
                        severity="high",
                        confidence=0.88,
                        summary="SUP-05 lot hardness measured 63.4 HRC (above 62.0 HRC upper limit), amplifying crack sensitivity.",
                    ),
                    InvestigationFinding(
                        batch_id=batch_id,
                        factor_type="furnace",
                        entity_id="FR-02",
                        metric_name="peak_temp_c",
                        observed_value=869.0,
                        spec_limit=SPEC_FURNACE_TEMP_MAX,
                        severity="high",
                        confidence=0.90,
                        summary="Furnace FR-02 reached 869.0 C (+19.0 C over 850.0 C limit), compounding metallurgical stress.",
                    ),
                    InvestigationFinding(
                        batch_id=batch_id,
                        factor_type="assembly",
                        entity_id="MC-08",
                        metric_name="peak_pressure_bar",
                        observed_value=13.4,
                        spec_limit=SPEC_ASSEMBLY_PRESSURE_MAX,
                        severity="high",
                        confidence=0.87,
                        summary="Assembly cell MC-08 peaked at 13.4 bar (+1.4 bar over 12.0 bar limit) on stressed stock.",
                    ),
                ]
            )
        elif batch_id == "BT-2061":
            include_furnace_record = False
            status = "defective"
            evidence_status = "insufficient_evidence"
            scenario_tag = "missing_furnace_record"
            passed = False
            defect_code = "MISSING_FURNACE_RECORD"
            defect_rate_pct = 8.4
            notes = "QA failure detected, but furnace telemetry log is absent. Cannot attribute root cause reliably."
            findings.append(
                InvestigationFinding(
                    batch_id=batch_id,
                    factor_type="missing_record",
                    entity_id="MISSING:FR",
                    metric_name="furnace_run",
                    observed_value=None,
                    spec_limit=None,
                    severity="medium",
                    confidence=0.25,
                    summary="Insufficient evidence: furnace telemetry record is missing for BT-2061; upstream and assembly metrics are nominal.",
                )
            )

        if status == "defective":
            defective_count += 1

        lot_code = f"LOT-{num}-{supplier_id.replace('-', '')}"
        db.add(
            RawMaterialLot(
                lot_code=lot_code,
                supplier_id=supplier_id,
                hardness_hrc=hardness_hrc,
                received_at=created_at - timedelta(hours=12),
            )
        )
        db.add(
            Batch(
                id=batch_id,
                product_code=product_code,
                lot_code=lot_code,
                quantity=quantity,
                status=status,
                evidence_status=evidence_status,
                scenario_tag=scenario_tag,
                created_at=created_at,
            )
        )
        db.flush()

        if include_furnace_record:
            db.add(
                FurnaceRun(
                    batch_id=batch_id,
                    machine_id=furnace_id,
                    peak_temp_c=peak_temp_c,
                    target_temp_c=840.0,
                    dwell_minutes=dwell_minutes,
                    recorded_at=created_at + timedelta(hours=1),
                )
            )

        db.add(
            AssemblyRun(
                batch_id=batch_id,
                machine_id=assembly_id,
                peak_pressure_bar=peak_pressure_bar,
                target_pressure_bar=11.2,
                cycle_time_s=cycle_time_s,
                recorded_at=created_at + timedelta(hours=3),
            )
        )
        db.add(
            InspectionResult(
                batch_id=batch_id,
                passed=passed,
                defect_code=defect_code,
                measured_defect_rate_pct=defect_rate_pct,
                notes=notes,
                inspected_at=created_at + timedelta(hours=4),
            )
        )
        db.add_all(findings)

    db.commit()
    return {"seeded": True, "batches": len(BATCH_NUMBERS), "defective": defective_count}
