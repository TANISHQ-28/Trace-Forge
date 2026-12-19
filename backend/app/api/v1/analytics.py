from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import AnomalyRecord, Batch, Dataset, ProductionBatch
from app.schemas.analytics import AnalyticsOverview, StageCoverageItem, TopEntityItem
from app.services.correlation.correlator import ORDERED_STAGES

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/overview", response_model=AnalyticsOverview)
def get_analytics_overview(db: Session = Depends(get_db)) -> AnalyticsOverview:
    batches = db.scalars(select(Batch)).all()
    prod_batches = db.scalars(select(ProductionBatch)).all()
    anomalies = db.scalars(select(AnomalyRecord)).all()
    dataset_count = db.scalar(select(func.count(Dataset.id))) or 0

    total_batches = len(batches)
    defective_batches = sum(1 for b in batches if b.status == "defective")
    passing_batches = sum(1 for b in batches if b.status == "pass")
    insufficient = sum(1 for b in batches if b.evidence_status == "insufficient_evidence")
    defect_rate_pct = round((defective_batches / total_batches) * 100.0, 2) if total_batches else 0.0

    by_severity: dict[str, int] = {}
    by_stage: dict[str, int] = {}
    by_method: dict[str, int] = {}
    entity_stats: dict[tuple[str, str], list[int]] = {}

    for a in anomalies:
        by_severity[a.severity] = by_severity.get(a.severity, 0) + 1
        by_stage[a.stage] = by_stage.get(a.stage, 0) + 1
        by_method[a.detection_method] = by_method.get(a.detection_method, 0) + 1
        key = (a.entity_id, a.stage)
        counts = entity_stats.setdefault(key, [0, 0])
        counts[0] += 1
        if a.severity in ("critical", "high"):
            counts[1] += 1

    stage_coverage: list[StageCoverageItem] = []
    pb_total = len(prod_batches)
    flag_map = {
        "raw_material": "has_raw_material",
        "furnace": "has_furnace",
        "assembly": "has_assembly",
        "quality_control": "has_quality_control",
    }
    for stage in ORDERED_STAGES:
        attr = flag_map[stage]
        recorded = sum(1 for pb in prod_batches if getattr(pb, attr))
        missing = pb_total - recorded
        pct = round((recorded / pb_total) * 100.0, 2) if pb_total else 0.0
        stage_coverage.append(
            StageCoverageItem(
                stage=stage,
                recorded_batches=recorded,
                missing_batches=missing,
                coverage_pct=pct,
            )
        )

    top_entities = [
        TopEntityItem(
            entity_id=entity_id,
            stage=stage,
            anomaly_count=counts[0],
            critical_or_high_count=counts[1],
        )
        for (entity_id, stage), counts in sorted(
            entity_stats.items(),
            key=lambda item: (item[1][0], item[1][1]),
            reverse=True,
        )[:5]
    ]

    return AnalyticsOverview(
        total_batches=total_batches,
        defective_batches=defective_batches,
        passing_batches=passing_batches,
        insufficient_evidence_batches=insufficient,
        defect_rate_pct=defect_rate_pct,
        total_anomalies=len(anomalies),
        anomalies_by_severity=by_severity,
        anomalies_by_stage=by_stage,
        anomalies_by_method=by_method,
        stage_coverage=stage_coverage,
        top_flagged_entities=top_entities,
        datasets_ingested=int(dataset_count),
    )
