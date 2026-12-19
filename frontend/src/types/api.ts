import { z } from "zod";

export const PriorityTierSchema = z.enum(["high", "moderate", "low", "insufficient_evidence"]);
export type PriorityTier = z.infer<typeof PriorityTierSchema>;

export const ApiErrorSchema = z.object({
  error: z.string(),
  detail: z.string(),
  status_code: z.number(),
  errors: z.array(z.record(z.any())).optional().nullable(),
});
export type ApiError = z.infer<typeof ApiErrorSchema>;

export const HealthSchema = z.object({
  status: z.string(),
  service: z.string(),
  version: z.string(),
  workspace_mode: z.string(),
  database_backend: z.string(),
});
export type Health = z.infer<typeof HealthSchema>;

export const ValidationErrorItemSchema = z.object({
  row_index: z.number(),
  field: z.string().nullable().optional(),
  message: z.string(),
  raw_row: z.record(z.any()).default({}),
});

export const DatasetSummarySchema = z.object({
  id: z.string(),
  name: z.string(),
  stage: z.string(),
  filename: z.string(),
  content_type: z.string(),
  sha256_hash: z.string(),
  total_rows: z.number(),
  valid_rows: z.number(),
  invalid_rows: z.number(),
  duplicate_rows: z.number(),
  status: z.string(),
  created_at: z.string(),
});
export type DatasetSummary = z.infer<typeof DatasetSummarySchema>;

export const DatasetDetailSchema = DatasetSummarySchema.extend({
  validation_errors: z.array(ValidationErrorItemSchema).default([]),
});
export type DatasetDetail = z.infer<typeof DatasetDetailSchema>;

export const DatasetUploadResponseSchema = DatasetDetailSchema.extend({
  partial_ingestion: z.boolean().default(false),
});

export const DatasetListResponseSchema = z.object({
  count: z.number(),
  datasets: z.array(DatasetSummarySchema),
});

export const SeedDemoResponseSchema = z.object({
  seeded: z.boolean(),
  batches: z.number(),
  defective: z.number(),
  anomalies_detected: z.number(),
  seed: z.number(),
});

export const ResetWorkspaceResponseSchema = z.object({
  reset: z.boolean(),
  deleted_counts: z.record(z.number()),
});

export const BatchSummaryItemSchema = z.object({
  id: z.string(),
  product_code: z.string().nullable().optional(),
  lot_code: z.string().nullable().optional(),
  supplier_id: z.string().nullable().optional(),
  quantity: z.number().nullable().optional(),
  status: z.string(),
  evidence_status: z.string(),
  scenario_tag: z.string().nullable().optional(),
  defect_code: z.string().nullable().optional(),
  has_raw_material: z.boolean().default(true),
  has_furnace_record: z.boolean(),
  has_assembly_record: z.boolean(),
  has_quality_control: z.boolean().default(true),
  missing_stages: z.array(z.string()).default([]),
  finding_count: z.number().default(0),
});
export type BatchSummaryItem = z.infer<typeof BatchSummaryItemSchema>;

export const BatchListResponseSchema = z.object({
  count: z.number(),
  batches: z.array(BatchSummaryItemSchema),
});

export const BatchTimelineEventSchema = z.object({
  stage: z.string(),
  status: z.string(),
  entity_id: z.string().nullable().optional(),
  timestamp: z.string().nullable().optional(),
  metrics: z.record(z.any()).default({}),
  source_record_id: z.string().nullable().optional(),
});

export const BatchTimelineResponseSchema = z.object({
  batch_id: z.string(),
  evidence_status: z.string(),
  missing_stages: z.array(z.string()),
  timeline: z.array(BatchTimelineEventSchema),
});

