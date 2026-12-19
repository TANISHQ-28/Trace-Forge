from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AnomalyItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    anomaly_code: str
    batch_id: str
    stage: str
    entity_id: str
    source_record_id: str | None = None
    metric_name: str
    expected_range: str
    actual_value: float | None = None
    deviation_value: float | None = None
    deviation_pct: float | None = None
    z_score: float | None = None
    severity: str
    detection_method: str
    explanation: str
    detected_at: datetime


class AnomalyDetail(AnomalyItem):
    pass


class AnomalyListResponse(BaseModel):
    count: int
    anomalies: list[AnomalyItem]


class AnomalyScanResponse(BaseModel):
    scanned_batches: int
    anomalies_created: int
    by_method: dict[str, int]
    by_severity: dict[str, int]
