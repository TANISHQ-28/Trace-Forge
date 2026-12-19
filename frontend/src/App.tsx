import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/layout/AppShell";
import { ErrorBoundary } from "./components/ui/ErrorBoundary";
import { EmptyState, LoadingState } from "./components/ui/StateViews";
import { DashboardPage } from "./features/dashboard/DashboardPage";
import { DatasetsPage } from "./features/datasets/DatasetsPage";
import { BatchesPage } from "./features/batches/BatchesPage";
import { BatchDetailPage } from "./features/batches/BatchDetailPage";
import { InvestigationsPage } from "./features/investigations/InvestigationsPage";
import { EvidencePage } from "./features/evidence/EvidencePage";
import { ReportsPage } from "./features/reports/ReportsPage";
import { SettingsPage } from "./features/settings/SettingsPage";

// Lazy-load heavy visualization workspaces (@xyflow/react and recharts)
const InvestigationDetailPage = lazy(() =>
  import("./features/investigations/InvestigationDetailPage").then((m) => ({
    default: m.InvestigationDetailPage,
  }))
);
const AnalyticsPage = lazy(() =>
  import("./features/analytics/AnalyticsPage").then((m) => ({
    default: m.AnalyticsPage,
  }))
);

export default function App() {
  return (
    <ErrorBoundary>
      <Suspense fallback={<LoadingState label="Loading workspace module..." />}>
        <Routes>
          <Route element={<AppShell />}>
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/datasets" element={<DatasetsPage />} />
            <Route path="/batches" element={<BatchesPage />} />
            <Route path="/batches/:batchId" element={<BatchDetailPage />} />
            <Route path="/investigations" element={<InvestigationsPage />} />
            <Route path="/investigations/:investigationId" element={<InvestigationDetailPage />} />
            <Route path="/evidence" element={<EvidencePage />} />
            <Route path="/analytics" element={<AnalyticsPage />} />
            <Route path="/reports" element={<ReportsPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route
              path="*"
              element={
                <EmptyState
                  title="Page Not Found"
                  description="The requested route does not exist in TRACEFORGE."
                />
              }
            />
          </Route>
        </Routes>
      </Suspense>
    </ErrorBoundary>
  );
}
