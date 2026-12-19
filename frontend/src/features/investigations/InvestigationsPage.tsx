import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { GitBranch, PlayCircle } from "lucide-react";
import { useBatches, useCreateInvestigation, useInvestigations } from "../../hooks/useTraceforge";
import { EmptyState, ErrorBanner, LoadingState, PriorityBadge } from "../../components/ui/StateViews";
import { JudgeJumpPills } from "../../components/ui/JudgeJumpPills";

export function InvestigationsPage() {
  const navigate = useNavigate();
  const invQuery = useInvestigations();
  const batchesQuery = useBatches();
  const createInv = useCreateInvestigation();
  const [selectedBatch, setSelectedBatch] = useState("BT-2048");

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-widest text-[#C7F36B]">
            Deterministic Root-Cause Engine
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight">Investigations</h1>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={selectedBatch}
            onChange={(e) => setSelectedBatch(e.target.value)}
            className="rounded border border-[#303832] bg-[#181C19] px-3 py-1.5 font-mono text-xs text-[#F0F2EC]"
          >
            {(batchesQuery.data?.batches || []).map((b) => (
              <option key={b.id} value={b.id}>
                {b.id} ({b.status})
              </option>
            ))}
          </select>
          <button
            type="button"
            disabled={createInv.isPending}
            onClick={async () => {
              const inv = await createInv.mutateAsync(selectedBatch);
              navigate(`/investigations/${inv.id}`);
            }}
            className="inline-flex items-center gap-1.5 rounded border border-[#C7F36B] bg-[#C7F36B]/10 px-3 py-1.5 font-mono text-xs text-[#C7F36B] hover:bg-[#C7F36B]/20"
          >
            <PlayCircle className="h-3.5 w-3.5" />
            {createInv.isPending ? "SCORING..." : "NEW INVESTIGATION"}
          </button>
        </div>
      </div>

      <JudgeJumpPills />

      {createInv.isError && <ErrorBanner error={createInv.error} />}

      {invQuery.isLoading ? (
        <LoadingState label="Loading investigations..." />
      ) : invQuery.isError ? (
        <ErrorBanner error={invQuery.error} onRetry={() => invQuery.refetch()} />
      ) : (invQuery.data?.investigations.length || 0) === 0 ? (
        <EmptyState
          title="No Investigations Run Yet"
          description="Select a batch (e.g. BT-2048, BT-2058, or BT-2061) and click New Investigation to generate a ranked graph."
        />
      ) : (
        <div className="divide-y divide-[#303832] rounded-lg border border-[#303832] bg-[#181C19]">
          {invQuery.data?.investigations.map((inv) => (
            <Link
              key={inv.id}
              to={`/investigations/${inv.id}`}
              className="flex flex-wrap items-center justify-between gap-3 px-5 py-4 hover:bg-[#202622]/50"
            >
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <GitBranch className="h-4 w-4 text-[#C7F36B]" />
                  <span className="font-mono text-sm font-semibold text-[#C7F36B]">{inv.id}</span>
                  <span className="font-mono text-xs text-[#F0F2EC]">· {inv.batch_id}</span>
                  <PriorityBadge tier={inv.priority_tier} />
                </div>
                <p className="text-xs text-[#929B91]">{inv.summary}</p>
              </div>
              <div className="text-right font-mono text-xs">
                <p className="text-[#F0F2EC]">
                  {inv.top_candidate_score !== null && inv.top_candidate_score !== undefined
                    ? `${inv.top_candidate_score.toFixed(1)}/100`
                    : "—"}
                </p>
                <p className="text-[10px] text-[#929B91]">
                  {inv.contradictory_evidence_count} contra · {(inv.missing_evidence || []).length} missing
                </p>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
