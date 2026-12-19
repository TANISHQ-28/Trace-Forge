import { Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/layout/AppShell";
import { DashboardPage } from "./features/dashboard/DashboardPage";
import { DatasetsPage } from "./features/datasets/DatasetsPage";
import { BatchesPage } from "./features/batches/BatchesPage";
import { BatchDetailPage } from "./features/batches/BatchDetailPage";
import { InvestigationsPage } from "./features/investigations/InvestigationsPage";
import { InvestigationDetailPage } from "./features/investigations/InvestigationDetailPage";
import { EvidencePage } from "./features/evidence/EvidencePage";
import { AnalyticsPage } from "./features/analytics/AnalyticsPage";
import { ReportsPage } from "./features/reports/ReportsPage";
import { SettingsPage } from "./features/settings/SettingsPage";
import { EmptyState } from "./components/ui/StateViews";

export default function App() {
  return (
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
  );
}
