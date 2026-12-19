-- TRACEFORGE PostgreSQL Schema (Supabase SQL Editor Ready)
-- Generated directly from backend/app/models/entities.py (SQLAlchemy 2.0)
-- Safe to paste into Supabase SQL Editor on a fresh database.

CREATE TABLE IF NOT EXISTS anomaly_records (
	id SERIAL NOT NULL, 
	anomaly_code VARCHAR(64) NOT NULL, 
	batch_id VARCHAR(32) NOT NULL, 
	stage VARCHAR(32) NOT NULL, 
	entity_id VARCHAR(48) NOT NULL, 
	source_record_id VARCHAR(64), 
	metric_name VARCHAR(64) NOT NULL, 
	expected_range VARCHAR(64) NOT NULL, 
	actual_value FLOAT, 
	deviation_value FLOAT, 
	deviation_pct FLOAT, 
	z_score FLOAT, 
	severity VARCHAR(24) NOT NULL, 
	detection_method VARCHAR(48) NOT NULL, 
	explanation TEXT NOT NULL, 
	detected_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);
CREATE INDEX IF NOT EXISTS ix_anomaly_records_anomaly_code ON anomaly_records (anomaly_code);
CREATE INDEX IF NOT EXISTS ix_anomaly_records_batch_id ON anomaly_records (batch_id);
CREATE INDEX IF NOT EXISTS ix_anomaly_records_detection_method ON anomaly_records (detection_method);
CREATE INDEX IF NOT EXISTS ix_anomaly_records_entity_id ON anomaly_records (entity_id);
CREATE INDEX IF NOT EXISTS ix_anomaly_records_severity ON anomaly_records (severity);
CREATE INDEX IF NOT EXISTS ix_anomaly_records_stage ON anomaly_records (stage);

CREATE TABLE IF NOT EXISTS audit_events (
	id SERIAL NOT NULL, 
	action VARCHAR(64) NOT NULL, 
	resource_type VARCHAR(48) NOT NULL, 
	resource_id VARCHAR(64), 
	details JSON NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);
CREATE INDEX IF NOT EXISTS ix_audit_events_action ON audit_events (action);

CREATE TABLE IF NOT EXISTS datasets (
	id VARCHAR(32) NOT NULL, 
	name VARCHAR(160) NOT NULL, 
	stage VARCHAR(32) NOT NULL, 
	filename VARCHAR(255) NOT NULL, 
	content_type VARCHAR(16) NOT NULL, 
	sha256_hash VARCHAR(64) NOT NULL, 
	total_rows INTEGER NOT NULL, 
	valid_rows INTEGER NOT NULL, 
	invalid_rows INTEGER NOT NULL, 
	duplicate_rows INTEGER NOT NULL, 
	status VARCHAR(24) NOT NULL, 
	validation_errors JSON NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);
CREATE INDEX IF NOT EXISTS ix_datasets_sha256_hash ON datasets (sha256_hash);
CREATE INDEX IF NOT EXISTS ix_datasets_stage ON datasets (stage);
CREATE INDEX IF NOT EXISTS ix_datasets_status ON datasets (status);

CREATE TABLE IF NOT EXISTS investigations (
	id VARCHAR(32) NOT NULL, 
	batch_id VARCHAR(32) NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	priority_tier VARCHAR(32) NOT NULL, 
	top_candidate_score FLOAT, 
	missing_evidence JSON NOT NULL, 
	contradictory_evidence_count INTEGER NOT NULL, 
	summary TEXT NOT NULL, 
	rules_snapshot JSON NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);
CREATE INDEX IF NOT EXISTS ix_investigations_batch_id ON investigations (batch_id);
CREATE INDEX IF NOT EXISTS ix_investigations_priority_tier ON investigations (priority_tier);
CREATE INDEX IF NOT EXISTS ix_investigations_status ON investigations (status);

