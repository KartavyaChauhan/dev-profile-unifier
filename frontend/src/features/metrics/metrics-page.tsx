import { useQuery } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { listAdminErrors, listLlmSummaries } from "../../api/admin-api";
import { listPipelineRuns } from "../../api/admin-api";
import { getMetrics } from "../../api/system-api";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../../components/ui/card";
import type { PipelineRun } from "../../types/api";

export function MetricsPage() {
  const metricsQuery = useQuery({ queryKey: ["metrics", "charts"], queryFn: getMetrics });
  const pipelineQuery = useQuery({
    queryKey: ["pipeline-runs", "metrics"],
    queryFn: () => listPipelineRuns({ page: 1, size: 50 }),
  });
  const errorsQuery = useQuery({
    queryKey: ["admin-errors", "metrics"],
    queryFn: () => listAdminErrors({ page: 1, size: 100 }),
  });
  const llmQuery = useQuery({
    queryKey: ["llm-summaries", "metrics"],
    queryFn: () => listLlmSummaries({ page: 1, size: 100 }),
  });

  const routes = metricsQuery.data?.metrics.routes ?? {};
  const routeData = Object.entries(routes).map(([route, stats]) => ({
    route,
    avgLatency: stats.avg_duration_ms,
    count: stats.count,
    errors: stats.error_count,
  }));

  const total = metricsQuery.data?.metrics.requests_total ?? 0;
  const failed = metricsQuery.data?.metrics.requests_error_total ?? 0;
  const successRate = total ? ((total - failed) / total) * 100 : 0;

  const providerFailures = errorsQuery.data?.items.reduce<Record<string, number>>((acc, item) => {
    acc[item.source] = (acc[item.source] ?? 0) + 1;
    return acc;
  }, {}) ?? {};

  const providerFailureData = Object.entries(providerFailures).map(([source, count]) => ({
    source,
    count,
  }));

  const confidenceBuckets = [
    {
      label: "high",
      value:
        pipelineQuery.data?.items.filter(
          (item: PipelineRun) => item.latest_status === "succeeded",
        ).length ?? 0,
    },
    {
      label: "mid",
      value:
        pipelineQuery.data?.items.filter(
          (item: PipelineRun) => item.latest_status !== "succeeded",
        ).length ?? 0,
    },
  ];

  return (
    <div className="space-y-6">
      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <Card>
          <CardHeader>
            <CardDescription>Success Rate</CardDescription>
            <CardTitle>{successRate.toFixed(2)}%</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader>
            <CardDescription>Provider Failures</CardDescription>
            <CardTitle>{providerFailureData.reduce((acc, item) => acc + item.count, 0)}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader>
            <CardDescription>LLM Usage</CardDescription>
            <CardTitle>{llmQuery.data?.items.length ?? 0}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader>
            <CardDescription>Avg Latency</CardDescription>
            <CardTitle>{metricsQuery.data?.metrics.requests_avg_duration_ms ?? 0} ms</CardTitle>
          </CardHeader>
        </Card>
      </section>

      <section className="grid gap-6 xl:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Endpoint Latency</CardTitle>
          </CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={routeData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="route" tick={{ fontSize: 12 }} />
                <YAxis />
                <Tooltip />
                <Bar dataKey="avgLatency" fill="#36b4a6" />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Provider Failures</CardTitle>
          </CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={providerFailureData} dataKey="count" nameKey="source" outerRadius={100} fill="#2c7a7b" />
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </section>

      <Card>
        <CardHeader>
          <CardTitle>Confidence Distribution</CardTitle>
          <CardDescription>Based on recent pipeline status buckets</CardDescription>
        </CardHeader>
        <CardContent className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={confidenceBuckets}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="label" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="value" fill="#60a5fa" />
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>
    </div>
  );
}