export const BatchDetailResponseSchema = z.object({
  id: z.string(),
  product_code: z.string().nullable().optional(),
  quantity: z.number().nullable().optional(),
  status: z.string(),
  evidence_status: z.string(),
  scenario_tag: z.string().nullable().optional(),
  created_at: z.string().nullable().optional(),
  missing_stages: z.array(z.string()).default([]),
  raw_material_lot: z.record(z.any()).nullable().optional(),
  furnace_run: z.record(z.any()).nullable().optional(),
  assembly_run: z.record(z.any()).nullable().optional(),
  inspection: z.record(z.any()).nullable().optional(),
  findings: z.array(z.record(z.any())).default([]),
  timeline: z.array(BatchTimelineEventSchema).default([]),
});

export const AnomalyItemSchema = z.object({
  id: z.number(),
  anomaly_code: z.string(),
  batch_id: z.string(),
  stage: z.string(),
  entity_id: z.string(),
  source_record_id: z.string().nullable().optional(),
  metric_name: z.string(),
  expected_range: z.string(),
  actual_value: z.number().nullable().optional(),
  deviation_value: z.number().nullable().optional(),
  deviation_pct: z.number().nullable().optional(),
  z_score: z.number().nullable().optional(),
  severity: z.string(),
  detection_method: z.string(),
  explanation: z.string(),
  detected_at: z.string(),
});
export type AnomalyItem = z.infer<typeof AnomalyItemSchema>;

export const AnomalyListResponseSchema = z.object({
  count: z.number(),
  anomalies: z.array(AnomalyItemSchema),
});

export const AnomalyScanResponseSchema = z.object({
  scanned_batches: z.number(),
  anomalies_created: z.number(),
  by_method: z.record(z.number()),
  by_severity: z.record(z.number()),
});

export const StageCoverageItemSchema = z.object({
  stage: z.string(),
  recorded_batches: z.number(),
  missing_batches: z.number(),
  coverage_pct: z.number(),
});

export const TopEntityItemSchema = z.object({
  entity_id: z.string(),
  stage: z.string(),
  anomaly_count: z.number(),
  critical_or_high_count: z.number(),
});

export const AnalyticsOverviewSchema = z.object({
  total_batches: z.number(),
  defective_batches: z.number(),
  passing_batches: z.number(),
  insufficient_evidence_batches: z.number(),
  defect_rate_pct: z.number(),
  total_anomalies: z.number(),
  anomalies_by_severity: z.record(z.number()),
  anomalies_by_stage: z.record(z.number()),
  anomalies_by_method: z.record(z.number()),
  stage_coverage: z.array(StageCoverageItemSchema),
  top_flagged_entities: z.array(TopEntityItemSchema),
  datasets_ingested: z.number(),
});
export type AnalyticsOverview = z.infer<typeof AnalyticsOverviewSchema>;

export const CandidateItemSchema = z.object({
  id: z.number(),
  rank: z.number(),
  anomaly_id: z.number().nullable().optional(),
  anomaly_code: z.string(),
  stage: z.string(),
  entity_id: z.string(),
  metric_name: z.string(),
  score: z.number(),
  priority_tier: PriorityTierSchema,
  score_breakdown: z.record(z.number()).default({}),
  contradictory_evidence: z.array(z.record(z.any())).default([]),
  ranking_explanation: z.string(),
});
export type CandidateItem = z.infer<typeof CandidateItemSchema>;

export const EvidenceLinkItemSchema = z.object({
  id: z.number(),
  investigation_id: z.string(),
  candidate_id: z.number().nullable().optional(),
  evidence_type: z.string(),
  stage: z.string(),
  entity_id: z.string().nullable().optional(),
  source_record_id: z.string().nullable().optional(),
  reference_batch_id: z.string().nullable().optional(),
  summary: z.string(),
  payload: z.record(z.any()).default({}),
  created_at: z.string(),
});
export type EvidenceLinkItem = z.infer<typeof EvidenceLinkItemSchema>;

export const EvidenceListResponseSchema = z.object({
  investigation_id: z.string(),
  count: z.number(),
  evidence_links: z.array(EvidenceLinkItemSchema),
});

