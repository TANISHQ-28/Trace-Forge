from pydantic import BaseModel


class StageCoverageItem(BaseModel):
    stage: str
    recorded_batches: int
    missing_batches: int
    coverage_pct: float


class TopEntityItem(BaseModel):
    entity_id: str
    stage: str
    anomaly_count: int
    critical_or_high_count: int


class AnalyticsOverview(BaseModel):
    total_batches: int
    defective_batches: int
    passing_batches: int
    insufficient_evidence_batches: int
    defect_rate_pct: float
    total_anomalies: int
    anomalies_by_severity: dict[str, int]
    anomalies_by_stage: dict[str, int]
    anomalies_by_method: dict[str, int]
    stage_coverage: list[StageCoverageItem]
    top_flagged_entities: list[TopEntityItem]
    datasets_ingested: int
