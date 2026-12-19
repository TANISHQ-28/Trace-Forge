import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../services/api";

export function useHealth() {
  return useQuery({
    queryKey: ["health"],
    queryFn: api.getHealth,
    refetchInterval: 30_000,
    retry: 1,
  });
}

export function useDatasets() {
  return useQuery({
    queryKey: ["datasets"],
    queryFn: api.listDatasets,
  });
}

export function useUploadDataset() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.uploadDataset,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["datasets"] });
      qc.invalidateQueries({ queryKey: ["batches"] });
      qc.invalidateQueries({ queryKey: ["analytics"] });
    },
  });
}

export function useSeedDemo() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.seedDemo,
    onSuccess: () => {
      qc.invalidateQueries();
    },
  });
}

export function useResetWorkspace() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.resetWorkspace,
    onSuccess: () => {
      qc.invalidateQueries();
    },
  });
}

export function useBatches(params?: { status?: string; evidence_status?: string }) {
  return useQuery({
    queryKey: ["batches", params],
    queryFn: () => api.listBatches(params),
  });
}

export function useBatchDetail(batchId: string) {
  return useQuery({
    queryKey: ["batch", batchId],
    queryFn: () => api.getBatch(batchId),
    enabled: Boolean(batchId),
  });
}

export function useBatchTimeline(batchId: string) {
  return useQuery({
    queryKey: ["batch-timeline", batchId],
    queryFn: () => api.getBatchTimeline(batchId),
    enabled: Boolean(batchId),
  });
}

export function useAnomalies(params?: { batch_id?: string; stage?: string; severity?: string }) {
  return useQuery({
    queryKey: ["anomalies", params],
    queryFn: () => api.listAnomalies(params),
  });
}

export function useScanAnomalies() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.scanAnomalies,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["anomalies"] });
      qc.invalidateQueries({ queryKey: ["analytics"] });
    },
  });
}

export function useAnalyticsOverview() {
  return useQuery({
    queryKey: ["analytics", "overview"],
    queryFn: api.getAnalyticsOverview,
  });
}

export function useInvestigations(params?: { batch_id?: string; priority_tier?: string }) {
  return useQuery({
    queryKey: ["investigations", params],
    queryFn: () => api.listInvestigations(params),
  });
}

export function useCreateInvestigation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (batchId: string) => api.createInvestigation(batchId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["investigations"] });
    },
  });
}

export function useInvestigationDetail(id: string) {
  return useQuery({
    queryKey: ["investigation", id],
    queryFn: () => api.getInvestigation(id),
    enabled: Boolean(id),
  });
}

export function useInvestigationGraph(id: string) {
  return useQuery({
    queryKey: ["investigation-graph", id],
    queryFn: () => api.getInvestigationGraph(id),
    enabled: Boolean(id),
  });
}

export function useInvestigationEvidence(id: string) {
  return useQuery({
    queryKey: ["investigation-evidence", id],
    queryFn: () => api.getInvestigationEvidence(id),
    enabled: Boolean(id),
  });
}

export function useRules() {
  return useQuery({
    queryKey: ["settings", "rules"],
    queryFn: api.getRules,
  });
}

export function useUpdateRules() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.updateRules,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["settings", "rules"] });
    },
  });
}

export function useAiExplain() {
  return useMutation({
    mutationFn: (investigationId: string) => api.aiExplain(investigationId),
  });
}

export function useAiQuery() {
  return useMutation({
    mutationFn: api.aiQuery,
  });
}

export function useReports() {
  return useQuery({
    queryKey: ["reports"],
    queryFn: api.listReports,
  });
}

export function useReportDetail(reportId: string) {
  return useQuery({
    queryKey: ["report", reportId],
    queryFn: () => api.getReport(reportId),
    enabled: Boolean(reportId),
  });
}

export function useGenerateReport() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.generateReport,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["reports"] });
    },
  });
}
