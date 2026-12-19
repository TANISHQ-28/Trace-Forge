import { useState } from "react";
import { useInvestigationEvidence, useInvestigations } from "../../hooks/useTraceforge";
import { EmptyState, ErrorBanner, LoadingState, PriorityBadge } from "../../components/ui/StateViews";

export function EvidencePage() {
  const invQuery = useInvestigations();
  const [selectedId, setSelectedId] = useState<string>("");
  const activeId = selectedId || invQuery.data?.investigations[0]?.id || "";
  const evQuery = useInvestigationEvidence(activeId);

  if (invQuery.isLoading) return <LoadingState label="Loading investigations for evidence..." />;
  if (invQuery.isError) return <ErrorBanner error={invQuery.error} onRetry={() => invQuery.refetch()} />;

  if ((invQuery.data?.investigations.length || 0) === 0) {
    return (
      <EmptyState
        title="No Evidence Links Yet"
        description="Run an investigation on any batch from Dashboard or Investigations to inspect supporting, contradictory, and missing evidence."
      />
    );
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-widest text-[#C7F36B]">
            Traceable Audit Trail
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight">Evidence Explorer</h1>
        </div>
        <select
          value={activeId}
          onChange={(e) => setSelectedId(e.target.value)}
          className="rounded border border-[#303832] bg-[#181C19] px-3 py-1.5 font-mono text-xs text-[#F0F2EC]"
        >
          {(invQuery.data?.investigations || []).map((inv) => (
            <option key={inv.id} value={inv.id}>
              {inv.id} · {inv.batch_id} ({inv.priority_tier})
            </option>
          ))}
        </select>
      </div>

      {evQuery.isLoading ? (
        <LoadingState label="Loading evidence links..." />
      ) : evQuery.isError ? (
        <ErrorBanner error={evQuery.error} onRetry={() => evQuery.refetch()} />
      ) : (
        <div className="divide-y divide-[#303832] rounded-lg border border-[#303832] bg-[#181C19]">
          {evQuery.data?.evidence_links.map((ev) => (
            <div key={ev.id} className="p-4">
              <div className="flex flex-wrap items-center gap-2">
                <PriorityBadge
                  tier={
                    ev.evidence_type === "missing"
                      ? "insufficient_evidence"
                      : ev.evidence_type === "contradictory"
                      ? "moderate"
                      : "low"
                  }
                />
                <span className="font-mono text-xs font-semibold text-[#F0F2EC]">
                  {ev.stage} · {ev.entity_id || "—"}
                </span>
                {ev.reference_batch_id && (
                  <span className="font-mono text-[10px] text-[#929B91]">
                    ref: {ev.reference_batch_id}
                  </span>
                )}
              </div>
              <p className="mt-1.5 text-xs text-[#929B91]">{ev.summary}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
