import { useQuery } from "@tanstack/react-query";
import { History, Link2, Sigma } from "lucide-react";
import { useParams } from "react-router-dom";

import { getCanonicalProfile, listProfiles } from "../../api/profiles-api";
import { EmptyState } from "../../components/common/empty-state";
import { JsonViewer } from "../../components/common/json-viewer";
import { Badge } from "../../components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../../components/ui/card";
import { Progress } from "../../components/ui/progress";
import { formatRelative } from "../../utils/format";

export function CanonicalDetailPage() {
  const { id } = useParams<{ id: string }>();

  const canonicalQuery = useQuery({
    queryKey: ["canonical", id],
    queryFn: () => getCanonicalProfile(id!),
    enabled: Boolean(id),
  });

  const linkedProfilesQuery = useQuery({
    queryKey: ["profiles", "canonical-links", id],
    queryFn: () => listProfiles({ page: 1, size: 100 }),
    enabled: Boolean(id),
  });

  const linkedProfiles = (linkedProfilesQuery.data?.items ?? []).filter(
    (item) => item.canonical_person_id === id,
  );

  if (!id) {
    return (
      <EmptyState
        icon={Sigma}
        title="Missing canonical id"
        description="Please open this page from canonical profile list."
      />
    );
  }

  if (canonicalQuery.isLoading) {
    return <p className="text-sm text-muted-foreground">Loading canonical profile...</p>;
  }

  if (!canonicalQuery.data) {
    return (
      <EmptyState
        icon={Sigma}
        title="Canonical profile not found"
        description="The requested canonical id does not exist."
      />
    );
  }

  const confidence = canonicalQuery.data.linked_profiles
    ? Math.min(100, (canonicalQuery.data.llm_summaries + canonicalQuery.data.versions) * 10)
    : 0;

  return (
    <div className="space-y-6">
      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <Card>
          <CardHeader>
            <CardDescription>Canonical ID</CardDescription>
            <CardTitle className="font-mono text-xs">{canonicalQuery.data.id}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader>
            <CardDescription>Status</CardDescription>
            <CardTitle>
              <Badge variant={canonicalQuery.data.status === "active" ? "success" : "warning"}>
                {canonicalQuery.data.status}
              </Badge>
            </CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader>
            <CardDescription>Linked Accounts</CardDescription>
            <CardTitle>{canonicalQuery.data.linked_profiles}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader>
            <CardDescription>Version History</CardDescription>
            <CardTitle>{canonicalQuery.data.versions}</CardTitle>
          </CardHeader>
        </Card>
      </section>

      <section className="grid gap-6 xl:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Merged Fields</CardTitle>
          </CardHeader>
          <CardContent>
            <JsonViewer data={canonicalQuery.data} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Confidence</CardTitle>
            <CardDescription>Derived from available version + LLM evidence counts</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <Progress value={confidence} />
            <p className="text-sm text-muted-foreground">{confidence.toFixed(1)}%</p>
          </CardContent>
        </Card>
      </section>

      <section className="grid gap-6 xl:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Link2 className="size-4" /> Linked Source Accounts
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {linkedProfiles.length ? (
              linkedProfiles.map((profile) => (
                <div key={profile.id} className="rounded-lg border border-border p-3">
                  <p className="text-sm font-medium">{profile.provider}</p>
                  <p className="text-xs text-muted-foreground">
                    {profile.display_name || profile.username || profile.external_id}
                  </p>
                </div>
              ))
            ) : (
              <EmptyState
                icon={Link2}
                title="No linked profiles on current page"
                description="Linked profiles may exist outside the first profile page."
              />
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <History className="size-4" /> Version Timeline
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {Array.from({ length: canonicalQuery.data.versions }, (_, index) => (
              <div key={index} className="rounded-lg border border-border p-3">
                <p className="text-sm font-medium">Version {index + 1}</p>
                <p className="text-xs text-muted-foreground">
                  Historical snapshot available in backend ({formatRelative(new Date().toISOString())})
                </p>
              </div>
            ))}
            {!canonicalQuery.data.versions ? (
              <p className="text-sm text-muted-foreground">No historical versions recorded yet.</p>
            ) : null}
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
