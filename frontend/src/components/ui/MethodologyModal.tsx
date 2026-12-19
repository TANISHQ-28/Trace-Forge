import { AlertTriangle, CheckCircle2, Layers, Scale, X } from "lucide-react";

export function MethodologyModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-lg border border-[#303832] bg-[#181C19] text-[#F0F2EC] shadow-2xl">
        <div className="flex items-center justify-between border-b border-[#303832] px-5 py-4">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-widest text-[#C7F36B]">
              Plain-English Guide
            </p>
            <h2 className="mt-0.5 text-base font-semibold">TRACEFORGE Investigation Methodology</h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded p-1 text-[#929B91] hover:bg-[#202622] hover:text-[#F0F2EC]"
            aria-label="Close methodology modal"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="space-y-5 p-5 text-xs leading-relaxed text-[#929B91]">
          <section>
            <div className="mb-2 flex items-center gap-2 text-[#F0F2EC]">
              <Layers className="h-4 w-4 text-[#C7F36B]" />
              <h3 className="text-sm font-semibold">1. Four Connected Manufacturing Stages</h3>
            </div>
            <p>
              Every batch is correlated deterministically across four stages using{" "}
              <span className="font-mono text-[#F0F2EC]">batch_id</span>:
            </p>
            <div className="mt-2.5 flex flex-wrap items-center gap-2 font-mono text-[11px]">
              <span className="rounded border border-[#303832] bg-[#101211] px-2.5 py-1 text-[#F0F2EC]">
                RM · Raw Material
              </span>
              <span className="text-[#C7F36B]">→</span>
              <span className="rounded border border-[#303832] bg-[#101211] px-2.5 py-1 text-[#F0F2EC]">
                FN · Furnace
              </span>
              <span className="text-[#C7F36B]">→</span>
              <span className="rounded border border-[#303832] bg-[#101211] px-2.5 py-1 text-[#F0F2EC]">
                AS · Assembly
              </span>
              <span className="text-[#C7F36B]">→</span>
              <span className="rounded border border-[#303832] bg-[#101211] px-2.5 py-1 text-[#F0F2EC]">
                QC · Inspection
              </span>
            </div>
          </section>

          <section>
            <div className="mb-2 flex items-center gap-2 text-[#F0F2EC]">
              <Scale className="h-4 w-4 text-[#C7F36B]" />
              <h3 className="text-sm font-semibold">2. Deterministic 0–100 Root-Cause Scoring</h3>
            </div>
            <p>
              Upstream anomalies are ranked transparently using editable rules (live-tunable in{" "}
              <span className="font-mono text-[#F0F2EC]">/settings</span> or the inline What-If drawer):
            </p>
            <ul className="mt-2 space-y-1.5 pl-4">
              <li>
                <span className="font-mono text-[#F0F2EC]">Spec Breach:</span> Flags readings outside
                engineering limits (e.g., 58–62 HRC, 810–850°C, 9.5–12.0 bar).
              </li>
              <li>
                <span className="font-mono text-[#F0F2EC]">Target % Deviation:</span> Scales by distance
                from the nominal process setpoint.
              </li>
              <li>
                <span className="font-mono text-[#F0F2EC]">Peer Z-Score (n ≥ 5):</span> Measures how
                extreme the batch is relative to peer runs.
              </li>
              <li>
                <span className="font-mono text-[#F0F2EC]">48h Recurrence:</span> Boosts assets or
                suppliers repeatedly implicated inside 48 hours.
              </li>
              <li>
                <span className="font-mono text-[#E8AD52]">Contradiction Penalty:</span> Deducts points
                if passing batches saw comparable or worse readings on the same asset/supplier.
              </li>
            </ul>
          </section>

          <section className="rounded border border-dashed border-[#E8AD52]/70 bg-[#E8AD52]/10 p-4">
            <div className="mb-1.5 flex items-center gap-2 text-[#E8AD52]">
              <AlertTriangle className="h-4 w-4" />
              <h3 className="font-mono text-xs font-semibold uppercase tracking-wider">
                3. Why We Flag Insufficient Evidence (e.g. BT-2061)
              </h3>
            </div>
            <p className="text-[#F0F2EC]">
              When an upstream stage log is absent (like <span className="font-mono">BT-2061</span> missing
              its furnace record), TRACEFORGE renders a dashed missing-stage node, caps the priority tier to{" "}
              <span className="font-mono text-[#E8AD52]">insufficient_evidence</span>, and refuses to
              fabricate sensor readings or mark any hypothesis as &ldquo;confirmed&rdquo;.
            </p>
          </section>

          <section className="flex items-start gap-2 rounded border border-[#303832] bg-[#101211] p-3">
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#C7F36B]" />
            <p className="text-[11px] text-[#929B91]">
              AI explanations run in <span className="font-mono text-[#C7F36B]">GEMINI LIVE</span> mode
              when configured or fall back to the{" "}
              <span className="font-mono text-[#E8AD52]">DETERMINISTIC ENGINE</span>. Every cited ID is
              post-validated against actual database records before display.
            </p>
          </section>
        </div>

        <div className="flex justify-end border-t border-[#303832] px-5 py-3">
          <button
            type="button"
            onClick={onClose}
            className="rounded border border-[#C7F36B] bg-[#C7F36B]/10 px-4 py-1.5 font-mono text-xs text-[#C7F36B] hover:bg-[#C7F36B]/20"
          >
            CLOSE
          </button>
        </div>
      </div>
    </div>
  );
}
