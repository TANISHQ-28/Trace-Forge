import { useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Background, Controls, Edge, Node, ReactFlow } from "@xyflow/react";
import { AlertTriangle, ArrowLeft, Info, Sparkles, X } from "lucide-react";
import {
  useAiExplain,
  useAiQuery,
  useInvestigationDetail,
  useInvestigationGraph,
  useInvestigations,
} from "../../hooks/useTraceforge";
import { ErrorBanner, LoadingState, PriorityBadge, StatusBadge } from "../../components/ui/StateViews";
import { AiResponse, GraphNodeData } from "../../types/api";
import { WhatIfScoringDrawer } from "./WhatIfScoringDrawer";

const SCORE_FIELDS = [
  { key: "spec_breach_score", label: "Spec Breach" },
  { key: "deviation_score", label: "Target Deviation" },
  { key: "zscore_score", label: "Peer Z-Score" },
  { key: "recurrence_score", label: "Recurrence (48h)" },
  { key: "contradictory_penalty", label: "Contradictory Penalty" },
  { key: "final_score", label: "Final Score" },
] as const;

export function InvestigationDetailPage() {
  const { investigationId = "" } = useParams();
  const detailQuery = useInvestigationDetail(investigationId);
  const graphQuery = useInvestigationGraph(investigationId);
  const allInvestigations = useInvestigations();
  const aiExplain = useAiExplain();
  const aiQuery = useAiQuery();
  const [selectedNode, setSelectedNode] = useState<GraphNodeData | null>(null);
  const [aiResult, setAiResult] = useState<AiResponse | null>(null);
  const [question, setQuestion] = useState("");
  const [compareId, setCompareId] = useState("");

  const flowNodes: Node[] = useMemo(() => {
    return (graphQuery.data?.nodes || []).map((n) => ({
      id: n.id,
      position: n.position,
      data: {
        label: String(n.data.label || n.id),
      },
      style: {
        borderRadius: "6px",
        padding: "10px 12px",
        fontSize: "11px",
        fontFamily: "'IBM Plex Mono', monospace",
        minWidth: "180px",
        ...(n.style || {}),
      },
    }));
  }, [graphQuery.data]);

  const flowEdges: Edge[] = useMemo(() => {
    return (graphQuery.data?.edges || []).map((e) => ({
      id: e.id,
      source: e.source,
      target: e.target,
      label: e.label || undefined,
      animated: e.animated,
      style: e.style || undefined,
      labelStyle: { fill: "#929B91", fontSize: 10, fontFamily: "'IBM Plex Mono', monospace" },
      labelBgStyle: { fill: "#101211" },
    }));
  }, [graphQuery.data]);

  if (detailQuery.isLoading || graphQuery.isLoading) {
    return <LoadingState label="Loading investigation graph & evidence..." />;
  }
  if (detailQuery.isError) {
    return <ErrorBanner error={detailQuery.error} onRetry={() => detailQuery.refetch()} />;
  }
  if (graphQuery.isError) {
    return <ErrorBanner error={graphQuery.error} onRetry={() => graphQuery.refetch()} />;
  }

  const inv = detailQuery.data;
  const graphNodes = graphQuery.data?.nodes || [];
  if (!inv) return null;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link
            to="/investigations"
            className="inline-flex items-center gap-1.5 font-mono text-[11px] text-[#929B91] hover:text-[#C7F36B]"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            BACK TO INVESTIGATIONS
          </Link>
          <div className="mt-2 flex flex-wrap items-center gap-3">
            <h1 className="font-mono text-2xl font-semibold text-[#F0F2EC]">{inv.id}</h1>
            <Link
              to={`/batches/${inv.batch_id}`}
              className="font-mono text-sm text-[#C7F36B] hover:underline"
            >
              {inv.batch_id}
            </Link>
            <PriorityBadge tier={inv.priority_tier} />
            <StatusBadge status={inv.status} />
          </div>
          <p className="mt-1.5 max-w-3xl text-xs text-[#929B91]">{inv.summary}</p>
        </div>
        <div className="rounded border border-[#303832] bg-[#181C19] px-4 py-2 text-right font-mono">
          <p className="text-[10px] uppercase text-[#929B91]">Top Score</p>
          <p className="text-xl font-semibold text-[#C7F36B]">
            {inv.top_candidate_score !== null && inv.top_candidate_score !== undefined
              ? `${inv.top_candidate_score.toFixed(1)}/100`
              : "N/A"}
          </p>
        </div>
      </div>

      {/* Missing Evidence Guardrail Banner */}
      {(inv.missing_evidence || []).length > 0 && (
        <div className="rounded-lg border border-dashed border-[#E8AD52] bg-[#E8AD52]/10 p-4">
          <div className="flex items-start gap-2.5">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-[#E8AD52]" />
            <div>
              <p className="font-mono text-xs font-semibold uppercase tracking-wider text-[#E8AD52]">
                Insufficient Evidence Guardrail Active
              </p>
              <ul className="mt-1 space-y-0.5 text-xs text-[#F0F2EC]">
                {(inv.missing_evidence || []).map((item) => (
                  <li key={item}>• {item}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* Inline What-If Scoring Drawer */}
      <WhatIfScoringDrawer batchId={inv.batch_id} />

      {/* Mobile-Friendly Node Selector Fallback */}
      <div className="flex flex-wrap items-center gap-2 rounded-lg border border-[#303832] bg-[#181C19] px-4 py-2.5">
        <span className="font-mono text-[10px] uppercase tracking-wider text-[#929B91]">
          Inspect Node:
        </span>
        <select
          value={selectedNode?.id || ""}
          onChange={(e) => {
            const match = graphNodes.find((n) => n.id === e.target.value) || null;
            setSelectedNode(match);
          }}
          className="rounded border border-[#303832] bg-[#101211] px-2.5 py-1 font-mono text-xs text-[#F0F2EC]"
        >
          <option value="">Select node or click graph…</option>
          {graphNodes.map((n) => (
            <option key={n.id} value={n.id}>
              [{n.type}] {String(n.data.label || n.id)}
            </option>
          ))}
        </select>
        {selectedNode && (
          <button
            type="button"
            onClick={() => setSelectedNode(null)}
            className="font-mono text-[10px] text-[#929B91] hover:text-[#C7F36B]"
          >
            CLEAR
          </button>
        )}
      </div>

      {/* React Flow Canvas + Inspector Drawer */}
      <div className="grid gap-4 lg:grid-cols-12">
        <div
          className={`h-[440px] overflow-hidden rounded-lg border border-[#303832] bg-[#101211] ${
            selectedNode ? "lg:col-span-8" : "lg:col-span-12"
          }`}
        >
          <ReactFlow
            nodes={flowNodes}
            edges={flowEdges}
            fitView
            onNodeClick={(_, node) => {
              const found = graphNodes.find((gn) => gn.id === node.id) || null;
              setSelectedNode(found);
            }}
          >
            <Background color="#202622" gap={20} />
            <Controls />
          </ReactFlow>
        </div>

        {selectedNode && (
          <aside className="flex flex-col rounded-lg border border-[#303832] bg-[#181C19] p-4 lg:col-span-4">
            <div className="flex items-start justify-between gap-2 border-b border-[#303832] pb-3">
              <div>
                <p className="font-mono text-[10px] uppercase tracking-wider text-[#C7F36B]">
                  {selectedNode.type.replace(/_/g, " ")}
                </p>
                <h2 className="mt-0.5 font-mono text-sm font-semibold text-[#F0F2EC]">
                  {String(selectedNode.data.label || selectedNode.id)}
                </h2>
              </div>
              <button
                type="button"
                onClick={() => setSelectedNode(null)}
                className="rounded p-1 text-[#929B91] hover:bg-[#202622] hover:text-[#F0F2EC]"
                aria-label="Close inspector"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="mt-3 flex-1 space-y-2 overflow-y-auto text-xs">
              <p className="font-mono text-[10px] text-[#929B91]">{selectedNode.id}</p>
              <dl className="space-y-1.5 border-t border-[#303832] pt-2">
                {Object.entries(selectedNode.data)
                  .filter(([k]) => k !== "label")
                  .map(([k, v]) => (
                    <div key={k} className="space-y-0.5">
                      <dt className="font-mono text-[10px] uppercase text-[#929B91]">{k}</dt>
                      <dd className="break-words font-mono text-[11px] text-[#F0F2EC]">
                        {typeof v === "object" && v !== null ? JSON.stringify(v, null, 2) : String(v ?? "—")}
                      </dd>
                    </div>
                  ))}
              </dl>
            </div>
          </aside>
        )}
      </div>

      {/* Ranked Candidates & Itemized Score Breakdown */}
      <section className="space-y-3">
        <h2 className="text-sm font-semibold">Ranked Candidates &amp; Score Breakdown</h2>
        {(inv.candidates || []).length === 0 ? (
          <div className="flex items-center gap-2 rounded-lg border border-dashed border-[#303832] bg-[#181C19] p-5 text-xs text-[#929B91]">
            <Info className="h-4 w-4 text-[#E8AD52]" />
            No rankable upstream anomaly candidates for this batch. Evidence remains insufficient for causal attribution.
          </div>
        ) : (
          <div className="grid gap-4">
            {(inv.candidates || []).map((cand) => (
              <div
                key={cand.id}
                className={`rounded-lg border bg-[#181C19] p-5 ${
                  cand.rank === 1 ? "border-[#C7F36B]/50" : "border-[#303832]"
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-sm font-semibold text-[#C7F36B]">
                      #{cand.rank} {cand.entity_id}
                    </span>
                    <span className="font-mono text-xs text-[#929B91]">
                      {cand.stage} · {cand.anomaly_code}
                    </span>
                    <PriorityBadge tier={cand.priority_tier} />
                  </div>
                  <span className="font-mono text-lg font-semibold text-[#F0F2EC]">
                    {cand.score.toFixed(1)} / 100
                  </span>
                </div>
                <p className="mt-2 text-xs text-[#929B91]">{cand.ranking_explanation}</p>

                <div className="mt-4 grid gap-2 sm:grid-cols-3 lg:grid-cols-6">
                  {SCORE_FIELDS.map(({ key, label }) => {
                    const val = (cand.score_breakdown || {})[key] ?? 0;
                    const isPenalty = key === "contradictory_penalty" && val < 0;
                    return (
                      <div key={key} className="rounded border border-[#303832] bg-[#101211] p-2.5">
                        <p className="font-mono text-[9px] uppercase tracking-wider text-[#929B91]">
                          {label}
                        </p>
                        <p
                          className={`mt-1 font-mono text-sm font-semibold ${
                            isPenalty
                              ? "text-[#E8AD52]"
                              : key === "final_score"
                              ? "text-[#C7F36B]"
                              : "text-[#F0F2EC]"
                          }`}
                        >
                          {val > 0 && key !== "final_score" ? `+${val.toFixed(1)}` : val.toFixed(1)}
                        </p>
                      </div>
                    );
                  })}
                </div>

                {(cand.contradictory_evidence || []).length > 0 && (
                  <div className="mt-4 space-y-2 rounded border border-[#E8AD52]/50 bg-[#E8AD52]/5 p-3">
                    <p className="font-mono text-[10px] uppercase tracking-wider text-[#E8AD52]">
                      Passing-Batch Contradiction Comparison ({(cand.contradictory_evidence || []).length})
                    </p>
                    <div className="grid gap-2 md:grid-cols-2">
                      {(cand.contradictory_evidence || []).map((c, idx) => (
                        <div
                          key={idx}
                          className="rounded border border-[#303832] bg-[#101211] p-3 text-xs"
                        >
                          <div className="grid grid-cols-2 gap-2 font-mono">
                            <div className="rounded border border-[#E16D64]/40 bg-[#E16D64]/10 p-2">
                              <p className="text-[9px] uppercase text-[#E16D64]">
                                Defective ({inv.batch_id})
                              </p>
                              <p className="mt-0.5 text-sm font-semibold text-[#F0F2EC]">
                                {c.defective_value !== undefined && c.defective_value !== null
                                  ? String(c.defective_value)
                                  : "—"}
                              </p>
                            </div>
                            <div className="rounded border border-[#C7F36B]/40 bg-[#C7F36B]/10 p-2">
                              <p className="text-[9px] uppercase text-[#C7F36B]">
                                Passing ({String(c.reference_batch_id || "REF")})
                              </p>
                              <p className="mt-0.5 text-sm font-semibold text-[#F0F2EC]">
                                {c.observed_value !== undefined && c.observed_value !== null
                                  ? String(c.observed_value)
                                  : "—"}
                              </p>
                            </div>
                          </div>
                          <p className="mt-2 font-mono text-[10px] text-[#929B91]">
                            {String(c.entity_id || cand.entity_id)} · {String(c.metric_name || cand.metric_name)}
                          </p>
                          <p className="mt-1 text-[11px] text-[#F0F2EC]">
                            {String(c.summary || JSON.stringify(c))}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Grounded AI Assistant Panel */}
      <section className="rounded-lg border border-[#303832] bg-[#181C19] p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-[#C7F36B]" />
            <h2 className="text-sm font-semibold">Grounded Investigation Assistant</h2>
            {aiResult && (
              <span
                className={`rounded border px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider ${
                  aiResult.ai_mode === "gemini"
                    ? "border-[#C7F36B]/50 bg-[#C7F36B]/10 text-[#C7F36B]"
                    : "border-[#E8AD52]/60 bg-[#E8AD52]/10 text-[#E8AD52]"
                }`}
              >
                {aiResult.ai_mode}
              </span>
            )}
          </div>
          <button
            type="button"
            disabled={aiExplain.isPending}
            onClick={async () => {
              const res = await aiExplain.mutateAsync(inv.id);
              setAiResult(res);
            }}
            className="inline-flex items-center gap-1.5 rounded border border-[#C7F36B]/60 bg-[#C7F36B]/10 px-3 py-1.5 font-mono text-[11px] text-[#C7F36B] hover:bg-[#C7F36B]/20 disabled:opacity-40"
          >
            <Sparkles className="h-3.5 w-3.5" />
            {aiExplain.isPending ? "EXPLAINING..." : "EXPLAIN INVESTIGATION"}
          </button>
        </div>

        <form
          onSubmit={async (e) => {
            e.preventDefault();
            if (!question.trim()) return;
            const res = await aiQuery.mutateAsync({
              investigation_id: inv.id,
              question: question.trim(),
              compare_investigation_id: compareId || undefined,
            });
            setAiResult(res);
          }}
          className="grid gap-2 md:grid-cols-12"
        >
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask a grounded question (e.g. Why is furnace evidence missing?)"
            className="rounded border border-[#303832] bg-[#101211] px-3 py-2 text-xs text-[#F0F2EC] placeholder:text-[#929B91]/60 md:col-span-6"
          />
          <select
            value={compareId}
            onChange={(e) => setCompareId(e.target.value)}
            className="rounded border border-[#303832] bg-[#101211] px-3 py-2 font-mono text-xs text-[#F0F2EC] md:col-span-4"
          >
            <option value="">Optional: compare with…</option>
            {(allInvestigations.data?.investigations || [])
              .filter((item) => item.id !== inv.id)
              .map((item) => (
                <option key={item.id} value={item.id}>
                  {item.id} · {item.batch_id}
                </option>
              ))}
          </select>
          <button
            type="submit"
            disabled={!question.trim() || aiQuery.isPending}
            className="rounded border border-[#303832] bg-[#202622] px-3 py-2 font-mono text-xs text-[#F0F2EC] hover:border-[#C7F36B] hover:text-[#C7F36B] disabled:opacity-40 md:col-span-2"
          >
            {aiQuery.isPending ? "ASKING..." : "ASK AI"}
          </button>
        </form>

        {(aiExplain.isError || aiQuery.isError) && (
          <ErrorBanner error={aiExplain.error || aiQuery.error} />
        )}

        {aiResult && (
          <div className="space-y-3 rounded border border-[#303832] bg-[#101211] p-4 text-xs">
            <p className="text-[#F0F2EC]">{aiResult.summary}</p>
            {aiResult.fallback_reason && (
              <p className="font-mono text-[10px] text-[#E8AD52]">{aiResult.fallback_reason}</p>
            )}
            {(aiResult.key_findings || []).length > 0 && (
              <ul className="space-y-1 text-[#929B91]">
                {(aiResult.key_findings || []).map((f, idx) => (
                  <li key={idx}>• {f}</li>
                ))}
              </ul>
            )}
            <div className="flex flex-wrap gap-1.5 pt-1">
              {(aiResult.cited_record_ids || []).map((cid) => (
                <span
                  key={cid}
                  className="rounded border border-[#303832] bg-[#181C19] px-1.5 py-0.5 font-mono text-[10px] text-[#C7F36B]"
                >
                  {cid}
                </span>
              ))}
            </div>
            <p className="border-t border-[#303832] pt-2 font-mono text-[10px] text-[#929B91]">
              {aiResult.engineering_disclaimer}
            </p>
          </div>
        )}
      </section>
    </div>
  );
}
