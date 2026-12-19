"""ProcessRule loader and updater with deterministic defaults and validation."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import AuditEvent, ProcessRule

DEFAULT_RULES: dict[str, tuple[str, float, str]] = {
    # Scoring weights
    "weight_spec_breach": ("weight", 40.0, "Points awarded when a measurement breaches specification limits."),
    "weight_deviation": ("weight", 25.0, "Maximum points scaled by % deviation from target."),
    "weight_zscore": ("weight", 20.0, "Maximum points scaled by peer Z-score magnitude."),
    "weight_recurrence": ("weight", 15.0, "Points awarded for recurring asset/supplier anomalies."),
    "penalty_contradictory": ("weight", 20.0, "Penalty per passing batch showing comparable or worse deviation."),
    "penalty_contradictory_cap": ("weight", 35.0, "Maximum cumulative contradictory evidence penalty."),
    # Priority tier cutoffs
    "tier_high_min": ("threshold", 70.0, "Minimum score (0-100) for 'high' priority tier."),
    "tier_moderate_min": ("threshold", 40.0, "Minimum score (0-100) for 'moderate' priority tier."),
    # Process thresholds
    "hardness_min": ("threshold", 58.0, "Raw material minimum hardness specification (HRC)."),
    "hardness_max": ("threshold", 62.0, "Raw material maximum hardness specification (HRC)."),
    "furnace_temp_min": ("threshold", 810.0, "Furnace minimum peak temperature specification (C)."),
    "furnace_temp_max": ("threshold", 850.0, "Furnace maximum peak temperature specification (C)."),
    "assembly_pressure_min": ("threshold", 9.5, "Assembly press minimum pressure specification (bar)."),
    "assembly_pressure_max": ("threshold", 12.0, "Assembly press maximum pressure specification (bar)."),
}


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def ensure_default_rules(db: Session) -> list[ProcessRule]:
    """Seed missing default ProcessRule rows without overwriting user customizations."""
    existing = {r.rule_key: r for r in db.scalars(select(ProcessRule)).all()}
    now = _utcnow_naive()
    added = False
    for key, (category, value, description) in DEFAULT_RULES.items():
        if key not in existing:
            rule = ProcessRule(
                rule_key=key,
                category=category,
                value=value,
                description=description,
                updated_at=now,
            )
            db.add(rule)
            existing[key] = rule
            added = True
    if added:
        db.commit()
    return sorted(existing.values(), key=lambda r: (r.category, r.rule_key))


def get_rules_map(db: Session) -> dict[str, float]:
    rules = ensure_default_rules(db)
    return {r.rule_key: float(r.value) for r in rules}


def update_rules(db: Session, updates: list[tuple[str, float]]) -> list[ProcessRule]:
    """Validate and update ProcessRule values with audit logging."""
    existing = {r.rule_key: r for r in ensure_default_rules(db)}
    proposed = {k: float(r.value) for k, r in existing.items()}

    for key, value in updates:
        if key not in existing:
            raise ValueError(f"Unknown rule_key '{key}'.")
        if existing[key].category == "weight" and value < 0:
            raise ValueError(f"Weight rule '{key}' must be non-negative.")
        proposed[key] = float(value)

    # Validate min < max pairs
    for low_k, high_k in (
        ("hardness_min", "hardness_max"),
        ("furnace_temp_min", "furnace_temp_max"),
        ("assembly_pressure_min", "assembly_pressure_max"),
    ):
        if proposed[low_k] >= proposed[high_k]:
            raise ValueError(f"Rule '{low_k}' ({proposed[low_k]}) must be less than '{high_k}' ({proposed[high_k]}).")

    if proposed["tier_moderate_min"] >= proposed["tier_high_min"]:
        raise ValueError("'tier_moderate_min' must be less than 'tier_high_min'.")

    weight_sum = (
        proposed["weight_spec_breach"]
        + proposed["weight_deviation"]
        + proposed["weight_zscore"]
        + proposed["weight_recurrence"]
    )
    if weight_sum <= 0:
        raise ValueError("Scoring weights must sum to a positive value.")

    now = _utcnow_naive()
    changed: dict[str, dict[str, float]] = {}
    for key, value in updates:
        old_val = existing[key].value
        existing[key].value = float(value)
        existing[key].updated_at = now
        changed[key] = {"old": old_val, "new": float(value)}

    db.add(
        AuditEvent(
            action="update_rules",
            resource_type="process_rules",
            resource_id="default",
            details={"changed": changed},
            created_at=now,
        )
    )
    db.commit()
    return sorted(existing.values(), key=lambda r: (r.category, r.rule_key))
