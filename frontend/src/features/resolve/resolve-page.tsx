import { useMutation, useQuery } from "@tanstack/react-query";
import { BrainCircuit, Network, PlayCircle } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";

import { listLlmSummaries } from "../../api/admin-api";
import { getCanonicalProfile, listProviders, resolveProfile } from "../../api/profiles-api";
import { EmptyState } from "../../components/common/empty-state";
import { JsonViewer } from "../../components/common/json-viewer";
import { Timeline, type TimelineStep } from "../../components/common/timeline";
import { Badge } from "../../components/ui/badge";
import { Button } from "../../components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../../components/ui/card";
import { Input } from "../../components/ui/input";
import { Progress } from "../../components/ui/progress";
import { pushResolveHistory } from "../../hooks/use-resolve-history";
import { formatDurationMs, formatRelative, percent } from "../../utils/format";

const RESOLVE_TIMEOUT_MS = 45_000;

export function ResolvePage() {
  const [searchParams] = useSearchParams();
  const [identifier, setIdentifier] = useState(searchParams.get("identifier") ?? "");
  const [visibleProviders, setVisibleProviders] = useState<string[]>([]);
  const [resolveAbortReason, setResolveAbortReason] = useState<"timeout" | "user" | null>(null);

  const activeControllerRef = useRef<AbortController | null>(null);
  const activeTimeoutRef = useRef<number | null>(null);

  useEffect(() => {
    const fromSearch = searchParams.get("identifier") ?? "";
    setIdentifier((current) => (current === fromSearch ? current : fromSearch));
  }, [searchParams]);

  useEffect(() => {
    return () => {
      if (activeTimeoutRef.current !== null) {
        window.clearTimeout(activeTimeoutRef.current);
        activeTimeoutRef.current = null;
      }
      if (activeControllerRef.current) {
        activeControllerRef.current.abort();
        activeControllerRef.current = null;
      }
    };
  }, []);

  const providersQuery = useQuery({ queryKey: ["providers"], queryFn: listProviders });

  const resolveMutation = useMutation({
    mutationFn: async ({ identifier: payloadIdentifier }: { identifier: string }) => {
      if (activeTimeoutRef.current !== null) {
        window.clearTimeout(activeTimeoutRef.current);
        activeTimeoutRef.current = null;
      }
      if (activeControllerRef.current) {
        activeControllerRef.current.abort();
      }

      const controller = new AbortController();
      activeControllerRef.current = controller;
      setResolveAbortReason(null);

      activeTimeoutRef.current = window.setTimeout(() => {
        setResolveAbortReason("timeout");
        controller.abort();
      }, RESOLVE_TIMEOUT_MS);

      return resolveProfile({ identifier: payloadIdentifier }, { signal: controller.signal });
    },
    onSuccess: (response) => {
      if (activeTimeoutRef.current !== null) {
        window.clearTimeout(activeTimeoutRef.current);
        activeTimeoutRef.current = null;
      }
      activeControllerRef.current = null;
      setResolveAbortReason(null);
      pushResolveHistory({
        request_id: response.result.request_id,
        final_confidence: response.result.final_confidence,
        final_decision: response.result.final_decision,
        created_at: new Date().toISOString(),
      });
    },
    onError: () => {
      if (activeTimeoutRef.current !== null) {
        window.clearTimeout(activeTimeoutRef.current);
        activeTimeoutRef.current = null;
      }
      activeControllerRef.current = null;
    },
  });

  const canonicalQuery = useQuery({
    queryKey: ["canonical", resolveMutation.data?.result.canonical_person_id],
    queryFn: () => getCanonicalProfile(resolveMutation.data!.result.canonical_person_id!),
    enabled: Boolean(resolveMutation.data?.result.canonical_person_id),
  });

  const llmQuery = useQuery({
    queryKey: ["llm-summaries", resolveMutation.data?.result.canonical_person_id],
    queryFn: () => listLlmSummaries({ page: 1, size: 20 }),
    enabled: Boolean(resolveMutation.data?.result.gemini_invoked),
  });

  const activeProviders = useMemo(
    () => (visibleProviders.length ? visibleProviders : resolveMutation.data?.result.providers_attempted ?? []),
    [resolveMutation.data?.result.providers_attempted, visibleProviders],
  );

  const steps: TimelineStep[] = [
    {
      label: "Ingestion",
      status: resolveMutation.isPending
        ? "active"
        : resolveMutation.data
          ? "done"
          : "pending",
      detail: "Collecting profile data from connected providers",
    },
    {
      label: "Entity Resolution",
      status: resolveMutation.data ? "done" : "pending",
      detail: "Computing confidence and decision",
    },
    {
      label: "Canonicalization",
      status: resolveMutation.data?.result.canonical_person_id ? "done" : "pending",
      detail: "Building canonical profile from merged fields",
    },
    {
      label: "Gemini Verification",
      status:
        resolveMutation.data?.result.gemini_invoked && resolveMutation.data?.result.summary_generated
          ? "done"
          : resolveMutation.data?.result.gemini_invoked
            ? "active"
            : "pending",
      detail: "LLM review for borderline decisions",
    },
  ];

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>Resolve Identity</CardTitle>
          <CardDescription>
            Run the production pipeline for a username or identifier.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <form
            className="flex flex-col gap-3 md:flex-row"
            onSubmit={(event) => {
              event.preventDefault();
              if (!identifier.trim()) return;
              resolveMutation.mutate({ identifier: identifier.trim() });
            }}
          >
            <Input
              value={identifier}
              onChange={(event) => setIdentifier(event.target.value)}
              placeholder="e.g. octocat, torvalds"
              className="md:max-w-md"
            />
            <Button type="submit" disabled={resolveMutation.isPending || !identifier.trim()}>
              <PlayCircle className="mr-2 size-4" />
              {resolveMutation.isPending ? "Resolving..." : "Resolve"}
            </Button>
            {resolveMutation.isPending ? (
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  setResolveAbortReason("user");
                  activeControllerRef.current?.abort();
                }}
              >
                Cancel
              </Button>
            ) : null}
          </form>

          {resolveMutation.isPending ? (
            <p className="text-xs text-muted-foreground">
              Request will time out after {Math.floor(RESOLVE_TIMEOUT_MS / 1000)}s.
            </p>
          ) : null}

          <div className="flex flex-wrap gap-2">
            {(providersQuery.data?.items ?? []).map((provider) => {
              const selected = visibleProviders.includes(provider.slug);
              return (
                <button
                  key={provider.slug}
                  type="button"
                  className={`rounded-full border px-3 py-1 text-xs transition ${
                    selected
                      ? "border-primary bg-primary/15 text-primary"
                      : "border-border bg-background text-muted-foreground"
                  }`}
                  onClick={() => {
                    setVisibleProviders((current) =>
                      current.includes(provider.slug)
                        ? current.filter((slug) => slug !== provider.slug)
                        : [...current, provider.slug],
                    );
                  }}
                >
                  {provider.name}
                </button>
              );
            })}
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Execution Timeline</CardTitle>
        </CardHeader>
        <CardContent>
          <Timeline steps={steps} />
        </CardContent>
      </Card>

      {resolveMutation.data ? (
        <>
          <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            <Card>
              <CardHeader>
                <CardDescription>Decision</CardDescription>
                <CardTitle>{resolveMutation.data.result.final_decision}</CardTitle>
              </CardHeader>
              <CardContent>
                <Badge variant="secondary">Request {resolveMutation.data.result.request_id}</Badge>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardDescription>Confidence</CardDescription>
                <CardTitle>{percent(resolveMutation.data.result.final_confidence)}</CardTitle>
              </CardHeader>
              <CardContent>
                <Progress value={resolveMutation.data.result.final_confidence} />
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardDescription>Duration</CardDescription>
                <CardTitle>{formatDurationMs(resolveMutation.data.result.duration_ms)}</CardTitle>
              </CardHeader>
            </Card>

            <Card>
              <CardHeader>
                <CardDescription>Gemini</CardDescription>
                <CardTitle>
                  {resolveMutation.data.result.gemini_invoked ? "Invoked" : "Not Invoked"}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-xs text-muted-foreground">
                  Summary generated: {resolveMutation.data.result.summary_generated ? "yes" : "no"}
                </p>
              </CardContent>
            </Card>
          </section>

          <section className="grid gap-6 xl:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Network className="size-4" /> Provider Results
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {activeProviders.map((provider) => {
                  const success = resolveMutation.data.result.providers_succeeded.includes(provider);
                  return (
                    <div key={provider} className="flex items-center justify-between rounded-lg border border-border p-3">
                      <span className="text-sm font-medium">{provider}</span>
                      <Badge variant={success ? "success" : "danger"}>
                        {success ? "succeeded" : "failed"}
                      </Badge>
                    </div>
                  );
                })}
                {!activeProviders.length ? (
                  <p className="text-sm text-muted-foreground">No providers selected.</p>
                ) : null}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Entity Resolution Signals</CardTitle>
                <CardDescription>
                  Backend currently exposes aggregate decision + confidence only.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="rounded-lg border border-dashed border-border p-4 text-sm text-muted-foreground">
                  Granular signal payload is not currently available in the API response.
                  Use final decision and errors below for investigation.
                </div>
              </CardContent>
            </Card>
          </section>

          <section className="grid gap-6 xl:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Canonical Profile</CardTitle>
                <CardDescription>
                  {canonicalQuery.data ? `Fetched ${formatRelative(new Date().toISOString())}` : "No canonical profile generated for this run."}
                </CardDescription>
              </CardHeader>
              <CardContent>
                {canonicalQuery.data ? (
                  <JsonViewer data={canonicalQuery.data} />
                ) : (
                  <EmptyState
                    icon={Network}
                    title="No canonical profile"
                    description="This pipeline run did not produce a canonical person id."
                  />
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <BrainCircuit className="size-4" /> Gemini Reasoning
                </CardTitle>
              </CardHeader>
              <CardContent>
                {llmQuery.data?.items.length ? (
                  <div className="space-y-3">
                    {llmQuery.data.items
                      .filter((item) => item.canonical_person_id === resolveMutation.data?.result.canonical_person_id)
                      .slice(0, 3)
                      .map((summary) => (
                        <div key={summary.id} className="rounded-lg border border-border p-3">
                          <p className="text-sm">{summary.summary_text}</p>
                          <p className="mt-2 text-xs text-muted-foreground">
                            {summary.model_name} • {formatRelative(summary.created_at)}
                          </p>
                        </div>
                      ))}
                  </div>
                ) : (
                  <EmptyState
                    icon={BrainCircuit}
                    title="No LLM summary found"
                    description="No Gemini summary is currently available for this run."
                  />
                )}
              </CardContent>
            </Card>
          </section>

          <Card>
            <CardHeader>
              <CardTitle>Error Details</CardTitle>
            </CardHeader>
            <CardContent>
              <JsonViewer data={resolveMutation.data.result.errors} />
            </CardContent>
          </Card>
        </>
      ) : null}

      {resolveMutation.isError ? (
        <Card>
          <CardHeader>
            <CardTitle className="text-red-300">Resolve failed</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              {resolveAbortReason === "timeout"
                ? "Resolve request timed out. Please try again or narrow the identifier."
                : resolveAbortReason === "user"
                  ? "Resolve request canceled."
                  : resolveMutation.error.message}
            </p>
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}
