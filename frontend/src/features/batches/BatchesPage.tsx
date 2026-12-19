import { useState } from "react";
import { Link } from "react-router-dom";
import { useBatches } from "../../hooks/useTraceforge";
import { EmptyState, ErrorBanner, LoadingState, StageChip, StatusBadge } from "../../components/ui/StateViews";

export function BatchesPage() {
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [evidenceFilter, setEvidenceFilter] = useState<string>("");
  const query = useBatches({
    status: statusFilter || undefined,
    evidence_status: evidenceFilter || undefined,
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-widest text-[#C7F36B]">
            Batch Genealogy Index
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight">Production Batches</h1>
        </div>
        <div className="flex flex-wrap gap-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded border border-[#303832] bg-[#181C19] px-3 py-1.5 font-mono text-xs text-[#F0F2EC]"
          >
            <option value="">All statuses</option>
            <option value="defective">defective</option>
            <option value="pass">pass</option>
          </select>
          <select
            value={evidenceFilter}
            onChange={(e) => setEvidenceFilter(e.target.value)}
            className="rounded border border-[#303832] bg-[#181C19] px-3 py-1.5 font-mono text-xs text-[#F0F2EC]"
          >
            <option value="">All evidence</option>
            <option value="complete">complete</option>
            <option value="insufficient_evidence">insufficient_evidence</option>
          </select>
        </div>
      </div>

      {query.isLoading ? (
        <LoadingState label="Loading batches..." />
      ) : query.isError ? (
        <ErrorBanner error={query.error} onRetry={() => query.refetch()} />
      ) : (query.data?.batches.length || 0) === 0 ? (
        <EmptyState
          title="No Matching Batches"
          description="Try clearing filters or seed demo data from Datasets."
        />
      ) : (
        <div className="overflow-x-auto rounded-lg border border-[#303832] bg-[#181C19]">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#303832] bg-[#202622] font-mono text-[10px] uppercase tracking-wider text-[#929B91]">
              <tr>
                <th className="px-4 py-3">Batch ID</th>
                <th className="px-4 py-3">Product / Lot</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Evidence</th>
                <th className="px-4 py-3">Stages</th>
                <th className="px-4 py-3">Defect</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#303832]">
              {query.data?.batches.map((b) => (
                <tr key={b.id} className="hover:bg-[#202622]/40">
                  <td className="px-4 py-3">
                    <Link
                      to={`/batches/${b.id}`}
                      className="font-mono font-semibold text-[#C7F36B] hover:underline"
                    >
                      {b.id}
                    </Link>
                  </td>
                  <td className="px-4 py-3">
                    <p className="font-mono text-[#F0F2EC]">{b.product_code || "—"}</p>
                    <p className="font-mono text-[10px] text-[#929B91]">{b.lot_code || b.supplier_id || "—"}</p>
                  </td>
                  <td className="px-4 py-3"><StatusBadge status={b.status} /></td>
                  <td className="px-4 py-3"><StatusBadge status={b.evidence_status} /></td>
                  <td className="px-4 py-3">
                    <div className="flex gap-1">
                      <StageChip stage="raw_material" missing={(b.missing_stages || []).includes("raw_material")} />
                      <StageChip stage="furnace" missing={(b.missing_stages || []).includes("furnace")} />
                      <StageChip stage="assembly" missing={(b.missing_stages || []).includes("assembly")} />
                      <StageChip stage="quality_control" missing={(b.missing_stages || []).includes("quality_control")} />
                    </div>
                  </td>
                  <td className="px-4 py-3 font-mono text-[11px] text-[#929B91]">
                    {b.defect_code || "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
