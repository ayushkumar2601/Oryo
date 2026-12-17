"use client";

import * as React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  ChartBar,
  Cube,
  GitDiff,
  Plus,
  Stack,
  TerminalWindow,
  Waveform,
} from "@phosphor-icons/react";

import { EmptyState } from "@/components/empty-state";
import { ErrorBanner } from "@/components/error-banner";
import { TableSkeleton } from "@/components/loading-skeleton";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useProjectsList } from "@/hooks/use-active-project";
import {
  agentsApi,
  evaluationsApi,
  handoffsApi,
  projectsApi,
  sessionsApi,
} from "@/lib/api/endpoints";
import { formatTimestamp, shortId } from "@/lib/utils";

export function OverviewClient() {
  const projectsQuery = useProjectsList();
  const projects = React.useMemo(() => projectsQuery.data?.items ?? [], [projectsQuery.data]);
  const [selectedProjectId, setSelectedProjectId] = React.useState<string>("");

  const activeProject = projects.find((p) => p.id === selectedProjectId) ?? projects[0] ?? null;
  const projectId = activeProject?.id ?? "";

  const agentsQuery = useQuery({
    queryKey: ["project", projectId, "agents"],
    queryFn: ({ signal }) => agentsApi.list(projectId, { limit: 10, offset: 0 }, signal),
    enabled: Boolean(projectId),
  });

  const sessionsQuery = useQuery({
    queryKey: ["project", projectId, "sessions"],
    queryFn: ({ signal }) => sessionsApi.list(projectId, { limit: 8, offset: 0 }, signal),
    enabled: Boolean(projectId),
  });

  const handoffsQuery = useQuery({
    queryKey: ["project", projectId, "handoffs"],
    queryFn: ({ signal }) => handoffsApi.list(projectId, { limit: 5, offset: 0 }, signal),
    enabled: Boolean(projectId),
  });

  const evaluationsQuery = useQuery({
    queryKey: ["project", projectId, "evaluations"],
    queryFn: ({ signal }) => evaluationsApi.list(projectId, { limit: 10, offset: 0 }, signal),
    enabled: Boolean(projectId),
  });

  const eventsQuery = useQuery({
    queryKey: ["project", projectId, "audit-events"],
    queryFn: ({ signal }) => projectsApi.auditEvents(projectId, { limit: 10, offset: 0 }, signal),
    enabled: Boolean(projectId),
  });

  if (projectsQuery.isLoading) {
    return <TableSkeleton rows={6} />;
  }

  if (projectsQuery.isError) {
    return (
      <ErrorBanner
        error={projectsQuery.error}
        title="Unable to load accessible projects"
        onRetry={() => projectsQuery.refetch()}
      />
    );
  }

  if (projects.length === 0) {
    return (
      <EmptyState
        icon={Cube}
        title="No projects configured"
        description="Create a project mapped 1:1 to a shared Geniffy memory space so coding agents can track briefings, attempts, and handoffs."
        action={
          <Button asChild>
            <Link href="/projects/new">
              <Plus className="h-4 w-4" />
              New project
            </Link>
          </Button>
        }
      />
    );
  }

  const latestHandoff = handoffsQuery.data?.items[0] ?? null;
  const recentSessions = sessionsQuery.data?.items ?? [];
  const auditEvents = eventsQuery.data?.items ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 border-b border-border pb-5 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-[-0.025em]">Workspace overview</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Backend-verified telemetry across accessible Oryo projects and shared Geniffy spaces.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="w-56">
            <Select
              aria-label="Inspect project overview"
              value={projectId}
              onChange={(e) => setSelectedProjectId(e.target.value)}
            >
              {projects.map((proj) => (
                <option key={proj.id} value={proj.id}>
                  {proj.name}
                </option>
              ))}
            </Select>
          </div>
          <Button asChild size="sm" variant="secondary">
            <Link href={`/projects/${projectId}/memory`}>
              <Stack className="h-3.5 w-3.5" />
              Explore memory
            </Link>
          </Button>
          <Button asChild size="sm">
            <Link href="/projects/new">
              <Plus className="h-3.5 w-3.5" />
              New project
            </Link>
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
        <Card className="transition-colors hover:border-border-strong">
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Accessible projects</p>
            <p className="mt-1.5 font-mono text-2xl font-semibold tracking-tight">
              {projectsQuery.data?.total ?? 0}
            </p>
          </CardContent>
        </Card>
        <Card className="transition-colors hover:border-border-strong">
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Registered agents</p>
            <p className="mt-1.5 font-mono text-2xl font-semibold tracking-tight">
              {agentsQuery.data?.total ?? 0}
            </p>
          </CardContent>
        </Card>
        <Card className="transition-colors hover:border-border-strong">
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Recorded sessions</p>
            <p className="mt-1.5 font-mono text-2xl font-semibold tracking-tight">
              {sessionsQuery.data?.total ?? 0}
            </p>
          </CardContent>
        </Card>
        <Card className="transition-colors hover:border-border-strong">
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Canonical handoffs</p>
            <p className="mt-1.5 font-mono text-2xl font-semibold tracking-tight">
              {handoffsQuery.data?.total ?? 0}
            </p>
          </CardContent>
        </Card>
        <Card className="transition-colors hover:border-border-strong">
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Evaluation runs</p>
            <p className="mt-1.5 font-mono text-2xl font-semibold tracking-tight">
              {evaluationsQuery.data?.total ?? 0}
            </p>
          </CardContent>
        </Card>
      </div>

      {activeProject ? (
        <Card className="bg-surface-2/60">
          <CardContent className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="space-y-1">
              <div className="flex flex-wrap items-center gap-2.5">
                <span className="inline-flex h-6 w-6 items-center justify-center rounded-md border border-[#9cc2e5]/60 bg-[#9cc2e5]/20 text-[#1d4f80] dark:border-[#9cc2e5]/40 dark:bg-[#9cc2e5]/15 dark:text-[#9cc2e5]">
                  <Cube className="h-3.5 w-3.5" weight="duotone" />
                </span>
                <Link
                  href={`/projects/${activeProject.id}`}
                  className="text-base font-medium tracking-tight hover:underline"
                >
                  {activeProject.name}
                </Link>
                <span className="rounded-full border border-border bg-card px-2.5 py-0.5 font-mono text-[11px] text-muted-foreground">
                  space: {activeProject.geniffy_space_name}
                </span>
              </div>
              <p className="text-xs text-muted-foreground">
                {activeProject.description || "No project description recorded."}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Button asChild size="sm" variant="secondary">
                <Link href={`/projects/${activeProject.id}/sessions`}>
                  <Waveform className="h-3.5 w-3.5" />
                  Sessions
                </Link>
              </Button>
              <Button asChild size="sm" variant="secondary">
                <Link href={`/projects/${activeProject.id}/agents`}>
                  <TerminalWindow className="h-3.5 w-3.5" />
                  Agents
                </Link>
              </Button>
              <Button asChild size="sm" variant="secondary">
                <Link href={`/projects/${activeProject.id}/evaluations`}>
                  <ChartBar className="h-3.5 w-3.5" />
                  Evaluations
                </Link>
              </Button>
            </div>
          </CardContent>
        </Card>
      ) : null}

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader className="flex-row items-center justify-between">
            <div>
              <CardTitle>Recent sessions</CardTitle>
              <CardDescription>Latest metadata records in PostgreSQL</CardDescription>
            </div>
            <Button asChild variant="ghost" size="sm">
              <Link href={`/projects/${projectId}/sessions`}>View all</Link>
            </Button>
          </CardHeader>
          <CardContent className="p-0">
            {sessionsQuery.isLoading ? (
              <div className="p-4">
                <TableSkeleton rows={3} />
              </div>
            ) : recentSessions.length === 0 ? (
              <div className="p-4 text-xs text-muted-foreground">
                No coding sessions recorded for this project yet.
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Task</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Mode</TableHead>
                    <TableHead>Started</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {recentSessions.map((sess) => (
                    <TableRow key={sess.id}>
                      <TableCell className="max-w-[220px] truncate font-medium">
                        <Link
                          href={`/projects/${projectId}/sessions/${sess.id}`}
                          className="hover:underline"
                        >
                          {sess.task_title}
                        </Link>
                      </TableCell>
                      <TableCell>
                        <StatusBadge value={sess.status} />
                      </TableCell>
                      <TableCell className="font-mono text-xs">{sess.memory_mode}</TableCell>
                      <TableCell className="font-mono text-xs text-muted-foreground">
                        {formatTimestamp(sess.started_at)}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex-row items-center justify-between">
            <div>
              <CardTitle>Latest canonical handoff</CardTitle>
              <CardDescription>Structured DONE / NEXT / BROKEN state</CardDescription>
            </div>
            <Button asChild variant="ghost" size="sm">
              <Link href={`/projects/${projectId}/handoffs`}>All handoffs</Link>
            </Button>
          </CardHeader>
          <CardContent className="space-y-3">
            {handoffsQuery.isLoading ? (
              <TableSkeleton rows={3} />
            ) : !latestHandoff ? (
              <EmptyState
                icon={GitDiff}
                title="No handoffs recorded"
                description="Finish a coding session with DONE, NEXT, and BROKEN notes to hand off work to the next agent."
              />
            ) : (
              <div className="space-y-3 text-xs">
                <div className="flex items-center justify-between font-mono text-muted-foreground">
                  <span>session:{shortId(latestHandoff.session_id)}</span>
                  <span>{formatTimestamp(latestHandoff.created_at)}</span>
                </div>
                <div className="grid gap-2.5 sm:grid-cols-3">
                  <div className="rounded-lg border border-border bg-surface-2 p-3">
                    <p className="mb-1.5 font-medium text-[#27a644] dark:text-[#4ade80]">Done</p>
                    <ul className="space-y-1 text-muted-foreground">
                      {latestHandoff.done.length > 0 ? (
                        latestHandoff.done.map((item, i) => <li key={i}>• {item}</li>)
                      ) : (
                        <li>None</li>
                      )}
                    </ul>
                  </div>
                  <div className="rounded-lg border border-border bg-surface-2 p-3">
                    <p className="mb-1.5 font-medium text-[#255d94] dark:text-[#9cc2e5]">Next</p>
                    <ul className="space-y-1 text-muted-foreground">
                      {latestHandoff.next.length > 0 ? (
                        latestHandoff.next.map((item, i) => <li key={i}>• {item}</li>)
                      ) : (
                        <li>None</li>
                      )}
                    </ul>
                  </div>
                  <div className="rounded-lg border border-border bg-surface-2 p-3">
                    <p className="mb-1.5 font-medium text-rose-600 dark:text-rose-400">Broken</p>
                    <ul className="space-y-1 text-muted-foreground">
                      {latestHandoff.broken.length > 0 ? (
                        latestHandoff.broken.map((item, i) => <li key={i}>• {item}</li>)
                      ) : (
                        <li>None</li>
                      )}
                    </ul>
                  </div>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Recent project audit activity</CardTitle>
          <CardDescription>
            Sanitized audit events persisted in PostgreSQL (`GET /api/projects/{projectId}/audit-events`)
          </CardDescription>
        </CardHeader>
        <CardContent className="p-0">
          {eventsQuery.isError ? (
            <div className="p-4">
              <ErrorBanner error={eventsQuery.error} title="Could not load project events" />
            </div>
          ) : auditEvents.length === 0 ? (
            <div className="p-4 text-xs text-muted-foreground">No project events recorded yet.</div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Event</TableHead>
                  <TableHead>Actor</TableHead>
                  <TableHead>Metadata</TableHead>
                  <TableHead>Timestamp</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {auditEvents.map((ev) => (
                  <TableRow key={ev.id}>
                    <TableCell className="font-mono text-xs">{ev.event_type}</TableCell>
                    <TableCell className="text-xs text-muted-foreground">{ev.actor_label}</TableCell>
                    <TableCell className="max-w-xs truncate font-mono text-[11px] text-muted-foreground">
                      {JSON.stringify(ev.event_metadata)}
                    </TableCell>
                    <TableCell className="font-mono text-xs text-muted-foreground">
                      {formatTimestamp(ev.created_at)}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
