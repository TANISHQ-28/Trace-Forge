import { useState } from "react";
import { Database, Download, RefreshCw, Trash2, UploadCloud } from "lucide-react";
import {
  useDatasets,
  useResetWorkspace,
  useSeedDemo,
  useUploadDataset,
} from "../../hooks/useTraceforge";
import { EmptyState, ErrorBanner, LoadingState, StatusBadge } from "../../components/ui/StateViews";

const SAMPLE_CSVS: Array<{
  filename: string;
  stage: string;
  label: string;
  tone: string;
  content: string;
}> = [
  {
    filename: "sample_raw_material.csv",
    stage: "raw_material",
    label: "raw_material.csv",
    tone: "text-[#F0F2EC] hover:border-[#C7F36B]",
    content: [
      "batch_id,supplier_id,lot_code,hardness_hrc,received_at",
      "BT-4001,SUP-01,LOT-4001-SUP01,60.1,2026-11-20T06:00:00Z",
      "BT-4002,SUP-05,LOT-4002-SUP05,64.8,2026-11-20T08:00:00Z",
    ].join("\n"),
  },
  {
    filename: "sample_furnace.csv",
    stage: "furnace",
    label: "furnace.csv",
    tone: "text-[#F0F2EC] hover:border-[#C7F36B]",
    content: [
      "batch_id,machine_id,peak_temp_c,target_temp_c,dwell_minutes,recorded_at",
      "BT-4001,FR-01,841.5,840.0,60,2026-11-20T09:00:00Z",
      "BT-4002,FR-02,879.0,840.0,62,2026-11-20T11:00:00Z",
    ].join("\n"),
  },
  {
    filename: "sample_assembly.csv",
    stage: "assembly",
    label: "assembly.csv",
    tone: "text-[#F0F2EC] hover:border-[#C7F36B]",
    content: [
      "batch_id,machine_id,peak_pressure_bar,target_pressure_bar,cycle_time_s,recorded_at",
      "BT-4001,MC-07,11.3,11.2,41.2,2026-11-20T12:00:00Z",
      "BT-4002,MC-08,14.2,11.2,43.8,2026-11-20T14:00:00Z",
    ].join("\n"),
  },
  {
    filename: "sample_quality_control.csv",
    stage: "quality_control",
    label: "quality_control.csv",
    tone: "text-[#F0F2EC] hover:border-[#C7F36B]",
    content: [
      "batch_id,passed,defect_code,measured_defect_rate_pct,notes,inspected_at",
      "BT-4001,true,,0.4,Within spec,2026-11-20T15:00:00Z",
      "BT-4002,false,THERMAL_OVERSHOOT,11.1,Brittle grain fracture,2026-11-20T16:00:00Z",
    ].join("\n"),
  },
  {
    filename: "sample_invalid_furnace.csv",
    stage: "furnace",
    label: "invalid_test.csv (errors)",
    tone: "border-dashed border-[#E8AD52]/60 text-[#E8AD52] hover:border-[#E8AD52]",
    content: [
      "batch_id,machine_id,peak_temp_c,recorded_at",
      "BT-4099,FR-01,842.0,2026-11-21T08:00:00Z",
      "BT-4100,FR-02,855.0,NOT-A-VALID-TIMESTAMP",
      "BT-4101,,not-a-number,2026-11-21T10:00:00Z",
    ].join("\n"),
  },
];

