import { z } from "zod";
import {
  AiResponseSchema,
  AnalyticsOverviewSchema,
  AnomalyListResponseSchema,
  AnomalyScanResponseSchema,
  ApiError,
  ApiErrorSchema,
  BatchDetailResponseSchema,
  BatchListResponseSchema,
  BatchTimelineResponseSchema,
  DatasetDetailSchema,
  DatasetListResponseSchema,
  DatasetUploadResponseSchema,
  EvidenceListResponseSchema,
  GraphResponseSchema,
  HealthSchema,
  InvestigationDetailSchema,
  InvestigationListResponseSchema,
  ProcessRulesResponseSchema,
  ReportDetailSchema,
  ReportListResponseSchema,
  ResetWorkspaceResponseSchema,
  SeedDemoResponseSchema,
} from "../types/api";

function normalizeApiOrigin(rawUrl: string | undefined): string {
  const fallback = "http://localhost:8000";
  const cleaned = (rawUrl || fallback).trim().replace(/\/+$/, "");
  // Prevent double "/api/v1/api/v1" if VITE_API_BASE_URL already includes "/api/v1".
  return cleaned.replace(/\/api\/v1$/i, "");
}

const API_BASE = normalizeApiOrigin(import.meta.env.VITE_API_BASE_URL);

export class TraceforgeApiError extends Error implements ApiError {
  error: string;
  detail: string;
  status_code: number;
  errors?: Array<Record<string, unknown>> | null;

  constructor(payload: ApiError) {
    super(payload.detail);
    this.name = "TraceforgeApiError";
    this.error = payload.error;
    this.detail = payload.detail;
    this.status_code = payload.status_code;
    this.errors = payload.errors;
  }
}

async function requestJson<T>(
  path: string,
  schema: z.ZodType<T, z.ZodTypeDef, unknown>,
  init?: RequestInit
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, init);
  } catch {
    throw new TraceforgeApiError({
      error: "network_error",
      detail: `Unable to reach backend at ${API_BASE}.`,
      status_code: 0,
    });
  }

  let rawBody: unknown = null;
  try {
    rawBody = await response.json();
  } catch {
    rawBody = null;
  }

  if (!response.ok) {
    const parsedErr = ApiErrorSchema.safeParse(rawBody);
    if (parsedErr.success) {
      throw new TraceforgeApiError(parsedErr.data);
    }
    const fallbackDetail =
      rawBody && typeof rawBody === "object" && "detail" in rawBody
        ? String((rawBody as { detail: unknown }).detail)
        : `Request failed with HTTP ${response.status}.`;
    throw new TraceforgeApiError({
      error: `http_${response.status}`,
      detail: fallbackDetail,
      status_code: response.status,
    });
  }

  return schema.parse(rawBody);
}

export const api = {
  getHealth: () => requestJson("/health", HealthSchema),

  listDatasets: () => requestJson("/api/v1/datasets", DatasetListResponseSchema),
  getDataset: (id: string) => requestJson(`/api/v1/datasets/${encodeURIComponent(id)}`, DatasetDetailSchema),
  uploadDataset: (formData: FormData) =>
    requestJson("/api/v1/datasets/upload", DatasetUploadResponseSchema, {
      method: "POST",
      body: formData,
    }),
  seedDemo: () => requestJson("/api/v1/datasets/seed-demo", SeedDemoResponseSchema, { method: "POST" }),
  resetWorkspace: () =>
    requestJson("/api/v1/datasets/reset", ResetWorkspaceResponseSchema, { method: "POST" }),

  listBatches: (params?: { status?: string; evidence_status?: string }) => {
    const qs = new URLSearchParams();
    if (params?.status) qs.set("status", params.status);
    if (params?.evidence_status) qs.set("evidence_status", params.evidence_status);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return requestJson(`/api/v1/batches${suffix}`, BatchListResponseSchema);
  },
  getBatch: (batchId: string) =>
    requestJson(`/api/v1/batches/${encodeURIComponent(batchId)}`, BatchDetailResponseSchema),
  getBatchTimeline: (batchId: string) =>
    requestJson(`/api/v1/batches/${encodeURIComponent(batchId)}/timeline`, BatchTimelineResponseSchema),

  listAnomalies: (params?: { batch_id?: string; stage?: string; severity?: string }) => {
    const qs = new URLSearchParams();
    if (params?.batch_id) qs.set("batch_id", params.batch_id);
    if (params?.stage) qs.set("stage", params.stage);
    if (params?.severity) qs.set("severity", params.severity);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return requestJson(`/api/v1/anomalies${suffix}`, AnomalyListResponseSchema);
  },
  scanAnomalies: () =>
    requestJson("/api/v1/anomalies/scan", AnomalyScanResponseSchema, { method: "POST" }),

  getAnalyticsOverview: () => requestJson("/api/v1/analytics/overview", AnalyticsOverviewSchema),

  listInvestigations: (params?: { batch_id?: string; priority_tier?: string }) => {
    const qs = new URLSearchParams();
    if (params?.batch_id) qs.set("batch_id", params.batch_id);
    if (params?.priority_tier) qs.set("priority_tier", params.priority_tier);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return requestJson(`/api/v1/investigations${suffix}`, InvestigationListResponseSchema);
  },
  createInvestigation: (batch_id: string) =>
    requestJson("/api/v1/investigations", InvestigationDetailSchema, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ batch_id }),
    }),
  getInvestigation: (id: string) =>
    requestJson(`/api/v1/investigations/${encodeURIComponent(id)}`, InvestigationDetailSchema),
  getInvestigationGraph: (id: string) =>
    requestJson(`/api/v1/investigations/${encodeURIComponent(id)}/graph`, GraphResponseSchema),
  getInvestigationEvidence: (id: string) =>
    requestJson(`/api/v1/investigations/${encodeURIComponent(id)}/evidence`, EvidenceListResponseSchema),

  getRules: () => requestJson("/api/v1/settings/rules", ProcessRulesResponseSchema),
  updateRules: (rules: Array<{ rule_key: string; value: number }>) =>
    requestJson("/api/v1/settings/rules", ProcessRulesResponseSchema, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ rules }),
    }),

  aiExplain: (investigation_id: string) =>
    requestJson("/api/v1/ai/explain", AiResponseSchema, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ investigation_id }),
    }),
  aiQuery: (payload: { investigation_id: string; question: string; compare_investigation_id?: string }) =>
    requestJson("/api/v1/ai/query", AiResponseSchema, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  listReports: () => requestJson("/api/v1/reports", ReportListResponseSchema),
  getReport: (reportId: string) =>
    requestJson(`/api/v1/reports/${encodeURIComponent(reportId)}`, ReportDetailSchema),
  generateReport: (payload: { investigation_id: string; title?: string }) =>
    requestJson("/api/v1/reports/generate", ReportDetailSchema, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  getReportPdfUrl: (reportId: string) => `${API_BASE}/api/v1/reports/${encodeURIComponent(reportId)}/pdf`,
};
