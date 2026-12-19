import { useEffect, useState } from "react";
import { Save } from "lucide-react";
import { useRules, useUpdateRules } from "../../hooks/useTraceforge";
import { ErrorBanner, LoadingState } from "../../components/ui/StateViews";

export function SettingsPage() {
  const rulesQuery = useRules();
  const updateMutation = useUpdateRules();
  const [draft, setDraft] = useState<Record<string, string>>({});
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    if (rulesQuery.data) {
      const next: Record<string, string> = {};
      for (const r of rulesQuery.data.rules) {
        next[r.rule_key] = String(r.value);
      }
      setDraft(next);
    }
  }, [rulesQuery.data]);

  if (rulesQuery.isLoading) return <LoadingState label="Loading process rules..." />;
  if (rulesQuery.isError) return <ErrorBanner error={rulesQuery.error} onRetry={() => rulesQuery.refetch()} />;

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavedMsg(null);
    const updates = Object.entries(draft).map(([rule_key, raw]) => ({
      rule_key,
      value: Number(raw),
    }));
    try {
      await updateMutation.mutateAsync(updates);
      setSavedMsg("Rules updated and audit-logged. New investigations will use these weights and limits.");
    } catch {
      // Displayed via updateMutation.error
    }
  };

  return (
    <form onSubmit={handleSave} className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-widest text-[#C7F36B]">
            Live Root-Cause Configuration
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight">Settings &amp; Process Rules</h1>
        </div>
        <button
          type="submit"
          disabled={updateMutation.isPending}
          className="inline-flex items-center gap-2 rounded border border-[#C7F36B] bg-[#C7F36B]/10 px-4 py-2 font-mono text-xs text-[#C7F36B] hover:bg-[#C7F36B]/20 disabled:opacity-40"
        >
          <Save className="h-3.5 w-3.5" />
          {updateMutation.isPending ? "SAVING..." : "SAVE RULES"}
        </button>
      </div>

      {savedMsg && (
        <div className="rounded border border-[#C7F36B]/40 bg-[#C7F36B]/10 px-4 py-2.5 font-mono text-xs text-[#C7F36B]">
          {savedMsg}
        </div>
      )}
      {updateMutation.isError && <ErrorBanner error={updateMutation.error} />}

      <div className="divide-y divide-[#303832] rounded-lg border border-[#303832] bg-[#181C19]">
        {(rulesQuery.data?.rules || []).map((rule) => (
          <div
            key={rule.rule_key}
            className="flex flex-wrap items-center justify-between gap-4 px-5 py-3.5"
          >
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2">
                <span className="font-mono text-xs font-semibold text-[#F0F2EC]">{rule.rule_key}</span>
                <span className="rounded border border-[#303832] bg-[#202622] px-1.5 py-0.5 font-mono text-[9px] uppercase text-[#929B91]">
                  {rule.category}
                </span>
              </div>
              <p className="mt-0.5 text-xs text-[#929B91]">{rule.description}</p>
            </div>
            <input
              type="number"
              step="any"
              value={draft[rule.rule_key] ?? String(rule.value)}
              onChange={(e) => setDraft((prev) => ({ ...prev, [rule.rule_key]: e.target.value }))}
              className="w-28 rounded border border-[#303832] bg-[#101211] px-3 py-1.5 text-right font-mono text-xs text-[#C7F36B]"
            />
          </div>
        ))}
      </div>
    </form>
  );
}
