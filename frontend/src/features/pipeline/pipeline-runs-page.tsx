import { useQuery } from "@tanstack/react-query";
import { ChevronDown, ChevronUp, Workflow } from "lucide-react";
import { Fragment } from "react";
import { useState } from "react";

import { listAdminErrors, listPipelineRuns } from "../../api/admin-api";
import { EmptyState } from "../../components/common/empty-state";
import { Badge } from "../../components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "../../components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "../../components/ui/table";
import { formatRelative } from "../../utils/format";

export function PipelineRunsPage() {
  const [expanded, setExpanded] = useState<string | null>(null);

  const runsQuery = useQuery({
    queryKey: ["pipeline-runs", "table"],
    queryFn: () => listPipelineRuns({ page: 1, size: 50 }),
  });

  const errorsQuery = useQuery({
    queryKey: ["admin-errors", "pipeline"],
    queryFn: () => listAdminErrors({ page: 1, size: 100 }),
  });

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Workflow className="size-4" /> Pipeline Runs
        </CardTitle>
      </CardHeader>
      <CardContent>
        {runsQuery.data?.items.length ? (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead></TableHead>
                <TableHead>Request ID</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Provider Success</TableHead>
                <TableHead>Started</TableHead>
                <TableHead>Finished</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {runsQuery.data.items.map((run) => {
                const relatedErrors = (errorsQuery.data?.items ?? []).filter(
                  (item) => item.id.includes(run.request_id.slice(0, 8)) || item.source === "ingestion_run",
                );
                const isOpen = expanded === run.request_id;
                return (
                  <Fragment key={run.request_id}>
                    <TableRow>
                      <TableCell>
                        <button
                          type="button"
                          className="rounded p-1 hover:bg-muted"
                          onClick={() => setExpanded(isOpen ? null : run.request_id)}
                        >
                          {isOpen ? <ChevronUp className="size-4" /> : <ChevronDown className="size-4" />}
                        </button>
                      </TableCell>
                      <TableCell className="font-mono text-xs">{run.request_id}</TableCell>
                      <TableCell>
                        <Badge variant={run.latest_status === "succeeded" ? "success" : "warning"}>
                          {run.latest_status}
                        </Badge>
                      </TableCell>
                      <TableCell>{run.ingestion_run_count} providers</TableCell>
                      <TableCell>{formatRelative(run.latest_started_at)}</TableCell>
                      <TableCell>{formatRelative(run.latest_finished_at)}</TableCell>
                    </TableRow>
                    {isOpen ? (
                      <TableRow>
                        <TableCell colSpan={6}>
                          <div className="rounded-lg border border-border bg-muted/20 p-3">
                            <p className="mb-2 text-sm font-medium">Run Details</p>
                            <p className="text-xs text-muted-foreground">
                              Request {run.request_id} processed with {run.ingestion_run_count} ingestion run(s).
                            </p>
                            <div className="mt-3 space-y-2">
                              <p className="text-xs font-medium uppercase text-muted-foreground">Errors</p>
                              {relatedErrors.length ? (
                                relatedErrors.slice(0, 5).map((error) => (
                                  <div key={`${error.source}-${error.id}`} className="rounded border border-border p-2">
                                    <p className="text-xs font-medium">{error.source}</p>
                                    <p className="text-xs text-muted-foreground">{error.error_message}</p>
                                  </div>
                                ))
                              ) : (
                                <p className="text-xs text-muted-foreground">No related errors.</p>
                              )}
                            </div>
                          </div>
                        </TableCell>
                      </TableRow>
                    ) : null}
                  </Fragment>
                );
              })}
            </TableBody>
          </Table>
        ) : (
          <EmptyState
            icon={Workflow}
            title="No pipeline runs"
            description="Resolve a profile to generate pipeline run records."
          />
        )}
      </CardContent>
    </Card>
  );
}
