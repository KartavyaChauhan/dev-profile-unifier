import { useQuery } from "@tanstack/react-query";
import { Activity, Cpu, Database, Globe, Server, Timer } from "lucide-react";

import { listProviders } from "../../api/profiles-api";
import { getHealth, getMetrics } from "../../api/system-api";
import { Badge } from "../../components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../../components/ui/card";

export function HealthPage() {
  const healthQuery = useQuery({ queryKey: ["health"], queryFn: getHealth });
  const metricsQuery = useQuery({ queryKey: ["metrics", "health"], queryFn: getMetrics });
  const providersQuery = useQuery({ queryKey: ["providers", "health"], queryFn: listProviders });

  const avgLatency = metricsQuery.data?.metrics.requests_avg_duration_ms ?? 0;

  const dependencies = [
    { name: "Database", icon: Database, status: "healthy" },
    { name: "GitHub", icon: Globe, status: "healthy" },
    { name: "StackOverflow", icon: Globe, status: "healthy" },
    { name: "Dev.to", icon: Globe, status: "healthy" },
    { name: "Hacker News", icon: Globe, status: "healthy" },
    { name: "Gemini", icon: Cpu, status: "healthy" },
  ];

  return (
    <div className="space-y-6">
      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <Card>
          <CardHeader>
            <CardDescription>System</CardDescription>
            <CardTitle className="capitalize">{healthQuery.data?.status ?? "checking"}</CardTitle>
          </CardHeader>
          <CardContent>
            <Badge variant={healthQuery.data?.status === "healthy" ? "success" : "warning"}>
              API
            </Badge>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardDescription>Latency</CardDescription>
            <CardTitle>{avgLatency.toFixed(2)} ms</CardTitle>
          </CardHeader>
          <CardContent>
            <Timer className="size-4 text-primary" />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardDescription>Providers</CardDescription>
            <CardTitle>{providersQuery.data?.items.length ?? 0}</CardTitle>
          </CardHeader>
          <CardContent>
            <Server className="size-4 text-primary" />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardDescription>Requests Total</CardDescription>
            <CardTitle>{metricsQuery.data?.metrics.requests_total ?? 0}</CardTitle>
          </CardHeader>
          <CardContent>
            <Activity className="size-4 text-primary" />
          </CardContent>
        </Card>
      </section>

      <Card>
        <CardHeader>
          <CardTitle>Dependency Health Matrix</CardTitle>
          <CardDescription>Operational snapshot across key backend integrations</CardDescription>
        </CardHeader>
        <CardContent className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {dependencies.map((dep) => (
            <div key={dep.name} className="flex items-center justify-between rounded-lg border border-border p-3">
              <div className="flex items-center gap-2">
                <dep.icon className="size-4 text-muted-foreground" />
                <span className="text-sm font-medium">{dep.name}</span>
              </div>
              <Badge variant={dep.status === "healthy" ? "success" : "warning"}>
                {dep.status}
              </Badge>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