CREATE TABLE IF NOT EXISTS machines (
	id VARCHAR(32) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	stage VARCHAR(32) NOT NULL, 
	spec_metric VARCHAR(64) NOT NULL, 
	spec_min FLOAT, 
	spec_max FLOAT, 
	PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS process_rules (
	rule_key VARCHAR(64) NOT NULL, 
	category VARCHAR(32) NOT NULL, 
	value FLOAT NOT NULL, 
	description VARCHAR(255) NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (rule_key)
);
CREATE INDEX IF NOT EXISTS ix_process_rules_category ON process_rules (category);

CREATE TABLE IF NOT EXISTS production_batches (
	batch_id VARCHAR(32) NOT NULL, 
	product_code VARCHAR(64), 
	has_raw_material BOOLEAN NOT NULL, 
	has_furnace BOOLEAN NOT NULL, 
	has_assembly BOOLEAN NOT NULL, 
	has_quality_control BOOLEAN NOT NULL, 
	defect_status VARCHAR(24) NOT NULL, 
	evidence_status VARCHAR(32) NOT NULL, 
	missing_stages JSON NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (batch_id)
);
CREATE INDEX IF NOT EXISTS ix_production_batches_defect_status ON production_batches (defect_status);
CREATE INDEX IF NOT EXISTS ix_production_batches_evidence_status ON production_batches (evidence_status);

CREATE TABLE IF NOT EXISTS suppliers (
	id VARCHAR(32) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	material_grade VARCHAR(64) NOT NULL, 
	reliability_tier VARCHAR(16) NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS investigation_candidates (
	id SERIAL NOT NULL, 
	investigation_id VARCHAR(32) NOT NULL, 
	rank INTEGER NOT NULL, 
	anomaly_id INTEGER, 
	anomaly_code VARCHAR(64) NOT NULL, 
	stage VARCHAR(32) NOT NULL, 
	entity_id VARCHAR(48) NOT NULL, 
	metric_name VARCHAR(64) NOT NULL, 
	score FLOAT NOT NULL, 
	priority_tier VARCHAR(32) NOT NULL, 
	score_breakdown JSON NOT NULL, 
	contradictory_evidence JSON NOT NULL, 
	ranking_explanation TEXT NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(investigation_id) REFERENCES investigations (id)
);
CREATE INDEX IF NOT EXISTS ix_investigation_candidates_investigation_id ON investigation_candidates (investigation_id);

CREATE TABLE IF NOT EXISTS investigation_reports (
	id VARCHAR(32) NOT NULL, 
	investigation_id VARCHAR(32) NOT NULL, 
	batch_id VARCHAR(32) NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	is_synthetic_demo BOOLEAN NOT NULL, 
	priority_tier VARCHAR(32) NOT NULL, 
	ai_mode VARCHAR(24) NOT NULL, 
	sections JSON NOT NULL, 
	synthetic_disclosure TEXT NOT NULL, 
	engineering_disclaimer TEXT NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(investigation_id) REFERENCES investigations (id)
);
CREATE INDEX IF NOT EXISTS ix_investigation_reports_batch_id ON investigation_reports (batch_id);
CREATE INDEX IF NOT EXISTS ix_investigation_reports_investigation_id ON investigation_reports (investigation_id);

CREATE TABLE IF NOT EXISTS raw_material_lots (
	lot_code VARCHAR(48) NOT NULL, 
	supplier_id VARCHAR(32) NOT NULL, 
	hardness_hrc FLOAT NOT NULL, 
	received_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (lot_code), 
	FOREIGN KEY(supplier_id) REFERENCES suppliers (id)
);
CREATE INDEX IF NOT EXISTS ix_raw_material_lots_supplier_id ON raw_material_lots (supplier_id);

CREATE TABLE IF NOT EXISTS stage_records (
	id SERIAL NOT NULL, 
	dataset_id VARCHAR(32) NOT NULL, 
	batch_id VARCHAR(32) NOT NULL, 
	stage VARCHAR(32) NOT NULL, 
	entity_id VARCHAR(64), 
	event_timestamp TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	dedup_key VARCHAR(128) NOT NULL, 
	raw_payload JSON NOT NULL, 
	normalized_payload JSON NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(dataset_id) REFERENCES datasets (id)
);
CREATE INDEX IF NOT EXISTS ix_stage_records_batch_id ON stage_records (batch_id);
CREATE INDEX IF NOT EXISTS ix_stage_records_dataset_id ON stage_records (dataset_id);
CREATE UNIQUE INDEX IF NOT EXISTS ix_stage_records_dedup_key ON stage_records (dedup_key);
CREATE INDEX IF NOT EXISTS ix_stage_records_entity_id ON stage_records (entity_id);
CREATE INDEX IF NOT EXISTS ix_stage_records_event_timestamp ON stage_records (event_timestamp);
CREATE INDEX IF NOT EXISTS ix_stage_records_stage ON stage_records (stage);

CREATE TABLE IF NOT EXISTS batches (
	id VARCHAR(32) NOT NULL, 
	product_code VARCHAR(64) NOT NULL, 
	lot_code VARCHAR(48) NOT NULL, 
	quantity INTEGER NOT NULL, 
	status VARCHAR(24) NOT NULL, 
	evidence_status VARCHAR(32) NOT NULL, 
	scenario_tag VARCHAR(64), 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(lot_code) REFERENCES raw_material_lots (lot_code)
);
CREATE INDEX IF NOT EXISTS ix_batches_evidence_status ON batches (evidence_status);
CREATE INDEX IF NOT EXISTS ix_batches_lot_code ON batches (lot_code);
CREATE INDEX IF NOT EXISTS ix_batches_status ON batches (status);

CREATE TABLE IF NOT EXISTS evidence_links (
	id SERIAL NOT NULL, 
	investigation_id VARCHAR(32) NOT NULL, 
	candidate_id INTEGER, 
	evidence_type VARCHAR(32) NOT NULL, 
	stage VARCHAR(32) NOT NULL, 
	entity_id VARCHAR(48), 
	source_record_id VARCHAR(64), 
	reference_batch_id VARCHAR(32), 
	summary TEXT NOT NULL, 
	payload JSON NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(investigation_id) REFERENCES investigations (id), 
	FOREIGN KEY(candidate_id) REFERENCES investigation_candidates (id)
);
CREATE INDEX IF NOT EXISTS ix_evidence_links_candidate_id ON evidence_links (candidate_id);
CREATE INDEX IF NOT EXISTS ix_evidence_links_evidence_type ON evidence_links (evidence_type);
CREATE INDEX IF NOT EXISTS ix_evidence_links_investigation_id ON evidence_links (investigation_id);

CREATE TABLE IF NOT EXISTS assembly_runs (
	id SERIAL NOT NULL, 
	batch_id VARCHAR(32) NOT NULL, 
	machine_id VARCHAR(32) NOT NULL, 
	peak_pressure_bar FLOAT NOT NULL, 
	target_pressure_bar FLOAT NOT NULL, 
	cycle_time_s FLOAT NOT NULL, 
	recorded_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(batch_id) REFERENCES batches (id), 
	FOREIGN KEY(machine_id) REFERENCES machines (id)
);
CREATE UNIQUE INDEX IF NOT EXISTS ix_assembly_runs_batch_id ON assembly_runs (batch_id);
CREATE INDEX IF NOT EXISTS ix_assembly_runs_machine_id ON assembly_runs (machine_id);

CREATE TABLE IF NOT EXISTS furnace_runs (
	id SERIAL NOT NULL, 
	batch_id VARCHAR(32) NOT NULL, 
	machine_id VARCHAR(32) NOT NULL, 
	peak_temp_c FLOAT NOT NULL, 
	target_temp_c FLOAT NOT NULL, 
	dwell_minutes INTEGER NOT NULL, 
	recorded_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(batch_id) REFERENCES batches (id), 
	FOREIGN KEY(machine_id) REFERENCES machines (id)
);
CREATE UNIQUE INDEX IF NOT EXISTS ix_furnace_runs_batch_id ON furnace_runs (batch_id);
CREATE INDEX IF NOT EXISTS ix_furnace_runs_machine_id ON furnace_runs (machine_id);

CREATE TABLE IF NOT EXISTS inspection_results (
	id SERIAL NOT NULL, 
	batch_id VARCHAR(32) NOT NULL, 
	passed BOOLEAN NOT NULL, 
	defect_code VARCHAR(48), 
	measured_defect_rate_pct FLOAT NOT NULL, 
	notes TEXT NOT NULL, 
	inspected_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(batch_id) REFERENCES batches (id)
);
CREATE UNIQUE INDEX IF NOT EXISTS ix_inspection_results_batch_id ON inspection_results (batch_id);

CREATE TABLE IF NOT EXISTS investigation_findings (
	id SERIAL NOT NULL, 
	batch_id VARCHAR(32) NOT NULL, 
	factor_type VARCHAR(48) NOT NULL, 
	entity_id VARCHAR(48) NOT NULL, 
	metric_name VARCHAR(64) NOT NULL, 
	observed_value FLOAT, 
	spec_limit FLOAT, 
	severity VARCHAR(24) NOT NULL, 
	confidence FLOAT NOT NULL, 
	summary TEXT NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(batch_id) REFERENCES batches (id)
);
CREATE INDEX IF NOT EXISTS ix_investigation_findings_batch_id ON investigation_findings (batch_id);