function downloadCsv(filename: string, content: string) {
  const blob = new Blob([content], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

export function DatasetsPage() {
  const datasets = useDatasets();
  const uploadMutation = useUploadDataset();
  const seedMutation = useSeedDemo();
  const resetMutation = useResetWorkspace();

  const [stage, setStage] = useState("furnace");
  const [name, setName] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setMessage(null);
    const fd = new FormData();
    fd.append("stage", stage);
    if (name.trim()) fd.append("name", name.trim());
    fd.append("file", file);
    try {
      const res = await uploadMutation.mutateAsync(fd);
      setMessage(
        `Uploaded ${res.filename} (${res.status}): ${res.valid_rows} valid, ${res.invalid_rows} invalid, ${res.duplicate_rows} duplicate.`
      );
      setFile(null);
      setName("");
    } catch {
      // Handled via uploadMutation.error banner
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-widest text-[#C7F36B]">
            Ingestion &amp; Provenance
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight">Datasets</h1>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={seedMutation.isPending}
            onClick={async () => {
              const res = await seedMutation.mutateAsync();
              setMessage(
                res.seeded
                  ? `Seeded ${res.batches} demo batches (seed=${res.seed}) and detected ${res.anomalies_detected} anomalies.`
                  : `Demo data already present (${res.batches} batches). Idempotent no-op.`
              );
            }}
            className="inline-flex items-center gap-1.5 rounded border border-[#C7F36B]/60 bg-[#C7F36B]/10 px-3 py-1.5 font-mono text-xs text-[#C7F36B] hover:bg-[#C7F36B]/20"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            {seedMutation.isPending ? "SEEDING..." : "SEED DEMO (SEED=42)"}
          </button>
          <button
            type="button"
            disabled={resetMutation.isPending}
            onClick={async () => {
              const res = await resetMutation.mutateAsync();
              setMessage(`Workspace reset completed (audit logged). Removed ${res.deleted_counts.batches ?? 0} batches.`);
            }}
            className="inline-flex items-center gap-1.5 rounded border border-[#E16D64]/60 bg-[#E16D64]/10 px-3 py-1.5 font-mono text-xs text-[#E16D64] hover:bg-[#E16D64]/20"
          >
            <Trash2 className="h-3.5 w-3.5" />
            RESET WORKSPACE
          </button>
        </div>
      </div>

      {message && (
        <div className="rounded border border-[#C7F36B]/40 bg-[#C7F36B]/10 px-4 py-2.5 font-mono text-xs text-[#C7F36B]">
          {message}
        </div>
      )}

      {uploadMutation.isError && <ErrorBanner error={uploadMutation.error} />}

      {/* 1-Click Sample CSV Downloads */}
      <div className="rounded-lg border border-[#303832] bg-[#181C19] p-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="mr-1 font-mono text-[10px] uppercase tracking-widest text-[#929B91]">
            Sample CSVs:
          </span>
          {SAMPLE_CSVS.map((sample) => (
            <button
              key={sample.filename}
              type="button"
              onClick={() => {
                downloadCsv(sample.filename, sample.content);
                setStage(sample.stage);
              }}
              className={`inline-flex items-center gap-1.5 rounded border border-[#303832] bg-[#101211] px-2.5 py-1 font-mono text-[11px] transition-colors ${sample.tone}`}
            >
              <Download className="h-3 w-3" />
              {sample.label}
            </button>
          ))}
        </div>
        <p className="mt-2 font-mono text-[10px] text-[#929B91]">
          Clicking a sample downloads the CSV and pre-selects its matching stage below. Use{" "}
          <span className="text-[#E8AD52]">invalid_test.csv</span> to test partial ingestion and row-level validation errors.
        </p>
      </div>

      {/* Upload Form */}
      <form
        onSubmit={handleUpload}
        className="rounded-lg border border-[#303832] bg-[#181C19] p-5 space-y-4"
      >
        <div className="flex items-center gap-2">
          <UploadCloud className="h-4 w-4 text-[#C7F36B]" />
          <h2 className="text-sm font-semibold">Upload CSV / JSON Stage File</h2>
        </div>
        <div className="grid gap-3 sm:grid-cols-3">
          <div>
            <label className="mb-1 block font-mono text-[10px] uppercase text-[#929B91]">Stage</label>
            <select
              value={stage}
              onChange={(e) => setStage(e.target.value)}
              className="w-full rounded border border-[#303832] bg-[#101211] px-3 py-2 font-mono text-xs text-[#F0F2EC]"
            >
              <option value="raw_material">raw_material</option>
              <option value="furnace">furnace</option>
              <option value="assembly">assembly</option>
              <option value="quality_control">quality_control</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block font-mono text-[10px] uppercase text-[#929B91]">
              Dataset Label (optional)
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Nov Furnace Run"
              className="w-full rounded border border-[#303832] bg-[#101211] px-3 py-2 text-xs text-[#F0F2EC] placeholder:text-[#929B91]/60"
            />
          </div>
          <div>
            <label className="mb-1 block font-mono text-[10px] uppercase text-[#929B91]">
              File (.csv or .json)
            </label>
            <input
              type="file"
              accept=".csv,.json"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="w-full rounded border border-[#303832] bg-[#101211] px-2 py-1.5 font-mono text-xs text-[#929B91]"
            />
          </div>
        </div>
        <button
          type="submit"
          disabled={!file || uploadMutation.isPending}
          className="inline-flex items-center gap-2 rounded border border-[#C7F36B] bg-[#C7F36B]/10 px-4 py-2 font-mono text-xs text-[#C7F36B] hover:bg-[#C7F36B]/20 disabled:opacity-40"
        >
          <UploadCloud className="h-3.5 w-3.5" />
          {uploadMutation.isPending ? "INGESTING..." : "UPLOAD & VALIDATE"}
        </button>
      </form>

      {/* Dataset History */}
      {datasets.isLoading ? (
        <LoadingState label="Loading datasets..." />
      ) : datasets.isError ? (
        <ErrorBanner error={datasets.error} onRetry={() => datasets.refetch()} />
      ) : (datasets.data?.datasets.length || 0) === 0 ? (
        <EmptyState
          title="No Uploaded Datasets Yet"
          description="Uploaded CSV and JSON stage files appear here with SHA-256 hashes and row-level validation metrics."
        />
      ) : (
        <div className="overflow-x-auto rounded-lg border border-[#303832] bg-[#181C19]">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#303832] bg-[#202622] font-mono text-[10px] uppercase tracking-wider text-[#929B91]">
              <tr>
                <th className="px-4 py-3">Dataset</th>
                <th className="px-4 py-3">Stage</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Rows (V/I/D)</th>
                <th className="px-4 py-3">SHA-256</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#303832]">
              {datasets.data?.datasets.map((ds) => (
                <tr key={ds.id} className="hover:bg-[#202622]/40">
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      <Database className="h-3.5 w-3.5 text-[#929B91]" />
                      <div>
                        <p className="font-medium text-[#F0F2EC]">{ds.name}</p>
                        <p className="font-mono text-[10px] text-[#929B91]">{ds.id} · {ds.filename}</p>
                      </div>
                    </div>
                  </td>
                  <td className="px-4 py-3 font-mono">{ds.stage}</td>
                  <td className="px-4 py-3"><StatusBadge status={ds.status} /></td>
                  <td className="px-4 py-3 font-mono">
                    <span className="text-[#C7F36B]">{ds.valid_rows}</span> /{" "}
                    <span className="text-[#E16D64]">{ds.invalid_rows}</span> /{" "}
                    <span className="text-[#E8AD52]">{ds.duplicate_rows}</span>
                  </td>
                  <td className="px-4 py-3 font-mono text-[10px] text-[#929B91]">
                    {ds.sha256_hash.slice(0, 14)}…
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
