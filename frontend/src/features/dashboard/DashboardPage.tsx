import { Link, useNavigate } from "react-router-dom";
import { AlertTriangle, ArrowRight, Database, GitBranch, Layers, PlayCircle } from "lucide-react";
import {
  useAnalyticsOverview,
  useBatches,
  useCreateInvestigation,
  useSeedDemo,
} from "../../hooks/useTraceforge";
import { EmptyState, ErrorBanner, LoadingState, StageChip, StatusBadge } from "../../components/ui/StateViews";
import { JudgeJumpPills } from "../../components/ui/JudgeJumpPills";

export function DashboardPage() {
  const navigate = useNavigate();
  const overview = useAnalyticsOverview();
  const defective = useBatches({ status: "defective" });
  const seedDemo = useSeedDemo();
  const createInv = useCreateInvestigation();

  if (overview.isLoading || defective.isLoading) {
    return <LoadingState label="Loading plant overview..." />;
  }

  if (overview.isError) {
    return <ErrorBanner error={overview.error} onRetry={() => overview.refetch()} />;
  }

  const data = overview.data;
  if (!data || data.total_batches === 0) {
    return (
      <EmptyState
        title="No Batches in Workspace"
        description="Seed the deterministic demo dataset (seed=42, 24 batches) or upload CSV/JSON stage files in Datasets."
        action={
          <button
            type="button"
            disabled={seedDemo.isPending}
            onClick={() => seedDemo.mutate()}
            className="inline-flex items-center gap-2 rounded border border-[#C7F36B] bg-[#C7F36B]/10 px-4 py-2 font-mono text-xs text-[#C7F36B] hover:bg-[#C7F36B]/20"
          >
            <Database className="h-3.5 w-3.5" />
            {seedDemo.isPending ? "SEEDING..." : "SEED DEMO DATA (SEED=42)"}
          </button>
        }
      />
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-widest text-[#C7F36B]">
            Overview · Synthetic Demo Workspace
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-[#F0F2EC]">
            Plant Quality &amp; Genealogy Pulse
          </h1>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to="/datasets"
            className="inline-flex items-center gap-1.5 rounded border border-[#303832] bg-[#181C19] px-3 py-1.5 font-mono text-xs text-[#F0F2EC] hover:border-[#C7F36B]"
          >
            <Database className="h-3.5 w-3.5" />
            DATASETS
          </Link>
          <Link
            to="/investigations"
            className="inline-flex items-center gap-1.5 rounded border border-[#C7F36B]/60 bg-[#C7F36B]/10 px-3 py-1.5 font-mono text-xs text-[#C7F36B] hover:bg-[#C7F36B]/20"
          >
            <GitBranch className="h-3.5 w-3.5" />
            INVESTIGATIONS
          </Link>
        </div>
      </div>

      {/* Judge Jump Pills */}
      <JudgeJumpPills />

      {/* KPI Strip */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: "Total Batches", value: data.total_batches, accent: "text-[#F0F2EC]" },
          { label: "Defective Batches", value: data.defective_batches, accent: "text-[#E16D64]" },
          { label: "Defect Rate", value: `${data.defect_rate_pct.toFixed(1)}%`, accent: "text-[#E8AD52]" },
          { label: "Insufficient Evidence", value: data.insufficient_evidence_batches, accent: "text-[#E8AD52]" },
        ].map((kpi) => (
          <div key={kpi.label} className="rounded-lg border border-[#303832] bg-[#181C19] p-4">
            <p className="font-mono text-[10px] uppercase tracking-wider text-[#929B91]">{kpi.label}</p>
            <p className={`mt-2 font-mono text-2xl font-semibold ${kpi.accent}`}>{kpi.value}</p>
          </div>
        ))}
      </div>

      {/* Defective Queue */}
      <section className="rounded-lg border border-[#303832] bg-[#181C19]">
        <div className="flex items-center justify-between border-b border-[#303832] px-5 py-3.5">
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-[#E16D64]" />
            <h2 className="text-sm font-semibold">Defective Batches Queue</h2>
          </div>
          <Link to="/batches" className="font-mono text-[11px] text-[#C7F36B] hover:underline">
            VIEW ALL →
          </Link>
        </div>
        <div className="divide-y divide-[#303832]">
          {(defective.data?.batches || []).map((batch) => (
            <div
              key={batch.id}
              className="flex flex-wrap items-center justify-between gap-3 px-5 py-3.5 hover:bg-[#202622]/50"
            >
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <Link
                    to={`/batches/${batch.id}`}
                    className="font-mono text-sm font-semibold text-[#C7F36B] hover:underline"
                  >
                    {batch.id}
                  </Link>
                  <StatusBadge status={batch.evidence_status} />
                  {batch.defect_code && (
                    <span className="font-mono text-[11px] text-[#929B91]">{batch.defect_code}</span>
                  )}
                </div>
                <div className="flex items-center gap-1.5">
                  <StageChip stage="raw_material" missing={(batch.missing_stages || []).includes("raw_material")} />
                  <StageChip stage="furnace" missing={(batch.missing_stages || []).includes("furnace")} />
                  <StageChip stage="assembly" missing={(batch.missing_stages || []).includes("assembly")} />
                  <StageChip stage="quality_control" missing={(batch.missing_stages || []).includes("quality_control")} />
                </div>
              </div>
              <button
                type="button"
                disabled={createInv.isPending}
                onClick={async () => {
                  const inv = await createInv.mutateAsync(batch.id);
                  navigate(`/investigations/${inv.id}`);
                }}
                className="inline-flex items-center gap-1.5 rounded border border-[#303832] bg-[#202622] px-3 py-1.5 font-mono text-[11px] text-[#F0F2EC] hover:border-[#C7F36B] hover:text-[#C7F36B]"
              >
                <PlayCircle className="h-3.5 w-3.5" />
                INVESTIGATE
                <ArrowRight className="h-3 w-3" />
              </button>
            </div>
          ))}
        </div>
      </section>

      {/* Stage Coverage */}
      <section className="rounded-lg border border-[#303832] bg-[#181C19] p-5">
        <div className="mb-4 flex items-center gap-2">
          <Layers className="h-4 w-4 text-[#C7F36B]" />
          <h2 className="text-sm font-semibold">4-Stage Genealogy Coverage</h2>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {data.stage_coverage.map((sc) => (
            <div key={sc.stage} className="rounded border border-[#303832] bg-[#101211] p-3.5">
              <p className="font-mono text-[10px] uppercase tracking-wider text-[#929B91]">
                {sc.stage.replace(/_/g, " ")}
              </p>
              <p className="mt-1 font-mono text-lg font-semibold text-[#F0F2EC]">
                {sc.coverage_pct.toFixed(1)}%
              </p>
              <div className="mt-2 h-1.5 w-full overflow-hidden rounded bg-[#202622]">
                <div
                  className={`h-full ${sc.missing_batches > 0 ? "bg-[#E8AD52]" : "bg-[#C7F36B]"}`}
                  style={{ width: `${sc.coverage_pct}%` }}
                />
              </div>
              <p className="mt-1.5 font-mono text-[10px] text-[#929B91]">
                {sc.recorded_batches} recorded · {sc.missing_batches} missing
              </p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
