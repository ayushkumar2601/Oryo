"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { GitCompareArrows } from "lucide-react";

import { EmptyState } from "@/components/empty-state";
import { ErrorBanner } from "@/components/error-banner";
import { TableSkeleton } from "@/components/loading-skeleton";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { handoffsApi, sessionsApi } from "@/lib/api/endpoints";
import { formatTimestamp, shortId } from "@/lib/utils";

export function HandoffsClient({ projectId }: { projectId: string }) {
  const handoffsQuery = useQuery({
    queryKey: ["project", projectId, "handoffs"],
    queryFn: ({ signal }) => handoffsApi.list(projectId, { limit: 50, offset: 0 }, signal),
  });
  const sessionsQuery = useQuery({
    queryKey: ["project", projectId, "sessions"],
    queryFn: ({ signal }) => sessionsApi.list(projectId, { limit: 100, offset: 0 }, signal),
  });

  const sessionMap = new Map(
    (sessionsQuery.data?.items ?? []).map((s) => [s.id, s])
  );

  return (
    <div className="space-y-5">
      <div className="border-b border-border pb-4">
        <h1 className="text-xl font-semibold tracking-tight">Handoffs</h1>
        <p className="mt-0.5 text-xs text-muted-foreground">
          Canonical DONE / NEXT / BROKEN handoff records persisted across agent sessions.
        </p>
      </div>

      {handoffsQuery.isLoading ? (
        <TableSkeleton rows={4} />
      ) : handoffsQuery.isError ? (
        <ErrorBanner
          error={handoffsQuery.error}
          title="Unable to load handoffs"
          onRetry={() => handoffsQuery.refetch()}
        />
      ) : (handoffsQuery.data?.items.length ?? 0) === 0 ? (
        <EmptyState
          icon={GitCompareArrows}
          title="No canonical handoffs recorded"
          description="Handoffs appear once a coding agent calls memora_finish_session or a developer records one on a session detail page."
        />
      ) : (
        <div className="space-y-4">
          {handoffsQuery.data?.items.map((handoff) => {
            const linkedSession = sessionMap.get(handoff.session_id);
            return (
              <Card key={handoff.id}>
                <CardHeader className="flex-row items-center justify-between gap-2">
                  <div>
                    <CardTitle className="text-sm">
                      <Link
                        href={`/projects/${projectId}/sessions/${handoff.session_id}`}
                        className="hover:underline"
                      >
                        {linkedSession?.task_title ?? `Session ${shortId(handoff.session_id)}`}
                      </Link>
                    </CardTitle>
                    <CardDescription className="font-mono text-[11px]">
                      handoff:{shortId(handoff.id)} · session:{shortId(handoff.session_id)}
                    </CardDescription>
                  </div>
                  <span className="font-mono text-xs text-muted-foreground">
                    {formatTimestamp(handoff.created_at)}
                  </span>
                </CardHeader>
                <CardContent className="grid gap-3 text-xs sm:grid-cols-3">
                  <div className="rounded border border-border bg-muted/20 p-3">
                    <p className="mb-1.5 font-semibold text-emerald-700 dark:text-emerald-300">
                      DONE ({handoff.done.length})
                    </p>
                    <ul className="space-y-1 text-foreground">
                      {handoff.done.length > 0 ? (
                        handoff.done.map((item, idx) => <li key={idx}>• {item}</li>)
                      ) : (
                        <li className="text-muted-foreground">None</li>
                      )}
                    </ul>
                  </div>

                  <div className="rounded border border-border bg-muted/20 p-3">
                    <p className="mb-1.5 font-semibold text-blue-700 dark:text-blue-300">
                      NEXT ({handoff.next.length})
                    </p>
                    <ul className="space-y-1 text-foreground">
                      {handoff.next.length > 0 ? (
                        handoff.next.map((item, idx) => <li key={idx}>• {item}</li>)
                      ) : (
                        <li className="text-muted-foreground">None</li>
                      )}
                    </ul>
                  </div>

                  <div className="rounded border border-border bg-muted/20 p-3">
                    <p className="mb-1.5 font-semibold text-rose-700 dark:text-rose-300">
                      BROKEN ({handoff.broken.length})
                    </p>
                    <ul className="space-y-1 text-foreground">
                      {handoff.broken.length > 0 ? (
                        handoff.broken.map((item, idx) => <li key={idx}>• {item}</li>)
                      ) : (
                        <li className="text-muted-foreground">None</li>
                      )}
                    </ul>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
