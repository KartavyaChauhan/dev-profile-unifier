import { useQueries, useQuery } from "@tanstack/react-query";
import { Filter, Search, UserRoundCheck } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { getCanonicalProfile, listProfiles, listProviders } from "../../api/profiles-api";
import { EmptyState } from "../../components/common/empty-state";
import { Badge } from "../../components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "../../components/ui/card";
import { Input } from "../../components/ui/input";
import { Select } from "../../components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "../../components/ui/table";
import type { CanonicalProfile } from "../../types/api";
import { formatRelative } from "../../utils/format";

export function CanonicalListPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialSearch = searchParams.get("q") ?? "";
  const [search, setSearch] = useState(initialSearch);
  const [provider, setProvider] = useState("");
  const [page, setPage] = useState(1);

  useEffect(() => {
    setSearch(initialSearch);
  }, [initialSearch]);

  useEffect(() => {
    setPage(1);
  }, [search, provider]);

  const profilesQuery = useQuery({
    queryKey: ["profiles", "canonical", page, search, provider],
    queryFn: () =>
      listProfiles({
        page,
        size: 50,
        search: search || undefined,
        provider: provider || undefined,
      }),
  });

  const providersQuery = useQuery({ queryKey: ["providers"], queryFn: listProviders });

  const canonicalIds = useMemo(
    () =>
      [...new Set((profilesQuery.data?.items ?? []).map((item) => item.canonical_person_id).filter(Boolean))] as string[],
    [profilesQuery.data?.items],
  );

  const canonicalQueries = useQueries({
    queries: canonicalIds.map((id) => ({
      queryKey: ["canonical", id],
      queryFn: () => getCanonicalProfile(id),
    })),
  });

  const canonicalItems = canonicalQueries
    .map((query) => query.data)
    .filter((item): item is CanonicalProfile => Boolean(item));

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <UserRoundCheck className="size-4" /> Canonical Profiles
          </CardTitle>
        </CardHeader>
        <CardContent className="grid gap-3 md:grid-cols-3">
          <div className="relative md:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-3 size-4 text-muted-foreground" />
            <Input
              className="pl-9"
              value={search}
              onChange={(event) => {
                const next = event.target.value;
                setSearch(next);
                const nextParams = new URLSearchParams(searchParams);
                if (next.trim()) {
                  nextParams.set("q", next);
                } else {
                  nextParams.delete("q");
                }
                setSearchParams(nextParams, { replace: true });
              }}
              placeholder="Search by username, display name, external id"
            />
          </div>
          <div className="flex gap-2">
            <Select value={provider} onChange={(event) => setProvider(event.target.value)}>
              <option value="">All providers</option>
              {(providersQuery.data?.items ?? []).map((item) => (
                <option key={item.slug} value={item.slug}>
                  {item.name}
                </option>
              ))}
            </Select>
            <button
              type="button"
              className="inline-flex h-10 items-center justify-center rounded-md border border-border px-3"
              onClick={() => {
                setSearch("");
                setProvider("");
                const nextParams = new URLSearchParams(searchParams);
                nextParams.delete("q");
                setSearchParams(nextParams, { replace: true });
              }}
            >
              <Filter className="size-4" />
            </button>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardContent className="pt-6">
          {canonicalItems.length ? (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Canonical ID</TableHead>
                  <TableHead>Name</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Linked Profiles</TableHead>
                  <TableHead>Versions</TableHead>
                  <TableHead>Last Seen</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {canonicalItems.map((item) => (
                  <TableRow key={item.id}>
                    <TableCell className="font-mono text-xs">
                      <Link to={`/canonical/${item.id}`} className="text-primary hover:underline">
                        {item.id}
                      </Link>
                    </TableCell>
                    <TableCell>{item.display_name || item.username || "Unknown"}</TableCell>
                    <TableCell>
                      <Badge variant={item.status === "active" ? "success" : "warning"}>
                        {item.status}
                      </Badge>
                    </TableCell>
                    <TableCell>{item.linked_profiles}</TableCell>
                    <TableCell>{item.versions}</TableCell>
                    <TableCell>{formatRelative(profilesQuery.data?.items[0]?.last_seen_at)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          ) : (
            <EmptyState
              icon={UserRoundCheck}
              title="No canonical profiles in this page"
              description="Try broadening filters or navigating pages."
            />
          )}
        </CardContent>
      </Card>

      <div className="flex items-center justify-between rounded-lg border border-border bg-card p-3">
        <p className="text-sm text-muted-foreground">
          Page {profilesQuery.data?.page.page ?? page} of {profilesQuery.data?.page.total_pages ?? "?"}
        </p>
        <div className="flex gap-2">
          <button
            type="button"
            className="rounded-md border border-border px-3 py-1 text-sm"
            onClick={() => setPage((current) => Math.max(1, current - 1))}
          >
            Previous
          </button>
          <button
            type="button"
            className="rounded-md border border-border px-3 py-1 text-sm"
            onClick={() => setPage((current) => current + 1)}
          >
            Next
          </button>
        </div>
      </div>
    </div>
  );
}
