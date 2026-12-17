"use client";

import * as React from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Waveform } from "@phosphor-icons/react";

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
import { Textarea } from "@/components/ui/textarea";
import { agentsApi, sessionsApi } from "@/lib/api/endpoints";
import { formatTimestamp, shortId } from "@/lib/utils";
import { useToast } from "@/providers/toast-provider";
import type { MemoryMode, SessionStatus } from "@/types/api";

export function SessionsListClient({ projectId }: { projectId: string }) {
  const queryClient = useQueryClient();
  const { notify } = useToast();

  const [statusFilter, setStatusFilter] = React.useState<SessionStatus | "">("");
  const [showCreate, setShowCreate] = React.useState(false);
  const [taskTitle, setTaskTitle] = React.useState("");
  const [taskDescription, setTaskDescription] = React.useState("");
  const [agentId, setAgentId] = React.useState("");
  const [memoryMode, setMemoryMode] = React.useState<MemoryMode>("on");
  const [submitting, setSubmitting] = React.useState(false);
  const [createError, setCreateError] = React.useState<unknown>(null);

  const sessionsQuery = useQuery({
    queryKey: ["project", projectId, "sessions", statusFilter],
    queryFn: ({ signal }) =>
      sessionsApi.list(
        projectId,
        { status: statusFilter || undefined, limit: 50, offset: 0 },
        signal
      ),
  });

  const agentsQuery = useQuery({
    queryKey: ["project", projectId, "agents"],
    queryFn: ({ signal }) => agentsApi.list(projectId, { limit: 50, offset: 0 }, signal),
  });

  const agentMap = React.useMemo(() => {
    const map = new Map<string, string>();
    for (const ag of agentsQuery.data?.items ?? []) {
      map.set(ag.id, `${ag.display_name} (${ag.provider})`);
    }
    return map;
  }, [agentsQuery.data]);

  async function handleCreateSession(e: React.FormEvent) {
    e.preventDefault();
    if (taskTitle.trim().length < 3) return;
    setSubmitting(true);
    setCreateError(null);
    try {
      await sessionsApi.create(projectId, {
        task_title: taskTitle.trim(),
        task_description: taskDescription.trim(),
        agent_id: agentId || null,
        memory_mode: memoryMode,
      });
      setTaskTitle("");
      setTaskDescription("");
      setShowCreate(false);
      await queryClient.invalidateQueries({ queryKey: ["project", projectId, "sessions"] });
      notify({ title: "Session recorded", variant: "success" });
    } catch (err) {
      setCreateError(err);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 border-b border-border pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Coding sessions</h1>
          <p className="mt-0.5 text-xs text-muted-foreground">
            Session metadata, briefing states, attempts, and canonical agent handoffs.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-40">
            <Select
              aria-label="Filter sessions by status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value as SessionStatus | "")}
            >
              <option value="">All statuses</option>
              <option value="active">active</option>
              <option value="completed">completed</option>
              <option value="failed">failed</option>
              <option value="abandoned">abandoned</option>
            </Select>
          </div>
          <Button type="button" size="sm" onClick={() => setShowCreate((s) => !s)}>
            <Plus className="h-3.5 w-3.5" />
            {showCreate ? "Close form" : "New session"}
          </Button>
        </div>
      </div>

      {showCreate ? (
        <Card>
          <CardHeader>
            <CardTitle>Record new coding session</CardTitle>
            <CardDescription>
              Creates a metadata row in PostgreSQL linked to a registered project agent.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleCreateSession} className="space-y-3">
              {createError ? <ErrorBanner error={createError} title="Could not create session" /> : null}
              <div className="grid gap-3 sm:grid-cols-3">
                <div className="space-y-1.5 sm:col-span-2">
                  <Label htmlFor="task_title">Task title</Label>
                  <Input
                    id="task_title"
                    required
                    minLength={3}
                    placeholder="Fix PostgreSQL connection pool shutdown leak"
                    value={taskTitle}
                    onChange={(e) => setTaskTitle(e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="memory_mode">Memory mode</Label>
                  <Select
                    id="memory_mode"
                    value={memoryMode}
                    onChange={(e) => setMemoryMode(e.target.value as MemoryMode)}
                  >
                    <option value="on">on</option>
                    <option value="off">off</option>
                  </Select>
                </div>
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="agent_id">Agent (optional)</Label>
                  <Select id="agent_id" value={agentId} onChange={(e) => setAgentId(e.target.value)}>
                    <option value="">Unassigned</option>
                    {(agentsQuery.data?.items ?? []).map((ag) => (
                      <option key={ag.id} value={ag.id}>
                        {ag.display_name} ({ag.provider})
                      </option>
                    ))}
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="task_description">Task description</Label>
                  <Textarea
                    id="task_description"
                    className="min-h-[38px]"
                    placeholder="Context and acceptance criteria..."
                    value={taskDescription}
                    onChange={(e) => setTaskDescription(e.target.value)}
                  />
                </div>
              </div>
              <div className="flex justify-end gap-2">
                <Button type="button" variant="outline" size="sm" onClick={() => setShowCreate(false)}>
                  Cancel
                </Button>
                <Button type="submit" size="sm" disabled={submitting}>
                  {submitting ? "Creating..." : "Create session"}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      ) : null}

      {sessionsQuery.isLoading ? (
        <TableSkeleton rows={5} />
      ) : sessionsQuery.isError ? (
        <ErrorBanner
          error={sessionsQuery.error}
          title="Unable to fetch sessions"
          onRetry={() => sessionsQuery.refetch()}
        />
      ) : (sessionsQuery.data?.items.length ?? 0) === 0 ? (
        <EmptyState
          icon={Waveform}
          title="No sessions match this filter"
          description="Record a session here or start one from an MCP-connected coding agent."
        />
      ) : (
        <Card>
          <CardContent className="p-0">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Task</TableHead>
                  <TableHead>Agent</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Briefing</TableHead>
                  <TableHead>Mode</TableHead>
                  <TableHead>Started</TableHead>
                  <TableHead>Ended</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {sessionsQuery.data?.items.map((sess) => (
                  <TableRow key={sess.id}>
                    <TableCell className="max-w-[260px]">
                      <Link
                        href={`/projects/${projectId}/sessions/${sess.id}`}
                        className="font-medium hover:underline"
                      >
                        {sess.task_title}
                      </Link>
                      <p className="font-mono text-[11px] text-muted-foreground">
                        {shortId(sess.id)}
                      </p>
                    </TableCell>
                    <TableCell className="text-xs text-muted-foreground">
                      {sess.agent_id ? agentMap.get(sess.agent_id) ?? shortId(sess.agent_id) : "—"}
                    </TableCell>
                    <TableCell>
                      <StatusBadge value={sess.status} />
                    </TableCell>
                    <TableCell>
                      <StatusBadge value={sess.briefing_status} />
                    </TableCell>
                    <TableCell>
                      <StatusBadge value={sess.memory_mode} />
                    </TableCell>
                    <TableCell className="font-mono text-xs text-muted-foreground">
                      {formatTimestamp(sess.started_at)}
                    </TableCell>
                    <TableCell className="font-mono text-xs text-muted-foreground">
                      {formatTimestamp(sess.ended_at)}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