export const InvestigationSummarySchema = z.object({
  id: z.string(),
  batch_id: z.string(),
  status: z.string(),
  priority_tier: PriorityTierSchema,
  top_candidate_score: z.number().nullable().optional(),
  missing_evidence: z.array(z.string()).default([]),
  contradictory_evidence_count: z.number().default(0),
  summary: z.string(),
  created_at: z.string(),
  updated_at: z.string(),
});
export type InvestigationSummary = z.infer<typeof InvestigationSummarySchema>;

export const InvestigationDetailSchema = InvestigationSummarySchema.extend({
  rules_snapshot: z.record(z.number()).default({}),
  candidates: z.array(CandidateItemSchema).default([]),
  evidence_links: z.array(EvidenceLinkItemSchema).default([]),
});
export type InvestigationDetail = z.infer<typeof InvestigationDetailSchema>;

export const InvestigationListResponseSchema = z.object({
  count: z.number(),
  investigations: z.array(InvestigationSummarySchema),
});

export const GraphNodeSchema = z.object({
  id: z.string(),
  type: z.string(),
  position: z.object({ x: z.number(), y: z.number() }),
  data: z.record(z.any()),
  style: z.record(z.any()).nullable().optional(),
});
export type GraphNodeData = z.infer<typeof GraphNodeSchema>;

export const GraphEdgeSchema = z.object({
  id: z.string(),
  source: z.string(),
  target: z.string(),
  label: z.string().nullable().optional(),
  animated: z.boolean().default(false),
  style: z.record(z.any()).nullable().optional(),
  data: z.record(z.any()).default({}),
});

export const GraphResponseSchema = z.object({
  investigation_id: z.string(),
  batch_id: z.string(),
  priority_tier: PriorityTierSchema,
  missing_stages: z.array(z.string()).default([]),
  nodes: z.array(GraphNodeSchema),
  edges: z.array(GraphEdgeSchema),
});
export type GraphResponse = z.infer<typeof GraphResponseSchema>;

export const ProcessRuleItemSchema = z.object({
  rule_key: z.string(),
  category: z.string(),
  value: z.number(),
  description: z.string(),
  updated_at: z.string(),
});
export type ProcessRuleItem = z.infer<typeof ProcessRuleItemSchema>;

export const ProcessRulesResponseSchema = z.object({
  count: z.number(),
  rules: z.array(ProcessRuleItemSchema),
});

export const AiResponseSchema = z.object({
  investigation_id: z.string(),
  compare_investigation_id: z.string().nullable().optional(),
  batch_id: z.string(),
  ai_mode: z.enum(["gemini", "deterministic"]),
  model: z.string(),
  fallback_reason: z.string().nullable().optional(),
  summary: z.string(),
  key_findings: z.array(z.string()).default([]),
  cited_record_ids: z.array(z.string()).default([]),
  filtered_invalid_citations: z.array(z.string()).default([]),
  limitations: z.array(z.string()).default([]),
  recommended_checks: z.array(z.string()).default([]),
  engineering_disclaimer: z.string(),
});
export type AiResponse = z.infer<typeof AiResponseSchema>;

export const ReportSummarySchema = z.object({
  id: z.string(),
  investigation_id: z.string(),
  batch_id: z.string(),
  title: z.string(),
  is_synthetic_demo: z.boolean(),
  priority_tier: z.string(),
  ai_mode: z.string(),
  created_at: z.string(),
});
export type ReportSummary = z.infer<typeof ReportSummarySchema>;

export const ReportDetailSchema = ReportSummarySchema.extend({
  sections: z.record(z.any()).default({}),
  synthetic_disclosure: z.string(),
  engineering_disclaimer: z.string(),
});
export type ReportDetail = z.infer<typeof ReportDetailSchema>;

export const ReportListResponseSchema = z.object({
  count: z.number(),
  reports: z.array(ReportSummarySchema),
});
