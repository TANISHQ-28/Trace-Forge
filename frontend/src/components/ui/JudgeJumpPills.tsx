import { useNavigate } from "react-router-dom";
import { AlertTriangle, Layers, Zap } from "lucide-react";
import { useCreateInvestigation } from "../../hooks/useTraceforge";

const JUDGE_CASES = [
  {
    batchId: "BT-2048",
    label: "BT-2048 · Furnace Overshoot",
    sub: "FR-02 · 882°C vs 850°C",
    tone: "hover:border-[#E16D64] hover:text-[#E16D64]",
    icon: Zap,
  },
  {
    batchId: "BT-2058",
    label: "BT-2058 · Multi-Factor",
    sub: "SUP-05 + FR-02 + MC-08",
    tone: "hover:border-[#C7F36B] hover:text-[#C7F36B]",
    icon: Layers,
  },
  {
    batchId: "BT-2061",
    label: "BT-2061 · Missing Furnace",
    sub: "Insufficient Evidence Guardrail",
    tone: "border-dashed hover:border-[#E8AD52] hover:text-[#E8AD52]",
    icon: AlertTriangle,
  },
];

export function JudgeJumpPills() {
  const navigate = useNavigate();
  const createInv = useCreateInvestigation();

  return (
    <div className="rounded-lg border border-[#303832] bg-[#181C19] px-4 py-3">
      <div className="flex flex-wrap items-center gap-2">
        <span className="mr-1 font-mono text-[10px] uppercase tracking-widest text-[#929B91]">
          Judge Jump:
        </span>
        {JUDGE_CASES.map(({ batchId, label, sub, tone, icon: Icon }) => (
          <button
            key={batchId}
            type="button"
            disabled={createInv.isPending}
            onClick={async () => {
              const inv = await createInv.mutateAsync(batchId);
              navigate(`/investigations/${inv.id}`);
            }}
            title={sub}
            className={`inline-flex items-center gap-1.5 rounded border border-[#303832] bg-[#101211] px-2.5 py-1.5 font-mono text-[11px] text-[#F0F2EC] transition-colors disabled:opacity-50 ${tone}`}
          >
            <Icon className="h-3.5 w-3.5 shrink-0" />
            <span>{label}</span>
          </button>
        ))}
        {createInv.isPending && (
          <span className="font-mono text-[10px] text-[#C7F36B]">Launching investigation…</span>
        )}
      </div>
    </div>
  );
}
