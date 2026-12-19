import { useState } from "react";
import { Download, FilePlus2, FileText } from "lucide-react";
import { api } from "../../services/api";
import {
  useAnalyticsOverview,
  useGenerateReport,
  useInvestigations,
  useReportDetail,
  useReports,
} from "../../hooks/useTraceforge";
import { EmptyState, ErrorBanner, LoadingState, PriorityBadge } from "../../components/ui/StateViews";

export function ReportsPage() {
  const overview = useAnalyticsOverview();
  const investigations = useInvestigations();
  const reports = useReports();
  const generateReport = useGenerateReport();

  const [selectedInvId, setSelectedInvId] = useState("");
  const [previewId, setPreviewId] = useState("");
  const previewQuery = useReportDetail(previewId);

  if (overview.isLoading || investigations.isLoading || reports.isLoading) {
    return <LoadingState label="Loading reports..." />;
  }
  if (overview.isError) return <ErrorBanner error={overview.error} onRetry={() => overview.refetch()} />;

  const invList = investigations.data?.investigations || [];
  const activeInvId = selectedInvId || invList[0]?.id || "";

  const handleExportOverviewJson = () => {
    const payload = {
      generated_at: new Date().toISOString(),
      workspace_mode: "single-plant",
      analytics_overview: overview.data,
      reports: reports.data?.reports || [],
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "traceforge-report-overview.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-widest text-[#C7F36B]">
            Snapshot Reports &amp; ReportLab PDF
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight">Reports</h1>
        </div>
        <button
          type="button"
          onClick={handleExportOverviewJson}
          className="inline-flex items-center gap-2 rounded border border-[#303832] bg-[#181C19] px-3 py-1.5 font-mono text-xs text-[#F0F2EC] hover:border-[#C7F36B]"
        >
          <Download className="h-3.5 w-3.5" />
          EXPORT JSON
        </button>
      </div>

      {/* Generate Report Panel */}
      <div className="flex flex-wrap items-end gap-3 rounded-lg border border-[#303832] bg-[#181C19] p-5">
        <div className="min-w-[240px] flex-1">
          <label className="mb-1 block font-mono text-[10px] uppercase text-[#929B91]">
            Source Investigation
          </label>
          <select
            value={activeInvId}
            onChange={(e) => setSelectedInvId(e.target.value)}
            className="w-full rounded border border-[#303832] bg-[#101211] px-3 py-2 font-mono text-xs text-[#F0F2EC]"
          >
            {invList.length === 0 && <option value="">No investigations available</option>}
            {invList.map((inv) => (
              <option key={inv.id} value={inv.id}>
                {inv.id} · {inv.batch_id} ({inv.priority_tier})
              </option>
            ))}
          </select>
        </div>
        <button
          type="button"
          disabled={!activeInvId || generateReport.isPending}
          onClick={async () => {
            try {
              const created = await generateReport.mutateAsync({ investigation_id: activeInvId });
              setPreviewId(created.id);
            } catch {
              // Rendered via generateReport.error banner
            }
          }}
          className="inline-flex items-center gap-2 rounded border border-[#C7F36B] bg-[#C7F36B]/10 px-4 py-2 font-mono text-xs text-[#C7F36B] hover:bg-[#C7F36B]/20 disabled:opacity-40"
        >
          <FilePlus2 className="h-3.5 w-3.5" />
          {generateReport.isPending ? "GENERATING..." : "GENERATE REPORT"}
        </button>
      </div>

      {generateReport.isError && <ErrorBanner error={generateReport.error} />}

      {/* Generated Reports List */}
      {(reports.data?.reports.length || 0) === 0 ? (
        <EmptyState
          title="No Saved Reports Yet"
          description="Select an investigation above and click Generate Report to persist an 11-section snapshot with PDF export."
        />
      ) : (
        <div className="divide-y divide-[#303832] rounded-lg border border-[#303832] bg-[#181C19]">
          {reports.data?.reports.map((rpt) => (
            <div key={rpt.id} className="flex flex-wrap items-center justify-between gap-3 px-5 py-3.5 text-xs">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <FileText className="h-3.5 w-3.5 text-[#C7F36B]" />
                  <button
                    type="button"
                    onClick={() => setPreviewId(rpt.id)}
                    className="font-mono font-semibold text-[#C7F36B] hover:underline"
                  >
                    {rpt.id}
                  </button>
                  <span className="font-mono text-[#F0F2EC]">· {rpt.batch_id}</span>
                  <PriorityBadge tier={rpt.priority_tier} />
                  {rpt.is_synthetic_demo && (
                    <span className="rounded border border-[#E8AD52]/50 bg-[#E8AD52]/10 px-1.5 py-0.5 font-mono text-[9px] text-[#E8AD52]">
                      SYNTHETIC DEMO
                    </span>
                  )}
                </div>
                <p className="text-[#929B91]">{rpt.title}</p>
              </div>
              <a
                href={api.getReportPdfUrl(rpt.id)}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 rounded border border-[#303832] bg-[#202622] px-3 py-1.5 font-mono text-[11px] text-[#F0F2EC] hover:border-[#C7F36B] hover:text-[#C7F36B]"
              >
                <Download className="h-3.5 w-3.5" />
                PDF
              </a>
            </div>
          ))}
        </div>
      )}

      {/* Detail Preview */}
      {previewId && previewQuery.data && (
        <section className="rounded-lg border border-[#303832] bg-[#181C19] p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#303832] pb-3">
            <div>
              <p className="font-mono text-[10px] uppercase tracking-wider text-[#C7F36B]">
                11-Section Report Snapshot
              </p>
              <h2 className="font-mono text-sm font-semibold">{previewQuery.data.title}</h2>
            </div>
            <a
              href={api.getReportPdfUrl(previewQuery.data.id)}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 rounded border border-[#C7F36B] bg-[#C7F36B]/10 px-3 py-1.5 font-mono text-[11px] text-[#C7F36B]"
            >
              <Download className="h-3.5 w-3.5" />
              DOWNLOAD PDF
            </a>
          </div>
          <p className="rounded border border-dashed border-[#E8AD52]/60 bg-[#E8AD52]/10 p-2.5 font-mono text-[10px] text-[#E8AD52]">
            {previewQuery.data.synthetic_disclosure}
          </p>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {Object.keys(previewQuery.data.sections || {}).map((secKey) => (
              <div key={secKey} className="rounded border border-[#303832] bg-[#101211] p-2.5">
                <p className="font-mono text-[10px] uppercase text-[#C7F36B]">
                  {secKey.replace(/_/g, " ")}
                </p>
              </div>
            ))}
          </div>
          <p className="font-mono text-[10px] text-[#929B91]">
            {previewQuery.data.engineering_disclaimer}
          </p>
        </section>
      )}
    </div>
  );
}
