import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ChevronDown, ChevronUp, RefreshCw, SlidersHorizontal } from "lucide-react";
import { useCreateInvestigation, useRules, useUpdateRules } from "../../hooks/useTraceforge";
import { ErrorBanner } from "../../components/ui/StateViews";

const KEY_RULE_KEYS = [
  "weight_spec_breach",
  "weight_deviation",
  "weight_zscore",
  "weight_recurrence",
  "penalty_contradictory",
  "tier_high_min",
  "tier_moderate_min",
];

export function WhatIfScoringDrawer({ batchId }: { batchId: string }) {
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const rulesQuery = useRules();
  const updateRules = useUpdateRules();
  const createInv = useCreateInvestigation();
  const [draft, setDraft] = useState<Record<string, string>>({});

  useEffect(() => {
    if (rulesQuery.data) {
      const next: Record<string, string> = {};
      for (const r of rulesQuery.data.rules) {
        if (KEY_RULE_KEYS.includes(r.rule_key)) {
          next[r.rule_key] = String(r.value);
        }
      }
      setDraft(next);
    }
  }, [rulesQuery.data]);

  const editableRules = (rulesQuery.data?.rules || []).filter((r) =>
    KEY_RULE_KEYS.includes(r.rule_key)
  );
  const isBusy = updateRules.isPending || createInv.isPending;

  const handleApplyAndRerun = async (e: React.FormEvent) => {
    e.preventDefault();
    const updates = Object.entries(draft).map(([rule_key, raw]) => ({
      rule_key,
      value: Number(raw),
    }));
    try {
      await updateRules.mutateAsync(updates);
      const nextInv = await createInv.mutateAsync(batchId);
      navigate(`/investigations/${nextInv.id}`);
    } catch {
      // Rendered below via ErrorBanner
    }
  };

  return (
    <section className="rounded-lg border border-[#303832] bg-[#181C19]">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between gap-3 px-5 py-3 text-left hover:bg-[#202622]/50"
      >
        <div className="flex items-center gap-2">
          <SlidersHorizontal className="h-4 w-4 text-[#C7F36B]" />
          <span className="text-xs font-semibold tracking-wide text-[#F0F2EC]">
            Inline &ldquo;What-If&rdquo; Scoring Rules
          </span>
          <span className="hidden rounded border border-[#303832] bg-[#101211] px-2 py-0.5 font-mono text-[10px] text-[#929B91] sm:inline">
            LIVE RE-SCORE · {batchId}
          </span>
        </div>
        {open ? (
          <ChevronUp className="h-4 w-4 text-[#929B91]" />
        ) : (
          <ChevronDown className="h-4 w-4 text-[#929B91]" />
        )}
      </button>

      {open && (
        <form onSubmit={handleApplyAndRerun} className="space-y-4 border-t border-[#303832] p-5">
          {(updateRules.isError || createInv.isError) && (
            <ErrorBanner error={updateRules.error || createInv.error} />
          )}

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {editableRules.map((rule) => (
              <label
                key={rule.rule_key}
                className="block rounded border border-[#303832] bg-[#101211] p-2.5"
              >
                <span className="block truncate font-mono text-[10px] uppercase text-[#929B91]">
                  {rule.rule_key}
                </span>
                <input
                  type="number"
                  step="any"
                  value={draft[rule.rule_key] ?? String(rule.value)}
                  onChange={(e) =>
                    setDraft((prev) => ({ ...prev, [rule.rule_key]: e.target.value }))
                  }
                  className="mt-1.5 w-full rounded border border-[#303832] bg-[#181C19] px-2.5 py-1 font-mono text-xs text-[#C7F36B]"
                />
              </label>
            ))}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="font-mono text-[10px] text-[#929B91]">
              Updates <span className="text-[#F0F2EC]">PUT /api/v1/settings/rules</span> and immediately creates a re-scored investigation for {batchId}.
            </p>
            <button
              type="submit"
              disabled={isBusy || editableRules.length === 0}
              className="inline-flex items-center gap-1.5 rounded border border-[#C7F36B] bg-[#C7F36B]/10 px-4 py-1.5 font-mono text-xs text-[#C7F36B] hover:bg-[#C7F36B]/20 disabled:opacity-40"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${isBusy ? "animate-spin" : ""}`} />
              {isBusy ? "RE-SCORING..." : "SAVE & RE-RUN INVESTIGATION"}
            </button>
          </div>
        </form>
      )}
    </section>
  );
}
