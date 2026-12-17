"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  ChartBar,
  GitDiff,
  SlidersHorizontal,
  Stack,
  TerminalWindow,
  UsersThree,
  Waveform,
} from "@phosphor-icons/react";

import { ErrorBanner } from "@/components/error-banner";
import { TableSkeleton } from "@/components/loading-skeleton";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  agentsApi,
  authApi,
  evaluationsApi,
  handoffsApi,
  membersApi,
  projectsApi,
  sessionsApi,
} from "@/lib/api/endpoints";
import { formatTimestamp } from "@/lib/utils";

export function ProjectDetailClient({ projectId }: { projectId: string }) {
  const meQuery = useQuery({
    queryKey: ["auth", "me"],
    queryFn: ({ signal }) => authApi.me(signal),
  });
  const projectQuery = useQuery({
    queryKey: ["project", projectId],
    queryFn: ({ signal }) => projectsApi.get(projectId, signal),
  });
  const agentsQuery = useQuery({
    queryKey: ["project", projectId, "agents"],
    queryFn: ({ signal }) => agentsApi.list(projectId, { limit: 10, offset: 0 }, signal),
  });
  const sessionsQuery = useQuery({
    queryKey: ["project", projectId, "sessions"],
    queryFn: ({ signal }) => sessionsApi.list(projectId, { limit: 10, offset: 0 }, signal),
  });
  const handoffsQuery = useQuery({
    queryKey: ["project", projectId, "handoffs"],
    queryFn: ({ signal }) => handoffsApi.list(projectId, { limit: 10, offset: 0 }, signal),
  });
  const membersQuery = useQuery({
    queryKey: ["project", projectId, "members"],
    queryFn: ({ signal }) => membersApi.list(projectId, { limit: 10, offset: 0 }, signal),
  });
  const evaluationsQuery = useQuery({
    queryKey: ["project", projectId, "evaluations"],
    queryFn: ({ signal }) => evaluationsApi.list(projectId, { limit: 10, offset: 0 }, signal),
  });

  if (projectQuery.isLoading) {
    return <TableSkeleton rows={5} />;
  }
  if (projectQuery.isError || !projectQuery.data) {
    return (
      <ErrorBanner
        error={projectQuery.error}
        title="Unable to load project"
        onRetry={() => projectQuery.refetch()}
      />
    );
  }

  const project = projectQuery.data;
  const isOwner = meQuery.data?.id === project.owner_id;

  const destinations = [
    {
      href: `/projects/${projectId}/memory`,
      label: "Memory Explorer",
      desc: "Briefings, context search, and corrections",
      icon: Stack,
    },
    {
      href: `/projects/${projectId}/sessions`,
      label: "Sessions",
      desc: `${sessionsQuery.data?.total ?? 0} recorded sessions & attempts`,
      icon: Waveform,
    },
    {
      href: `/projects/${projectId}/handoffs`,
      label: "Handoffs",
      desc: `${handoffsQuery.data?.total ?? 0} canonical DONE/NEXT/BROKEN records`,
      icon: GitDiff,
    },
    {
      href: `/projects/${projectId}/agents`,
      label: "Agents",
      desc: `${agentsQuery.data?.total ?? 0} registered Codex/Claude Code agents`,
      icon: TerminalWindow,
    },
    {
      href: `/projects/${projectId}/evaluations`,
      label: "Evaluations",
      desc: `${evaluationsQuery.data?.total ?? 0} observed memory-on/off runs`,
      icon: ChartBar,
    },
    {
      href: `/projects/${projectId}/team`,
      label: "Team",
      desc: `${membersQuery.data?.total ?? 0} teammates & scoped key status`,
      icon: UsersThree,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 border-b border-border pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-xl font-semibold tracking-tight">{project.name}</h1>
            <span className="rounded border border-border bg-muted px-2 py-0.5 font-mono text-xs text-muted-foreground">
              {project.slug}
            </span>
            <span className="rounded border border-blue-500/30 bg-blue-500/10 px-2 py-0.5 font-mono text-xs text-blue-700 dark:text-blue-300">
              {isOwner ? "owner" : "member"}
            </span>
          </div>
          <p className="mt-1 text-xs text-muted-foreground">
            {project.description || "No description provided."}
          </p>
        </div>

        <Button asChild variant="outline" size="sm">
          <Link href={`/projects/${projectId}/settings`}>
            <SlidersHorizontal className="h-3.5 w-3.5" />
            Settings
          </Link>
        </Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Binding & isolation metadata</CardTitle>
          <CardDescription>
            Server-side Geniffy project binding (never accepts client space overrides)
          </CardDescription>
        </CardHeader>
        <CardContent className="grid gap-4 text-xs sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <p className="text-muted-foreground">Geniffy space</p>
            <p className="mt-1 font-mono font-medium">{project.geniffy_space_name}</p>
          </div>
          <div>
            <p className="text-muted-foreground">Default branch</p>
            <p className="mt-1 font-mono font-medium">{project.default_branch}</p>
          </div>
          <div>
            <p className="text-muted-foreground">Stack</p>
            <p className="mt-1 font-medium">{project.stack || "—"}</p>
          </div>
          <div>
            <p className="text-muted-foreground">Updated</p>
            <p className="mt-1 font-mono">{formatTimestamp(project.updated_at)}</p>
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {destinations.map((dest) => {
          const Icon = dest.icon;
          return (
            <Link
              key={dest.href}
              href={dest.href}
              className="group rounded-md border border-border bg-card p-4 transition-colors hover:border-foreground/30 hover:bg-muted/30"
            >
              <div className="flex items-center gap-2 font-medium">
                <Icon className="h-4 w-4 text-accent" />
                <span className="text-sm">{dest.label}</span>
              </div>
              <p className="mt-1.5 text-xs text-muted-foreground">{dest.desc}</p>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
