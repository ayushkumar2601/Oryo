"use client";

import Link from "next/link";
import { FolderGit2, Plus } from "lucide-react";

import { EmptyState } from "@/components/empty-state";
import { ErrorBanner } from "@/components/error-banner";
import { TableSkeleton } from "@/components/loading-skeleton";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useProjectsList } from "@/hooks/use-active-project";
import { formatTimestamp } from "@/lib/utils";

export function ProjectsListClient() {
  const query = useProjectsList();

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 border-b border-border pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Projects</h1>
          <p className="mt-0.5 text-xs text-muted-foreground">
            Each project maps 1:1 to a dedicated Geniffy memory space.
          </p>
        </div>
        <Button asChild size="sm">
          <Link href="/projects/new">
            <Plus className="h-3.5 w-3.5" />
            New project
          </Link>
        </Button>
      </div>

      {query.isLoading ? (
        <TableSkeleton rows={5} />
      ) : query.isError ? (
        <ErrorBanner
          error={query.error}
          title="Unable to fetch projects"
          onRetry={() => query.refetch()}
        />
      ) : (query.data?.items.length ?? 0) === 0 ? (
        <EmptyState
          icon={FolderGit2}
          title="No projects found"
          description="Create a workspace to isolate Geniffy memories, agents, sessions, and evaluations per project."
          action={
            <Button asChild>
              <Link href="/projects/new">Create project</Link>
            </Button>
          }
        />
      ) : (
        <Card>
          <CardContent className="p-0">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>Slug</TableHead>
                  <TableHead>Geniffy space</TableHead>
                  <TableHead>Stack</TableHead>
                  <TableHead>Created</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {query.data?.items.map((proj) => (
                  <TableRow key={proj.id}>
                    <TableCell className="font-medium">
                      <Link href={`/projects/${proj.id}`} className="hover:underline">
                        {proj.name}
                      </Link>
                    </TableCell>
                    <TableCell className="font-mono text-xs text-muted-foreground">
                      {proj.slug}
                    </TableCell>
                    <TableCell className="font-mono text-xs">{proj.geniffy_space_name}</TableCell>
                    <TableCell className="text-xs text-muted-foreground">
                      {proj.stack || "—"}
                    </TableCell>
                    <TableCell className="font-mono text-xs text-muted-foreground">
                      {formatTimestamp(proj.created_at)}
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="flex justify-end gap-2">
                        <Button asChild variant="outline" size="sm">
                          <Link href={`/projects/${proj.id}/memory`}>Memory</Link>
                        </Button>
                        <Button asChild variant="ghost" size="sm">
                          <Link href={`/projects/${proj.id}`}>Open</Link>
                        </Button>
                      </div>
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
