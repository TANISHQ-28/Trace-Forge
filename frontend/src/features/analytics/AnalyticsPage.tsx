import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useAnalyticsOverview } from "../../hooks/useTraceforge";
import { ErrorBanner, LoadingState } from "../../components/ui/StateViews";

export function AnalyticsPage() {
  const query = useAnalyticsOverview();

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
