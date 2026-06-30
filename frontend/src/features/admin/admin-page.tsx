import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, Bot, Database, ShieldAlert } from "lucide-react";

import {
  listAdminErrors,
  listEntityResolutionRuns,
  listIngestionRuns,
  listLlmSummaries,
} from "../../api/admin-api";
import { Badge } from "../../components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "../../components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "../../components/ui/table";
import { formatRelative } from "../../utils/format";

export function AdminPage() {
  const ingestionsQuery = useQuery({
    queryKey: ["admin", "ingestions"],
    queryFn: () => listIngestionRuns({ page: 1, size: 20 }),
  });
  const resolutionQuery = useQuery({
    queryKey: ["admin", "resolution"],
    queryFn: () => listEntityResolutionRuns({ page: 1, size: 20 }),
  });
  const llmQuery = useQuery({
    queryKey: ["admin", "llm"],
    queryFn: () => listLlmSummaries({ page: 1, size: 20 }),
  });
  const errorsQuery = useQuery({
    queryKey: ["admin", "errors"],
    queryFn: () => listAdminErrors({ page: 1, size: 20 }),
  });

  return (
    <div className="space-y-6">
      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Ingestion Runs</CardTitle>
          </CardHeader>
          <CardContent className="flex items-center justify-between">
            <p className="text-2xl font-semibold">{ingestionsQuery.data?.items.length ?? 0}</p>
            <Database className="size-5 text-primary" />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Resolution Runs</CardTitle>
          </CardHeader>
          <CardContent className="flex items-center justify-between">
            <p className="text-2xl font-semibold">{resolutionQuery.data?.items.length ?? 0}</p>
            <ShieldAlert className="size-5 text-primary" />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">LLM Summaries</CardTitle>
          </CardHeader>
          <CardContent className="flex items-center justify-between">
            <p className="text-2xl font-semibold">{llmQuery.data?.items.length ?? 0}</p>
            <Bot className="size-5 text-primary" />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Errors</CardTitle>
          </CardHeader>
          <CardContent className="flex items-center justify-between">
            <p className="text-2xl font-semibold">{errorsQuery.data?.items.length ?? 0}</p>
            <AlertTriangle className="size-5 text-red-300" />
          </CardContent>
        </Card>
      </section>

      <Card>
        <CardHeader>
          <CardTitle>Recent Admin Errors</CardTitle>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Source</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Error</TableHead>
                <TableHead>Created</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {(errorsQuery.data?.items ?? []).map((error) => (
                <TableRow key={`${error.source}-${error.id}`}>
                  <TableCell>{error.source}</TableCell>
                  <TableCell>
                    <Badge variant={error.status === "failed" ? "danger" : "warning"}>{error.status}</Badge>
                  </TableCell>
                  <TableCell>{error.error_message}</TableCell>
                  <TableCell>{formatRelative(error.created_at)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}
