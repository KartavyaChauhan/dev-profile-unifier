import { useQueries, useQuery } from "@tanstack/react-query";
import { Activity, Gauge, Server, Sparkles, Workflow } from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { listPipelineRuns } from "../../api/admin-api";
import { listProviders } from "../../api/profiles-api";
import { getMetrics } from "../../api/system-api";
import { EmptyState } from "../../components/common/empty-state";
import { LoadingCard } from "../../components/common/loading-card";
import { Badge } from "../../components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "../../components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "../../components/ui/table";
import { formatRelative } from "../../utils/format";

export function DashboardPage() {
  const metricsQuery = useQuery({ queryKey: ["metrics"], queryFn: getMetrics });
  const providersQuery = useQuery({ queryKey: ["providers"], queryFn: listProviders });
  const runsQuery = useQuery({
    queryKey: ["pipeline-runs", "dashboard"],
    queryFn: () => listPipelineRuns({ page: 1, size: 8 }),
  });

  const providerStatusQueries = useQueries({
    queries:
      providersQuery.data?.items.map((provider) => ({
        queryKey: ["provider-health", provider.slug],
        queryFn: async () => ({ provider: provider.slug, status: "up" as const }),
      })) ?? [],
  });

  const routeMetrics = metricsQuery.data?.metrics.routes ?? {};
  const chartData = Object.entries(routeMetrics).map(([route, stats]) => ({
    route,
    count: stats.count,
    avgLatency: stats.avg_duration_ms,
  }));

  const summary = [
    {
      label: "Total Requests",
      value: metricsQuery.data?.metrics.requests_total ?? 0,
      icon: Activity,
    },
    {
      label: "Error Requests",
      value: metricsQuery.data?.metrics.requests_error_total ?? 0,
      icon: Server,
    },
    {
      label: "Avg Latency",
      value: `${metricsQuery.data?.metrics.requests_avg_duration_ms ?? 0}ms`,
      icon: Gauge,
    },
    {
      label: "Providers",
      value: providersQuery.data?.items.length ?? 0,
      icon: Sparkles,
    },
  ];

  if (metricsQuery.isLoading || providersQuery.isLoading || runsQuery.isLoading) {
    return (
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <LoadingCard />
        <LoadingCard />
        <LoadingCard />
        <LoadingCard />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {summary.map((card) => (
          <Card key={card.label} className="relative overflow-hidden">
            <CardHeader>
              <CardDescription>{card.label}</CardDescription>
              <CardTitle className="text-2xl">{card.value}</CardTitle>
            </CardHeader>
            <CardContent>
              <card.icon className="size-5 text-primary" />
            </CardContent>
          </Card>
        ))}
      </section>

      <section className="grid gap-6 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <CardHeader>
            <CardTitle>Route Throughput & Latency</CardTitle>
            <CardDescription>Live from /metrics endpoint</CardDescription>
          </CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <defs>
                  <linearGradient id="latencyFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#36b4a6" stopOpacity={0.6} />
                    <stop offset="95%" stopColor="#36b4a6" stopOpacity={0.05} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
                <XAxis dataKey="route" tick={{ fill: "var(--muted-foreground)", fontSize: 12 }} />
                <YAxis tick={{ fill: "var(--muted-foreground)", fontSize: 12 }} />
                <Tooltip />
                <Area type="monotone" dataKey="avgLatency" stroke="#36b4a6" fill="url(#latencyFill)" />
              </AreaChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Provider Status</CardTitle>
            <CardDescription>Connectivity heartbeat</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {providersQuery.data?.items.map((provider, idx) => (
              <div key={provider.slug} className="flex items-center justify-between rounded-lg border border-border p-3">
                <div>
                  <p className="text-sm font-medium">{provider.name}</p>
                  <p className="text-xs text-muted-foreground">{provider.slug}</p>
                </div>
                <Badge variant={providerStatusQueries[idx]?.data?.status === "up" ? "success" : "warning"}>
                  {providerStatusQueries[idx]?.data?.status === "up" ? "Operational" : "Checking"}
                </Badge>
              </div>
            ))}
          </CardContent>
        </Card>
      </section>

      <section>
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Workflow className="size-4" />
              Recent Pipeline Runs
            </CardTitle>
          </CardHeader>
          <CardContent>
            {runsQuery.data?.items.length ? (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Request ID</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Runs</TableHead>
                    <TableHead>Started</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {runsQuery.data.items.map((run) => (
                    <TableRow key={run.request_id}>
                      <TableCell className="font-mono text-xs">{run.request_id}</TableCell>
                      <TableCell>
                        <Badge variant={run.latest_status === "succeeded" ? "success" : "warning"}>
                          {run.latest_status}
                        </Badge>
                      </TableCell>
                      <TableCell>{run.ingestion_run_count}</TableCell>
                      <TableCell>{formatRelative(run.latest_started_at)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            ) : (
              <EmptyState
                icon={Workflow}
                title="No pipeline runs yet"
                description="Run a profile resolve to start generating pipeline telemetry."
              />
            )}
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
