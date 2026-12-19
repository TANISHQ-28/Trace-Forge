import { useMemo } from "react";
import { useNavigate } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { ArrowRight, PlayCircle, TrendingUp } from "lucide-react";
import {
  useAnalyticsOverview,
  useAnomalies,
  useBatches,
  useCreateInvestigation,
} from "../../hooks/useTraceforge";
import { ErrorBanner, LoadingState } from "../../components/ui/StateViews";

export function AnalyticsPage() {
  const navigate = useNavigate();
  const query = useAnalyticsOverview();
  const anomaliesQuery = useAnomalies();
  const batchesQuery = useBatches();
  const createInv = useCreateInvestigation();

  const driftRows = useMemo(() => {
    const anomalies = anomaliesQuery.data?.anomalies || [];
    const batches = batchesQuery.data?.batches || [];
    const batchStatusMap = new Map(batches.map((b) => [b.id, b.status]));

    const grouped = new Map<
      string,
      {
        entity_id: string;
        stage: string;
        anomaly_count: number;
        batches: Set<string>;
        defective_batches: Set<string>;
        latest_batch: string;
      }
    >();

    for (const a of anomalies) {
      if (a.entity_id.startsWith("MISSING:")) continue;
      const key = `${a.entity_id}::${a.stage}`;
      const existing = grouped.get(key) || {
        entity_id: a.entity_id,
        stage: a.stage,
        anomaly_count: 0,
        batches: new Set<string>(),
        defective_batches: new Set<string>(),
        latest_batch: a.batch_id,
      };
      existing.anomaly_count += 1;
      existing.batches.add(a.batch_id);
      if (batchStatusMap.get(a.batch_id) === "defective") {
        existing.defective_batches.add(a.batch_id);
      }
      if (a.batch_id > existing.latest_batch) {
        existing.latest_batch = a.batch_id;
      }
      grouped.set(key, existing);
    }

    return Array.from(grouped.values())
      .map((item) => {
        const touched = item.batches.size;
        const defective = item.defective_batches.size;
        return {
          entity_id: item.entity_id,
          stage: item.stage,
          anomaly_count: item.anomaly_count,
          batches_touched: touched,
          defect_rate_pct: touched > 0 ? Math.round((defective / touched) * 1000) / 10 : 0,
          latest_batch: item.latest_batch,
        };
      })
      .sort((a, b) => b.anomaly_count - a.anomaly_count || b.defect_rate_pct - a.defect_rate_pct);
  }, [anomaliesQuery.data, batchesQuery.data]);

  if (query.isLoading) return <LoadingState label="Loading analytics overview..." />;
  if (query.isError) return <ErrorBanner error={query.error} onRetry={() => query.refetch()} />;

  const data = query.data;
  if (!data) return null;

  const byStageData = Object.entries(data.anomalies_by_stage).map(([name, count]) => ({ name, count }));
  const bySeverityData = Object.entries(data.anomalies_by_severity).map(([name, count]) => ({ name, count }));

  return (
    <div className="space-y-6">
      <div>
        <p className="font-mono text-[11px] uppercase tracking-widest text-[#C7F36B]">
          Deterministic Telemetry Rollup
        </p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight">Analytics</h1>
      </div>

      {/* Systemic Drift / Repeat-Offender Comparison Card */}
      <section className="rounded-lg border border-[#303832] bg-[#181C19] p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <TrendingUp className="h-4 w-4 text-[#E8AD52]" />
            <h2 className="text-sm font-semibold">Asset &amp; Supplier Anomaly Drift</h2>
          </div>
          <span className="font-mono text-[10px] uppercase tracking-wider text-[#929B91]">
            Repeat-Offender Comparison
          </span>
        </div>

        {driftRows.length === 0 ? (
          <p className="text-xs text-[#929B91]">No asset or supplier anomalies detected yet.</p>
        ) : (
          <div className="space-y-3">
            {driftRows.map((row) => (
              <div
                key={`${row.entity_id}-${row.stage}`}
                className="flex flex-wrap items-center justify-between gap-3 rounded border border-[#303832] bg-[#101211] p-3.5"
              >
                <div className="min-w-[200px] flex-1 space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-sm font-semibold text-[#C7F36B]">
                      {row.entity_id}
                    </span>
                    <span className="rounded border border-[#303832] bg-[#181C19] px-1.5 py-0.5 font-mono text-[10px] text-[#929B91]">
                      {row.stage}
                    </span>
                    <span className="font-mono text-[11px] text-[#F0F2EC]">
                      {row.anomaly_count} anomal{row.anomaly_count === 1 ? "y" : "ies"} ·{" "}
                      {row.batches_touched} batch{row.batches_touched === 1 ? "" : "es"} touched
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="h-1.5 w-44 overflow-hidden rounded bg-[#202622]">
                      <div
                        className={`h-full ${
                          row.defect_rate_pct >= 80 ? "bg-[#E16D64]" : "bg-[#E8AD52]"
                        }`}
                        style={{ width: `${Math.min(100, row.defect_rate_pct)}%` }}
                      />
                    </div>
                    <span className="font-mono text-[11px] font-semibold text-[#E8AD52]">
                      {row.defect_rate_pct.toFixed(1)}% defect rate
                    </span>
                  </div>
                </div>
                <button
                  type="button"
                  disabled={createInv.isPending}
                  onClick={async () => {
                    const inv = await createInv.mutateAsync(row.latest_batch);
                    navigate(`/investigations/${inv.id}`);
                  }}
                  className="inline-flex items-center gap-1.5 rounded border border-[#303832] bg-[#202622] px-3 py-1.5 font-mono text-[11px] text-[#F0F2EC] hover:border-[#C7F36B] hover:text-[#C7F36B] disabled:opacity-40"
                >
                  <PlayCircle className="h-3.5 w-3.5" />
                  INVESTIGATE {row.latest_batch}
                  <ArrowRight className="h-3 w-3" />
                </button>
              </div>
            ))}
          </div>
        )}
      </section>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-lg border border-[#303832] bg-[#181C19] p-5">
          <h2 className="mb-4 text-sm font-semibold">Anomalies by Stage</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={byStageData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#202622" />
                <XAxis dataKey="name" stroke="#929B91" tick={{ fontSize: 11 }} />
                <YAxis stroke="#929B91" tick={{ fontSize: 11 }} allowDecimals={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#101211",
                    border: "1px solid #303832",
                    fontSize: "12px",
                  }}
                />
                <Bar dataKey="count" fill="#C7F36B" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-lg border border-[#303832] bg-[#181C19] p-5">
          <h2 className="mb-4 text-sm font-semibold">Anomalies by Severity</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={bySeverityData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#202622" />
                <XAxis dataKey="name" stroke="#929B91" tick={{ fontSize: 11 }} />
                <YAxis stroke="#929B91" tick={{ fontSize: 11 }} allowDecimals={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#101211",
                    border: "1px solid #303832",
                    fontSize: "12px",
                  }}
                />
                <Bar dataKey="count" fill="#E8AD52" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <section className="overflow-x-auto rounded-lg border border-[#303832] bg-[#181C19]">
        <div className="border-b border-[#303832] px-5 py-3.5">
          <h2 className="text-sm font-semibold">Top Flagged Assets &amp; Suppliers</h2>
        </div>
        <table className="w-full text-left text-xs">
          <thead className="bg-[#202622] font-mono text-[10px] uppercase tracking-wider text-[#929B91]">
            <tr>
              <th className="px-5 py-3">Entity</th>
              <th className="px-5 py-3">Stage</th>
              <th className="px-5 py-3">Total Anomalies</th>
              <th className="px-5 py-3">Critical / High</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#303832]">
            {data.top_flagged_entities.map((item) => (
              <tr key={`${item.entity_id}-${item.stage}`}>
                <td className="px-5 py-3 font-mono font-semibold text-[#C7F36B]">{item.entity_id}</td>
                <td className="px-5 py-3 font-mono">{item.stage}</td>
                <td className="px-5 py-3 font-mono">{item.anomaly_count}</td>
                <td className="px-5 py-3 font-mono text-[#E16D64]">{item.critical_or_high_count}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
