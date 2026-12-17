"use client";

import * as React from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, UsersThree } from "@phosphor-icons/react";

import { EmptyState } from "@/components/empty-state";
import { ErrorBanner } from "@/components/error-banner";
import { TableSkeleton } from "@/components/loading-skeleton";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { authApi, membersApi, projectsApi } from "@/lib/api/endpoints";
import { formatTimestamp } from "@/lib/utils";
import { useToast } from "@/providers/toast-provider";
import type { KeySetupStatus, MemberRole } from "@/types/api";

export function TeamClient({ projectId }: { projectId: string }) {
  const queryClient = useQueryClient();
  const { notify } = useToast();

  const [teammateIdentity, setTeammateIdentity] = React.useState("");
  const [role, setRole] = React.useState<MemberRole>("member");
  const [keyStatus, setKeyStatus] = React.useState<KeySetupStatus>("pending");
  const [submitting, setSubmitting] = React.useState(false);
  const [addError, setAddError] = React.useState<unknown>(null);

  const meQuery = useQuery({
    queryKey: ["auth", "me"],
    queryFn: ({ signal }) => authApi.me(signal),
  });
  const projectQuery = useQuery({
    queryKey: ["project", projectId],
    queryFn: ({ signal }) => projectsApi.get(projectId, signal),
  });
  const membersQuery = useQuery({
    queryKey: ["project", projectId, "members"],
    queryFn: ({ signal }) => membersApi.list(projectId, { limit: 50, offset: 0 }, signal),
  });

  const isOwner = Boolean(
    meQuery.data && projectQuery.data && meQuery.data.id === projectQuery.data.owner_id
  );

  async function handleAddMember(e: React.FormEvent) {
    e.preventDefault();
    if (teammateIdentity.trim().length < 2) return;
    setAddError(null);
    setSubmitting(true);
    try {
      await membersApi.add(projectId, {
        teammate_identity: teammateIdentity.trim(),
        role,
        key_setup_status: keyStatus,
      });
      setTeammateIdentity("");
      await queryClient.invalidateQueries({ queryKey: ["project", projectId, "members"] });
      notify({ title: "Project member added", variant: "success" });
    } catch (err) {
      setAddError(err);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleUpdateKeyStatus(memberId: string, nextStatus: KeySetupStatus) {
    try {
      await membersApi.update(projectId, memberId, { key_setup_status: nextStatus });
      await queryClient.invalidateQueries({ queryKey: ["project", projectId, "members"] });
      notify({ title: `Key setup status updated to ${nextStatus}`, variant: "success" });
    } catch (err) {
      notify({
        title: "Member update failed",
        description: err instanceof Error ? err.message : "Permission denied",
        variant: "error",
      });
    }
  }

  const members = membersQuery.data?.items ?? [];
  const sampleInstructions = members[0]?.key_setup_instructions ?? null;

  return (
    <div className="space-y-6">
      <div className="border-b border-border pb-4">
        <h1 className="text-xl font-semibold tracking-tight">Project team</h1>
        <p className="mt-0.5 text-xs text-muted-foreground">
          Tracks project membership and external Geniffy space-scoped key setup status. Oryo never stores plaintext keys or claims automated email invites.
        </p>
      </div>

      {isOwner ? (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Plus className="h-4 w-4 text-primary" />
              Add existing developer or teammate identity
            </CardTitle>
            <CardDescription>
              Owner only. Entering an existing account email links that user immediately.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleAddMember} className="space-y-3">
              {addError ? <ErrorBanner error={addError} title="Could not add member" /> : null}
              <div className="grid gap-3 sm:grid-cols-4">
                <div className="space-y-1 sm:col-span-2">
                  <Label htmlFor="teammate-identity">Teammate email or handle</Label>
                  <Input
                    id="teammate-identity"
                    required
                    minLength={2}
                    placeholder="teammate@example.com"
                    value={teammateIdentity}
                    onChange={(e) => setTeammateIdentity(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="member-role">Role</Label>
                  <Select
                    id="member-role"
                    value={role}
                    onChange={(e) => setRole(e.target.value as MemberRole)}
                  >
                    <option value="member">member</option>
                    <option value="owner">owner</option>
                  </Select>
                </div>
                <div className="space-y-1">
                  <Label htmlFor="member-key-status">Geniffy key status</Label>
                  <Select
                    id="member-key-status"
                    value={keyStatus}
                    onChange={(e) => setKeyStatus(e.target.value as KeySetupStatus)}
                  >
                    <option value="pending">pending</option>
                    <option value="configured">configured</option>
                  </Select>
                </div>
              </div>
              <Button type="submit" size="sm" disabled={submitting}>
                {submitting ? "Adding..." : "Add project member"}
              </Button>
            </form>
          </CardContent>
        </Card>
      ) : null}

      {membersQuery.isLoading ? (
        <TableSkeleton rows={4} />
      ) : membersQuery.isError ? (
        <ErrorBanner
          error={membersQuery.error}
          title="Unable to fetch team members"
          onRetry={() => membersQuery.refetch()}
        />
      ) : members.length === 0 ? (
        <EmptyState
          icon={UsersThree}
          title="No members listed"
          description="Project owners can register teammates here to coordinate space-scoped Geniffy keys."
        />
      ) : (
        <Card>
          <CardContent className="p-0">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Teammate identity</TableHead>
                  <TableHead>Role</TableHead>
                  <TableHead>Account linked</TableHead>
                  <TableHead>Geniffy key setup</TableHead>
                  <TableHead>Added</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {members.map((m) => (
                  <TableRow key={m.id}>
                    <TableCell className="font-mono text-xs font-medium">
                      {m.teammate_identity}
                    </TableCell>
                    <TableCell>
                      <StatusBadge value={m.role} />
                    </TableCell>
                    <TableCell className="font-mono text-xs text-muted-foreground">
                      {m.user_id ? "linked" : "identity-only"}
                    </TableCell>
                    <TableCell>
                      {isOwner ? (
                        <div className="w-36">
                          <Select
                            aria-label={`Key setup status for ${m.teammate_identity}`}
                            value={m.key_setup_status}
                            onChange={(e) =>
                              handleUpdateKeyStatus(m.id, e.target.value as KeySetupStatus)
                            }
                          >
                            <option value="pending">pending</option>
                            <option value="configured">configured</option>
                            <option value="revoked">revoked</option>
                          </Select>
                        </div>
                      ) : (
                        <StatusBadge value={m.key_setup_status} />
                      )}
                    </TableCell>
                    <TableCell className="font-mono text-xs text-muted-foreground">
                      {formatTimestamp(m.created_at)}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      )}

      {sampleInstructions ? (
        <Card>
          <CardHeader>
            <CardTitle>External Geniffy teammate key setup instructions</CardTitle>
            <CardDescription>{sampleInstructions.note}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-xs">
            <p>
              <span className="text-muted-foreground">Space:</span>{" "}
              <span className="font-mono">{sampleInstructions.geniffy_space}</span>
            </p>
            <p>
              <span className="text-muted-foreground">Dashboard keys:</span>{" "}
              <span className="font-mono">{sampleInstructions.dashboard_url}</span>
            </p>
            <p>
              <span className="text-muted-foreground">Skills Review:</span>{" "}
              <span className="font-mono">{sampleInstructions.skills_review_url}</span>
            </p>
            <pre className="overflow-x-auto rounded border border-border bg-muted/30 p-3 font-mono text-[11px]">
              {sampleInstructions.api_example}
            </pre>
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}
