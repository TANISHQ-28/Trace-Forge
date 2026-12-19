import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, PlayCircle } from "lucide-react";
import { useAnomalies, useBatchDetail, useCreateInvestigation } from "../../hooks/useTraceforge";
import { ErrorBanner, LoadingState, PriorityBadge, StatusBadge } from "../../components/ui/StateViews";

export function BatchDetailPage() {
  const { batchId = "" } = useParams();
  const navigate = useNavigate();
  const batchQuery = useBatchDetail(batchId);
  const anomaliesQuery = useAnomalies({ batch_id: batchId });
  const createInv = useCreateInvestigation();

  if (batchQuery.isLoading) return <LoadingState label={`Loading ${batchId}...`} />;
  if (batchQuery.isError) return <ErrorBanner error={batchQuery.error} onRetry={() => batchQuery.refetch()} />;

  const batch = batchQuery.data;
  if (!batch) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Link
            to="/batches"
            className="inline-flex items-center gap-1.5 font-mono text-[11px] text-[#929B91] hover:text-[#C7F36B]"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            BACK TO BATCHES
          </Link>
          <div className="mt-2 flex flex-wrap items-center gap-3">
            <h1 className="font-mono text-2xl font-semibold text-[#F0F2EC]">{batch.id}</h1>
            <StatusBadge status={batch.status} />
            <StatusBadge status={batch.evidence_status} />
          </div>
        </div>
        <button
          type="button"
          disabled={createInv.isPending}
          onClick={async () => {
            const inv = await createInv.mutateAsync(batch.id);
            navigate(`/investigations/${inv.id}`);
          }}
          className="inline-flex items-center gap-2 rounded border border-[#C7F36B] bg-[#C7F36B]/10 px-4 py-2 font-mono text-xs text-[#C7F36B] hover:bg-[#C7F36B]/20"
        >
          <PlayCircle className="h-4 w-4" />
          {createInv.isPending ? "RUNNING..." : "RUN INVESTIGATION"}
        </button>
      </div>

      {/* 4-Stage Ordered Timeline */}
      <section className="rounded-lg border border-[#303832] bg-[#181C19] p-5">
        <h2 className="text-sm font-semibold">4-Stage Genealogy Timeline</h2>
        <div className="mt-4 grid gap-3 md:grid-cols-2 lg:grid-cols-4">
          {(batch.timeline || []).map((evt) => {
            const isMissing = evt.status === "missing";
            return (
              <div
                key={evt.stage}
                className={`rounded border p-4 ${
                  isMissing
                    ? "border-dashed border-[#E8AD52] bg-[#E8AD52]/5"
                    : "border-[#303832] bg-[#101211]"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-[10px] uppercase tracking-wider text-[#929B91]">
                    {evt.stage.replace(/_/g, " ")}
                  </span>
                  <StatusBadge status={evt.status} />
                </div>
                <p className="mt-2 font-mono text-sm font-semibold text-[#F0F2EC]">
                  {evt.entity_id || "MISSING RECORD"}
                </p>
                {evt.timestamp && (
                  <p className="mt-0.5 font-mono text-[10px] text-[#929B91]">{evt.timestamp}</p>
                )}
                <dl className="mt-3 space-y-1 border-t border-[#303832] pt-2 text-[11px]">
                  {Object.entries(evt.metrics || {}).map(([k, v]) => (
                    <div key={k} className="flex justify-between gap-2">
                      <dt className="truncate text-[#929B91]">{k}</dt>
                      <dd className="font-mono text-[#F0F2EC]">{String(v)}</dd>
                    </div>
                  ))}
                  {isMissing && (
                    <p className="font-mono text-[11px] text-[#E8AD52]">
                      Upstream telemetry absent — insufficient evidence.
                    </p>
                  )}
                </dl>
              </div>
            );
          })}
        </div>
      </section>

      {/* Detected Anomalies */}
      <section className="rounded-lg border border-[#303832] bg-[#181C19]">
        <div className="border-b border-[#303832] px-5 py-3.5">
          <h2 className="text-sm font-semibold">Detected Anomalies</h2>
        </div>
        {(anomaliesQuery.data?.anomalies.length || 0) === 0 ? (
          <p className="px-5 py-6 text-xs text-[#929B91]">
            No anomalies detected for {batch.id}.
          </p>
        ) : (
          <div className="divide-y divide-[#303832]">
            {anomaliesQuery.data?.anomalies.map((a) => (
              <div key={a.id} className="px-5 py-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-[#F0F2EC]">
                      {a.anomaly_code}
                    </span>
                    <PriorityBadge tier={a.severity} />
                    <span className="font-mono text-[10px] text-[#929B91]">
                      {a.stage} · {a.entity_id} · {a.detection_method}
                    </span>
                  </div>
                  {a.z_score !== null && a.z_score !== undefined && (
                    <span className="font-mono text-[11px] text-[#E8AD52]">
                      z={a.z_score.toFixed(2)}
                    </span>
                  )}
                </div>
                <p className="mt-1.5 text-xs text-[#929B91]">{a.explanation}</p>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
