import { createBrowserRouter } from "react-router-dom";

import { DashboardPage } from "../features/dashboard/dashboard-page";
import { ResolvePage } from "../features/resolve/resolve-page";
import { CanonicalDetailPage } from "../features/canonical/canonical-detail-page";
import { CanonicalListPage } from "../features/canonical/canonical-list-page";
import { PipelineRunsPage } from "../features/pipeline/pipeline-runs-page";
import { HealthPage } from "../features/health/health-page";
import { MetricsPage } from "../features/metrics/metrics-page";
import { AdminPage } from "../features/admin/admin-page";
import { DashboardLayout } from "../layouts/dashboard-layout";

export const appRouter = createBrowserRouter([
  {
    path: "/",
    element: <DashboardLayout />,
    children: [
      { index: true, element: <DashboardPage /> },
      { path: "resolve", element: <ResolvePage /> },
      { path: "canonical", element: <CanonicalListPage /> },
      { path: "canonical/:id", element: <CanonicalDetailPage /> },
      { path: "pipeline-runs", element: <PipelineRunsPage /> },
      { path: "health", element: <HealthPage /> },
      { path: "metrics", element: <MetricsPage /> },
      { path: "admin", element: <AdminPage /> },
    ],
  },
]);
