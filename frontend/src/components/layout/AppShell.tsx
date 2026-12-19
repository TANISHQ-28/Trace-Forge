import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Database,
  FileText,
  GitBranch,
  HelpCircle,
  Layers,
  LayoutDashboard,
  Menu,
  Package,
  SearchCheck,
  Settings,
  X,
} from "lucide-react";
import { useHealth } from "../../hooks/useTraceforge";
import { MethodologyModal } from "../ui/MethodologyModal";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/datasets", label: "Datasets", icon: Database },
  { to: "/batches", label: "Batches", icon: Package },
  { to: "/investigations", label: "Investigations", icon: GitBranch },
  { to: "/evidence", label: "Evidence", icon: SearchCheck },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/reports", label: "Reports", icon: FileText },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function AppShell() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [methodologyOpen, setMethodologyOpen] = useState(false);
  const healthQuery = useHealth();

  const isHealthy = healthQuery.data?.status === "ok";
  const isChecking = healthQuery.isLoading;

  const renderNav = (onNavigate?: () => void) => (
    <nav className="flex-1 space-y-1 px-3 py-4">
      {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          onClick={onNavigate}
          className={({ isActive }) =>
            `flex items-center gap-2.5 rounded-md border px-3 py-2 text-xs font-medium transition-colors ${
              isActive
                ? "border-[#C7F36B]/50 bg-[#202622] text-[#C7F36B]"
                : "border-transparent text-[#929B91] hover:bg-[#202622]/60 hover:text-[#F0F2EC]"
            }`
          }
        >
          <Icon className="h-4 w-4 shrink-0" />
          <span>{label}</span>
        </NavLink>
      ))}
    </nav>
  );

  return (
    <div className="flex min-h-screen bg-[#101211] text-[#F0F2EC]">
      {/* Desktop Left Rail */}
      <aside className="hidden w-56 shrink-0 flex-col border-r border-[#303832] bg-[#181C19] lg:flex">
        <div className="flex items-center gap-2.5 border-b border-[#303832] px-4 py-4">
          <div className="flex h-8 w-8 items-center justify-center rounded border border-[#C7F36B]/40 bg-[#C7F36B]/10 text-[#C7F36B]">
            <Layers className="h-4 w-4" />
          </div>
          <div className="min-w-0">
            <p className="truncate text-xs font-semibold tracking-widest text-[#F0F2EC]">TRACEFORGE</p>
            <p className="font-mono text-[10px] text-[#929B91]">IND06 · P0</p>
          </div>
        </div>
        {renderNav()}
        <div className="border-t border-[#303832] px-4 py-3">
          <p className="font-mono text-[10px] uppercase tracking-wider text-[#929B91]">
            Synthetic / Demo Mode
          </p>
          <p className="mt-0.5 font-mono text-[10px] text-[#929B91]">seed=42 · Single-Plant</p>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/70"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-10 flex w-64 flex-col border-r border-[#303832] bg-[#181C19]">
            <div className="flex items-center justify-between border-b border-[#303832] px-4 py-4">
              <span className="text-xs font-semibold tracking-widest text-[#F0F2EC]">TRACEFORGE</span>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                className="rounded p-1 text-[#929B91] hover:bg-[#202622] hover:text-[#F0F2EC]"
                aria-label="Close navigation menu"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            {renderNav(() => setMobileOpen(false))}
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between gap-4 border-b border-[#303832] bg-[#181C19]/95 px-4 py-3 backdrop-blur sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded border border-[#303832] bg-[#202622] p-1.5 text-[#F0F2EC] lg:hidden"
              aria-label="Open navigation menu"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div>
              <p className="font-mono text-[11px] uppercase tracking-widest text-[#929B91]">
                Root-Cause Intelligence Workbench
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setMethodologyOpen(true)}
              className="inline-flex items-center gap-1.5 rounded border border-[#303832] bg-[#101211] px-2.5 py-1 font-mono text-[10px] text-[#929B91] hover:border-[#C7F36B] hover:text-[#C7F36B]"
            >
              <HelpCircle className="h-3 w-3" />
              <span className="hidden sm:inline">? Methodology</span>
              <span className="sm:hidden">?</span>
            </button>
            <span className="hidden rounded border border-[#303832] bg-[#101211] px-2.5 py-1 font-mono text-[10px] text-[#929B91] sm:inline-flex">
              DEMO SEED · 42
            </span>
            <span
              className={`inline-flex items-center gap-1.5 rounded border px-2.5 py-1 font-mono text-[10px] uppercase tracking-wider ${
                isChecking
                  ? "border-[#303832] bg-[#202622] text-[#929B91]"
                  : isHealthy
                  ? "border-[#C7F36B]/40 bg-[#C7F36B]/10 text-[#C7F36B]"
                  : "border-[#E16D64]/50 bg-[#E16D64]/10 text-[#E16D64]"
              }`}
            >
              <Activity className="h-3 w-3" />
              {isChecking
                ? "Checking API"
                : isHealthy
                ? `API Online (${healthQuery.data?.database_backend})`
                : "API Unreachable"}
            </span>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6">
          <Outlet />
        </main>
      </div>
      <MethodologyModal open={methodologyOpen} onClose={() => setMethodologyOpen(false)} />
    </div>
  );
}
