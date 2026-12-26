"use client";

import * as React from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, TerminalWindow } from "@phosphor-icons/react";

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
import { agentsApi, membersApi, memoryApi, sessionsApi } from "@/lib/api/endpoints";
import { formatTimestamp } from "@/lib/utils";
import { useToast } from "@/providers/toast-provider";
import type { AgentProvider, ConnectionStatus } from "@/types/api";
import { AgentContributionsChart } from "./agent-contributions-chart";
import { AgentNeuralGraph } from "./agent-neural-graph";

export function AgentsClient({ projectId }: { projectId: string }) {
  const queryClient = useQueryClient();
  const { notify } = useToast();

  const [showForm, setShowForm] = React.useState(false);
  const [provider, setProvider] = React.useState<AgentProvider>("CODEX");
  const [displayName, setDisplayName] = React.useState("");
  const [memberId, setMemberId] = React.useState("");
  const [submitting, setSubmitting] = React.useState(false);
  const [formError, setFormError] = React.useState<unknown>(null);

  const agentsQuery = useQuery({
    queryKey: ["project", projectId, "agents"],
    queryFn: ({ signal }) => agentsApi.list(projectId, { limit: 50, offset: 0 }, signal),
  });
  const membersQuery = useQuery({
    queryKey: ["project", projectId, "members"],
    queryFn: ({ signal }) => membersApi.list(projectId, { limit: 50, offset: 0 }, signal),
  });
  const sessionsQuery = useQuery({
    queryKey: ["project", projectId, "sessions"],
    queryFn: ({ signal }) => sessionsApi.list(projectId, { limit: 100, offset: 0 }, signal),
  });
  const memoryQuery = useQuery({
    queryKey: ["project", projectId, "memory", "contributions", "agents-chart"],
    queryFn: ({ signal }) => memoryApi.contributions(projectId, signal),
    retry: false,
  });

  const sessionCountByAgent = React.useMemo(() => {
    const counts = new Map<string, number>();
    for (const sess of sessionsQuery.data?.items ?? []) {
      if (sess.agent_id) {
        counts.set(sess.agent_id, (counts.get(sess.agent_id) ?? 0) + 1);
      }
    }
    return counts;
  }, [sessionsQuery.data]);

  async function handleRegister(e: React.FormEvent) {
    e.preventDefault();
    if (displayName.trim().length < 2) return;
    setFormError(null);
    setSubmitting(true);
    try {
      await agentsApi.register(projectId, {
        provider,
        display_name: displayName.trim(),
        member_id: memberId || null,
      });
      setDisplayName("");
      setMemberId("");
      setShowForm(false);
      await queryClient.invalidateQueries({ queryKey: ["project", projectId, "agents"] });
      notify({ title: "Agent registered", variant: "success" });
    } catch (err) {
      setFormError(err);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleStatusChange(agentId: string, connectionStatus: ConnectionStatus) {
    try {
      await agentsApi.update(agentId, {
        connection_status: connectionStatus,
        last_seen_at: new Date().toISOString(),
      });
      await queryClient.invalidateQueries({ queryKey: ["project", projectId, "agents"] });
      notify({ title: `Agent marked ${connectionStatus}`, variant: "success" });
    } catch (err) {
      notify({
        title: "Status update failed",
        description: err instanceof Error ? err.message : "Could not update agent",
        variant: "error",
      });
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 border-b border-border pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Coding agents</h1>
          <p className="mt-0.5 text-xs text-muted-foreground">
            Registered agents start with status &ldquo;registered&rdquo; until verified live activity updates them.
          </p>
        </div>
        <Button type="button" size="sm" onClick={() => setShowForm((s) => !s)}>
          <Plus className="h-3.5 w-3.5" />
          {showForm ? "Close form" : "Register agent"}
        </Button>
      </div>

      {showForm ? (
        <Card>
          <CardHeader>
            <CardTitle>Register coding agent</CardTitle>
            <CardDescription>
              Associates an AI coding tool with this project without storing credentials.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleRegister} className="space-y-3">
              {formError ? <ErrorBanner error={formError} title="Agent registration failed" /> : null}
              <div className="grid gap-3 sm:grid-cols-3">
                <div className="space-y-1.5">
                  <Label htmlFor="agent-provider">Provider</Label>
                  <Select
                    id="agent-provider"
                    value={provider}
                    onChange={(e) => setProvider(e.target.value as AgentProvider)}
                  >
                    <option value="CODEX">CODEX</option>
                    <option value="CLAUDE_CODE">CLAUDE_CODE</option>
                    <option value="CURSOR">CURSOR</option>
                    <option value="OPENCODE">OPENCODE</option>
                    <option value="OTHER">OTHER</option>
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="agent-name">Display name</Label>
                  <Input
                    id="agent-name"
                    required
                    minLength={2}
                    placeholder="Codex Local Runner"
                    value={displayName}
                    onChange={(e) => setDisplayName(e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="agent-member">Teammate (optional)</Label>
                  <Select
                    id="agent-member"
                    value={memberId}
                    onChange={(e) => setMemberId(e.target.value)}
                  >
                    <option value="">Unlinked</option>
                    {(membersQuery.data?.items ?? []).map((member) => (
                      <option key={member.id} value={member.id}>
                        {member.teammate_identity}
                      </option>
                    ))}
                  </Select>
                </div>
              </div>
              <div className="flex justify-end gap-2">
                <Button type="button" variant="outline" size="sm" onClick={() => setShowForm(false)}>
                  Cancel
                </Button>
                <Button type="submit" size="sm" disabled={submitting}>
                  {submitting ? "Registering..." : "Register agent"}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      ) : null}

      {agentsQuery.isLoading ? (
        <TableSkeleton rows={4} />
      ) : agentsQuery.isError ? (
        <ErrorBanner
          error={agentsQuery.error}
          title="Unable to fetch agents"
          onRetry={() => agentsQuery.refetch()}
        />
      ) : (agentsQuery.data?.items.length ?? 0) === 0 ? (
        <EmptyState
          icon={TerminalWindow}
          title="No coding agents registered"
          description="Register Codex, Claude Code, Cursor, or OpenCode instances participating in this project."
        />
      ) : (
        <Card>
          <CardContent className="p-0">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Agent</TableHead>
                  <TableHead>Provider</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Sessions</TableHead>
                  <TableHead>Last seen</TableHead>
                  <TableHead className="text-right">Update status</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {agentsQuery.data?.items.map((ag) => (
                  <TableRow key={ag.id}>
                    <TableCell className="font-medium">{ag.display_name}</TableCell>
                    <TableCell className="font-mono text-xs">{ag.provider}</TableCell>
                    <TableCell>
                      <StatusBadge value={ag.connection_status} />
                    </TableCell>
                    <TableCell className="font-mono text-xs">
                      {sessionCountByAgent.get(ag.id) ?? 0}
                    </TableCell>
                    <TableCell className="font-mono text-xs text-muted-foreground">
                      {formatTimestamp(ag.last_seen_at)}
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="inline-block w-36">
                        <Select
                          aria-label={`Connection status for ${ag.display_name}`}
                          value={ag.connection_status}
                          onChange={(e) =>
                            handleStatusChange(ag.id, e.target.value as ConnectionStatus)
                          }
                        >
                          <option value="registered">registered</option>
                          <option value="connected">connected</option>
                          <option value="disconnected">disconnected</option>
                          <option value="error">error</option>
                        </Select>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      )}

      <AgentContributionsChart
        agents={agentsQuery.data?.items ?? []}
        sessions={sessionsQuery.data?.items ?? []}
        contributions={memoryQuery.data ?? null}
      />

      <AgentNeuralGraph contributions={memoryQuery.data ?? null} />
    </div>
  );
}
