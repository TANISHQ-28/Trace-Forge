import { AlertCircle, CheckCircle2, HelpCircle, Loader2, ServerOff } from "lucide-react";

export function LoadingState({ label = "Loading workspace data..." }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-3 rounded-lg border border-[#303832] bg-[#181C19] px-6 py-12 text-sm text-[#929B91]">
      <Loader2 className="h-4 w-4 animate-spin text-[#C7F36B]" />
      <span className="font-mono text-xs">{label}</span>
    </div>
  );
}

export function ErrorBanner({
  error,
  onRetry,
}: {
  error: unknown;
  onRetry?: () => void;
}) {
  const errObj = error as { status_code?: number; detail?: string; error?: string; message?: string } | null;
  const statusCode = errObj?.status_code;
  const isUnreachable = statusCode === 0 || errObj?.error === "network_error";
  const detail = errObj?.detail || errObj?.message || "Unexpected error loading data from API.";

  return (
    <div className="rounded-lg border border-[#E16D64]/50 bg-[#181C19] p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          {isUnreachable ? (
            <ServerOff className="mt-0.5 h-5 w-5 shrink-0 text-[#E8AD52]" />
          ) : (
            <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-[#E16D64]" />
          )}
          <div>
            <p className="font-mono text-xs uppercase tracking-wider text-[#E16D64]">
              {isUnreachable
                ? "BACKEND UNREACHABLE"
                : statusCode
                ? `HTTP ${statusCode} · ${errObj?.error || "API_ERROR"}`
                : "ERROR"}
            </p>
            <p className="mt-1 text-sm text-[#F0F2EC]">{detail}</p>
            {isUnreachable && (
              <p className="mt-1 font-mono text-xs text-[#929B91]">
                Verify FastAPI is running and VITE_API_BASE_URL is reachable.
              </p>
            )}
          </div>
        </div>
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="rounded border border-[#303832] bg-[#202622] px-3 py-1.5 font-mono text-xs text-[#F0F2EC] hover:border-[#C7F36B] hover:text-[#C7F36B]"
          >
            RETRY
          </button>
        )}
      </div>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="rounded-lg border border-dashed border-[#303832] bg-[#181C19] px-6 py-10 text-center">
      <HelpCircle className="mx-auto h-6 w-6 text-[#929B91]" />
      <h3 className="mt-3 text-sm font-semibold text-[#F0F2EC]">{title}</h3>
      <p className="mx-auto mt-1 max-w-md text-xs text-[#929B91]">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function PriorityBadge({ tier }: { tier: string }) {
  const styles: Record<string, string> = {
    high: "border-[#E16D64]/60 bg-[#E16D64]/10 text-[#E16D64]",
    critical: "border-[#E16D64]/60 bg-[#E16D64]/10 text-[#E16D64]",
    moderate: "border-[#E8AD52]/60 bg-[#E8AD52]/10 text-[#E8AD52]",
    medium: "border-[#E8AD52]/60 bg-[#E8AD52]/10 text-[#E8AD52]",
    low: "border-[#C7F36B]/50 bg-[#C7F36B]/10 text-[#C7F36B]",
    insufficient_evidence: "border-dashed border-[#E8AD52] bg-[#E8AD52]/10 text-[#E8AD52]",
  };
  return (
    <span
      className={`inline-flex items-center rounded border px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider ${
        styles[tier] || "border-[#303832] bg-[#202622] text-[#929B91]"
      }`}
    >
      {tier.replace(/_/g, " ")}
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const isPass = status === "pass" || status === "completed" || status === "recorded" || status === "complete";
  const isWarn = status === "partial" || status === "missing" || status === "insufficient_evidence" || status === "unknown";
  return (
    <span
      className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider ${
        isPass
          ? "border-[#C7F36B]/40 bg-[#C7F36B]/10 text-[#C7F36B]"
          : isWarn
          ? "border-dashed border-[#E8AD52]/70 bg-[#E8AD52]/10 text-[#E8AD52]"
          : "border-[#E16D64]/60 bg-[#E16D64]/10 text-[#E16D64]"
      }`}
    >
      {isPass && <CheckCircle2 className="h-3 w-3" />}
      {status.replace(/_/g, " ")}
    </span>
  );
}

export function StageChip({ stage, missing = false }: { stage: string; missing?: boolean }) {
  const labels: Record<string, string> = {
    raw_material: "RM",
    furnace: "FN",
    assembly: "AS",
    quality_control: "QC",
  };
  return (
    <span
      title={stage}
      className={`inline-flex items-center rounded border px-1.5 py-0.5 font-mono text-[10px] ${
        missing
          ? "border-dashed border-[#E8AD52] bg-[#E8AD52]/10 text-[#E8AD52]"
          : "border-[#303832] bg-[#202622] text-[#F0F2EC]"
      }`}
    >
      {labels[stage] || stage.toUpperCase()}
    </span>
  );
}
