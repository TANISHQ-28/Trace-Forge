from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class Supplier(Base):
    __tablename__ = "suppliers"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    material_grade: Mapped[str] = mapped_column(String(64), nullable=False)
    reliability_tier: Mapped[str] = mapped_column(String(16), nullable=False)

    lots: Mapped[list["RawMaterialLot"]] = relationship(back_populates="supplier")


class Machine(Base):
    __tablename__ = "machines"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    stage: Mapped[str] = mapped_column(String(32), nullable=False)
    spec_metric: Mapped[str] = mapped_column(String(64), nullable=False)
    spec_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    spec_max: Mapped[float | None] = mapped_column(Float, nullable=True)


class RawMaterialLot(Base):
    __tablename__ = "raw_material_lots"

    lot_code: Mapped[str] = mapped_column(String(48), primary_key=True)
    supplier_id: Mapped[str] = mapped_column(ForeignKey("suppliers.id"), nullable=False, index=True)
    hardness_hrc: Mapped[float] = mapped_column(Float, nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    supplier: Mapped[Supplier] = relationship(back_populates="lots")
    batches: Mapped[list["Batch"]] = relationship(back_populates="raw_material_lot")


class Batch(Base):
    __tablename__ = "batches"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    product_code: Mapped[str] = mapped_column(String(64), nullable=False)
    lot_code: Mapped[str] = mapped_column(ForeignKey("raw_material_lots.lot_code"), nullable=False, index=True)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    evidence_status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    scenario_tag: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    raw_material_lot: Mapped[RawMaterialLot] = relationship(back_populates="batches")
    furnace_run: Mapped["FurnaceRun | None"] = relationship(back_populates="batch", uselist=False, cascade="all, delete-orphan")
    assembly_run: Mapped["AssemblyRun | None"] = relationship(back_populates="batch", uselist=False, cascade="all, delete-orphan")
    inspection_result: Mapped["InspectionResult | None"] = relationship(back_populates="batch", uselist=False, cascade="all, delete-orphan")
    findings: Mapped[list["InvestigationFinding"]] = relationship(back_populates="batch", cascade="all, delete-orphan")


class FurnaceRun(Base):
    __tablename__ = "furnace_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[str] = mapped_column(ForeignKey("batches.id"), unique=True, nullable=False, index=True)
    machine_id: Mapped[str] = mapped_column(ForeignKey("machines.id"), nullable=False, index=True)
    peak_temp_c: Mapped[float] = mapped_column(Float, nullable=False)
    target_temp_c: Mapped[float] = mapped_column(Float, nullable=False)
    dwell_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    batch: Mapped[Batch] = relationship(back_populates="furnace_run")


class AssemblyRun(Base):
    __tablename__ = "assembly_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[str] = mapped_column(ForeignKey("batches.id"), unique=True, nullable=False, index=True)
    machine_id: Mapped[str] = mapped_column(ForeignKey("machines.id"), nullable=False, index=True)
    peak_pressure_bar: Mapped[float] = mapped_column(Float, nullable=False)
    target_pressure_bar: Mapped[float] = mapped_column(Float, nullable=False)
    cycle_time_s: Mapped[float] = mapped_column(Float, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    batch: Mapped[Batch] = relationship(back_populates="assembly_run")


class InspectionResult(Base):
    __tablename__ = "inspection_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[str] = mapped_column(ForeignKey("batches.id"), unique=True, nullable=False, index=True)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    defect_code: Mapped[str | None] = mapped_column(String(48), nullable=True)
    measured_defect_rate_pct: Mapped[float] = mapped_column(Float, nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False)
    inspected_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    batch: Mapped[Batch] = relationship(back_populates="inspection_result")


class InvestigationFinding(Base):
    __tablename__ = "investigation_findings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[str] = mapped_column(ForeignKey("batches.id"), nullable=False, index=True)
    factor_type: Mapped[str] = mapped_column(String(48), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(48), nullable=False)
    metric_name: Mapped[str] = mapped_column(String(64), nullable=False)
    observed_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    spec_limit: Mapped[float | None] = mapped_column(Float, nullable=True)
    severity: Mapped[str] = mapped_column(String(24), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)

    batch: Mapped[Batch] = relationship(back_populates="findings")


class Dataset(Base):
    __tablename__ = "datasets"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    stage: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(16), nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    total_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    valid_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    invalid_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duplicate_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    validation_errors: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    stage_records: Mapped[list["StageRecord"]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )


class StageRecord(Base):
    __tablename__ = "stage_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_id: Mapped[str] = mapped_column(ForeignKey("datasets.id"), nullable=False, index=True)
    batch_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    stage: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    entity_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    event_timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    dedup_key: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    raw_payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    normalized_payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    dataset: Mapped[Dataset] = relationship(back_populates="stage_records")


class ProductionBatch(Base):
    __tablename__ = "production_batches"

    batch_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    product_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    has_raw_material: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_furnace: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_assembly: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_quality_control: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    defect_status: Mapped[str] = mapped_column(String(24), nullable=False, index=True, default="unknown")
    evidence_status: Mapped[str] = mapped_column(String(32), nullable=False, index=True, default="insufficient_evidence")
    missing_stages: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class AnomalyRecord(Base):
    __tablename__ = "anomaly_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    anomaly_code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    batch_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    stage: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    entity_id: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    source_record_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    metric_name: Mapped[str] = mapped_column(String(64), nullable=False)
    expected_range: Mapped[str] = mapped_column(String(64), nullable=False)
    actual_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    deviation_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    deviation_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    z_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    severity: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    detection_method: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(48), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    details: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class ProcessRule(Base):
    __tablename__ = "process_rules"

    rule_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    category: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class Investigation(Base):
    __tablename__ = "investigations"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    batch_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    priority_tier: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    top_candidate_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    missing_evidence: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    contradictory_evidence_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    rules_snapshot: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    candidates: Mapped[list["InvestigationCandidate"]] = relationship(
        back_populates="investigation", cascade="all, delete-orphan"
    )
    evidence_links: Mapped[list["EvidenceLink"]] = relationship(
        back_populates="investigation", cascade="all, delete-orphan"
    )


class InvestigationCandidate(Base):
    __tablename__ = "investigation_candidates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    investigation_id: Mapped[str] = mapped_column(ForeignKey("investigations.id"), nullable=False, index=True)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    anomaly_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    anomaly_code: Mapped[str] = mapped_column(String(64), nullable=False)
    stage: Mapped[str] = mapped_column(String(32), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(48), nullable=False)
    metric_name: Mapped[str] = mapped_column(String(64), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    priority_tier: Mapped[str] = mapped_column(String(32), nullable=False)
    score_breakdown: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    contradictory_evidence: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)
    ranking_explanation: Mapped[str] = mapped_column(Text, nullable=False)

    investigation: Mapped[Investigation] = relationship(back_populates="candidates")


class EvidenceLink(Base):
    __tablename__ = "evidence_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    investigation_id: Mapped[str] = mapped_column(ForeignKey("investigations.id"), nullable=False, index=True)
    candidate_id: Mapped[int | None] = mapped_column(ForeignKey("investigation_candidates.id"), nullable=True, index=True)
    evidence_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    stage: Mapped[str] = mapped_column(String(32), nullable=False)
    entity_id: Mapped[str | None] = mapped_column(String(48), nullable=True)
    source_record_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reference_batch_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    investigation: Mapped[Investigation] = relationship(back_populates="evidence_links")


class InvestigationReport(Base):
    __tablename__ = "investigation_reports"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    investigation_id: Mapped[str] = mapped_column(ForeignKey("investigations.id"), nullable=False, index=True)
    batch_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    is_synthetic_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    priority_tier: Mapped[str] = mapped_column(String(32), nullable=False)
    ai_mode: Mapped[str] = mapped_column(String(24), nullable=False, default="deterministic")
    sections: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    synthetic_disclosure: Mapped[str] = mapped_column(Text, nullable=False)
    engineering_disclaimer: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
