"use client";

import * as React from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Plus } from "@phosphor-icons/react";

import { EmptyState } from "@/components/empty-state";
import { ErrorBanner } from "@/components/error-banner";
import { TableSkeleton } from "@/components/loading-skeleton";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { ApiError } from "@/lib/api/client";
import { agentsApi, projectsApi, sessionsApi } from "@/lib/api/endpoints";
import { formatTimestamp } from "@/lib/utils";
import { useToast } from "@/providers/toast-provider";
import type { AttemptOutcome, SessionStatus } from "@/types/api";

function parseLineList(raw: string): string[] {
  return raw
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
}

export function SessionDetailClient({
  projectId,
  sessionId,
}: {
  projectId: string;
  sessionId: string;
}) {
  const queryClient = useQueryClient();
  const { notify } = useToast();

  const [approach, setApproach] = React.useState("");
  const [reason, setReason] = React.useState("");
  const [outcome, setOutcome] = React.useState<AttemptOutcome>("failed");
  const [evidence, setEvidence] = React.useState("");
  const [attemptError, setAttemptError] = React.useState<unknown>(null);
  const [submittingAttempt, setSubmittingAttempt] = React.useState(false);

  const [doneText, setDoneText] = React.useState("");
  const [nextText, setNextText] = React.useState("");
  const [brokenText, setBrokenText] = React.useState("");
  const [handoffError, setHandoffError] = React.useState<unknown>(null);
  const [submittingHandoff, setSubmittingHandoff] = React.useState(false);

  const projectQuery = useQuery({
    queryKey: ["project", projectId],
    queryFn: ({ signal }) => projectsApi.get(projectId, signal),
  });

  const sessionQuery = useQuery({
    queryKey: ["session", sessionId],
    queryFn: ({ signal }) => sessionsApi.get(sessionId, signal),
  });

  const attemptsQuery = useQuery({
    queryKey: ["session", sessionId, "attempts"],
    queryFn: ({ signal }) => sessionsApi.listAttempts(sessionId, { limit: 100, offset: 0 }, signal),
  });

  const agentsQuery = useQuery({
    queryKey: ["project", projectId, "agents"],
    queryFn: ({ signal }) => agentsApi.list(projectId, { limit: 50, offset: 0 }, signal),
  });

  const handoffQuery = useQuery({
    queryKey: ["session", sessionId, "handoff"],
    queryFn: async ({ signal }) => {
      try {
        return await sessionsApi.getSessionHandoff(sessionId, signal);
      } catch (err) {
        if (err instanceof ApiError && err.status === 404) {
          return null;
        }
        throw err;
      }
    },
  });

  async function handleStatusChange(nextStatus: SessionStatus) {
    try {
      await sessionsApi.update(sessionId, { status: nextStatus });
      await queryClient.invalidateQueries({ queryKey: ["session", sessionId] });
      await queryClient.invalidateQueries({ queryKey: ["project", projectId, "sessions"] });
      notify({ title: `Session marked ${nextStatus}`, variant: "success" });
    } catch (err) {
      notify({
        title: "Update failed",
        description: err instanceof Error ? err.message : "Could not update session",
        variant: "error",
      });
    }
  }

  async function handleAddAttempt(e: React.FormEvent) {
    e.preventDefault();
    setAttemptError(null);
    setSubmittingAttempt(true);
    try {
      await sessionsApi.createAttempt(sessionId, {
        approach: approach.trim(),
        reason: reason.trim(),
        outcome,
        evidence: evidence.trim(),
      });
      setApproach("");
      setReason("");
      setEvidence("");
      await queryClient.invalidateQueries({ queryKey: ["session", sessionId, "attempts"] });
      notify({ title: "Attempt recorded", variant: "success" });
    } catch (err) {
      setAttemptError(err);
    } finally {
      setSubmittingAttempt(false);
    }
  }

  async function handleCreateHandoff(e: React.FormEvent) {
    e.preventDefault();
    setHandoffError(null);
    setSubmittingHandoff(true);
    try {
      await sessionsApi.createHandoff(sessionId, {
        done: parseLineList(doneText),
        next: parseLineList(nextText),
        broken: parseLineList(brokenText),
      });
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["session", sessionId, "handoff"] }),
        queryClient.invalidateQueries({ queryKey: ["session", sessionId] }),
        queryClient.invalidateQueries({ queryKey: ["project", projectId, "handoffs"] }),
      ]);
      notify({ title: "Canonical handoff saved", variant: "success" });
    } catch (err) {
      setHandoffError(err);
    } finally {
      setSubmittingHandoff(false);
    }
  }

  if (sessionQuery.isLoading) {
    return <TableSkeleton rows={5} />;
  }
  if (sessionQuery.isError || !sessionQuery.data) {
    return (
      <ErrorBanner
        error={sessionQuery.error}
        title="Unable to load session"
        onRetry={() => sessionQuery.refetch()}
      />
    );
  }

  const sess = sessionQuery.data;
  const agent = (agentsQuery.data?.items ?? []).find((a) => a.id === sess.agent_id) ?? null;
  const attempts = attemptsQuery.data?.items ?? [];
  const handoff = handoffQuery.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 border-b border-border pb-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <Link
            href={`/projects/${projectId}/sessions`}
            className="mb-2 inline-flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to sessions
          </Link>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-xl font-semibold tracking-tight">{sess.task_title}</h1>
            <StatusBadge value={sess.status} />
            <StatusBadge value={sess.memory_mode} />
          </div>
          {sess.task_description ? (
            <p className="mt-1 text-xs text-muted-foreground">{sess.task_description}</p>
          ) : null}
        </div>

        <div className="w-44">
          <Label htmlFor="session-status-select" className="mb-1 block text-muted-foreground">
            Session status
          </Label>
          <Select
            id="session-status-select"
            value={sess.status}
            onChange={(e) => handleStatusChange(e.target.value as SessionStatus)}
          >
            <option value="active">active</option>
            <option value="completed">completed</option>
            <option value="failed">failed</option>
            <option value="abandoned">abandoned</option>
          </Select>
        </div>
      </div>

      <Card>
        <CardContent className="grid gap-4 p-4 text-xs sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <p className="text-muted-foreground">Agent</p>
            <p className="mt-1 font-medium">
              {agent ? `${agent.display_name} (${agent.provider})` : "Unassigned"}
            </p>
          </div>
          <div>
            <p className="text-muted-foreground">Briefing</p>
            <p className="mt-1">
              <StatusBadge value={sess.briefing_status} />
            </p>
          </div>
          <div>
            <p className="text-muted-foreground">Geniffy space</p>
            <p className="mt-1 font-mono">{projectQuery.data?.geniffy_space_name ?? "—"}</p>
          </div>
          <div>
            <p className="text-muted-foreground">Started / Ended</p>
            <p className="mt-1 font-mono">
              {formatTimestamp(sess.started_at)} / {formatTimestamp(sess.ended_at)}
            </p>
          </div>
        </CardContent>
      </Card>

      {sess.summary ? (
        <Card>
          <CardHeader>
            <CardTitle>Session summary</CardTitle>
          </CardHeader>
          <CardContent className="text-sm text-foreground whitespace-pre-wrap">{sess.summary}</CardContent>
        </Card>
      ) : null}

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Engineering attempts ({attempts.length})</CardTitle>
            <CardDescription>
              Verified fixes, failed approaches, and evidence captured in this session.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {attempts.length === 0 ? (
              <EmptyState
                icon={Plus}
                title="No attempts recorded yet"
                description="Log attempted approaches with reasons and observed outcomes below."
              />
            ) : (
              <div className="space-y-3">
                {attempts.map((att) => (
                  <div key={att.id} className="rounded-md border border-border bg-muted/20 p-3 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-medium text-foreground">{att.approach}</span>
                      <StatusBadge value={att.outcome} />
                    </div>
                    <p className="mt-1.5 text-muted-foreground">Reason: {att.reason}</p>
                    {att.evidence ? (
                      <p className="mt-1 font-mono text-[11px] text-muted-foreground">
                        Evidence: {att.evidence}
                      </p>
                    ) : null}
                  </div>
                ))}
              </div>
            )}

            <form onSubmit={handleAddAttempt} className="space-y-3 border-t border-border pt-4">
              <p className="text-xs font-semibold">Record attempt</p>
              {attemptError ? <ErrorBanner error={attemptError} title="Failed to save attempt" /> : null}
              <div className="grid gap-3 sm:grid-cols-3">
                <div className="space-y-1 sm:col-span-2">
                  <Label htmlFor="att-approach">Approach</Label>
                  <Input
                    id="att-approach"
                    required
                    minLength={4}
                    placeholder="Increase SQLAlchemy pool_size without closing on FastAPI shutdown"
                    value={approach}
                    onChange={(e) => setApproach(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="att-outcome">Outcome</Label>
                  <Select
                    id="att-outcome"
                    value={outcome}
                    onChange={(e) => setOutcome(e.target.value as AttemptOutcome)}
                  >
                    <option value="failed">failed</option>
                    <option value="succeeded">succeeded</option>
                    <option value="inconclusive">inconclusive</option>
                  </Select>
                </div>
              </div>
              <div className="space-y-1">
                <Label htmlFor="att-reason">Reason</Label>
                <Input
                  id="att-reason"
                  required
                  minLength={4}
                  placeholder="Connections remained checked out after test teardown"
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                />
              </div>
              <div className="space-y-1">
                <Label htmlFor="att-evidence">Evidence (optional)</Label>
                <Input
                  id="att-evidence"
                  placeholder="pytest demo/synthetic_pool_app/test_pool_lifecycle.py output"
                  value={evidence}
                  onChange={(e) => setEvidence(e.target.value)}
                />
              </div>
              <Button type="submit" size="sm" disabled={submittingAttempt}>
                {submittingAttempt ? "Saving..." : "Record attempt"}
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Canonical DONE / NEXT / BROKEN handoff</CardTitle>
            <CardDescription>
              One immutable canonical handoff per completed session for downstream agents.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {handoffQuery.isError ? (
              <ErrorBanner error={handoffQuery.error} title="Unable to load handoff" />
            ) : handoff ? (
              <div className="space-y-3 text-xs">
                <p className="font-mono text-muted-foreground">
                  Recorded {formatTimestamp(handoff.created_at)}
                </p>
                <div className="rounded border border-border bg-muted/30 p-3">
                  <p className="mb-1 font-semibold text-emerald-700 dark:text-emerald-300">DONE</p>
                  <ul className="space-y-1 text-foreground">
                    {handoff.done.length > 0 ? (
                      handoff.done.map((item, i) => <li key={i}>• {item}</li>)
                    ) : (
                      <li className="text-muted-foreground">None</li>
                    )}
                  </ul>
                </div>
                <div className="rounded border border-border bg-muted/30 p-3">
                  <p className="mb-1 font-semibold text-blue-700 dark:text-blue-300">NEXT</p>
                  <ul className="space-y-1 text-foreground">
                    {handoff.next.length > 0 ? (
                      handoff.next.map((item, i) => <li key={i}>• {item}</li>)
                    ) : (
                      <li className="text-muted-foreground">None</li>
                    )}
                  </ul>
                </div>
                <div className="rounded border border-border bg-muted/30 p-3">
                  <p className="mb-1 font-semibold text-rose-700 dark:text-rose-300">BROKEN</p>
                  <ul className="space-y-1 text-foreground">
                    {handoff.broken.length > 0 ? (
                      handoff.broken.map((item, i) => <li key={i}>• {item}</li>)
                    ) : (
                      <li className="text-muted-foreground">None</li>
                    )}
                  </ul>
                </div>
              </div>
            ) : (
              <form onSubmit={handleCreateHandoff} className="space-y-3">
                {handoffError ? (
                  <ErrorBanner error={handoffError} title="Could not persist handoff" />
                ) : null}
                <p className="text-xs text-muted-foreground">
                  Enter one item per line. Saving a handoff automatically completes an active session.
                </p>
                <div className="space-y-1">
                  <Label htmlFor="handoff-done">DONE</Label>
                  <Textarea
                    id="handoff-done"
                    placeholder="Fixed engine disposal in FastAPI lifespan&#10;Verified 3 synthetic pool tests pass"
                    value={doneText}
                    onChange={(e) => setDoneText(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="handoff-next">NEXT</Label>
                  <Textarea
                    id="handoff-next"
                    placeholder="Run load verification on staging pool"
                    value={nextText}
                    onChange={(e) => setNextText(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="handoff-broken">BROKEN</Label>
                  <Textarea
                    id="handoff-broken"
                    placeholder="Leave blank if no blockers remain"
                    value={brokenText}
                    onChange={(e) => setBrokenText(e.target.value)}
                  />
                </div>
                <Button type="submit" size="sm" disabled={submittingHandoff}>
                  {submittingHandoff ? "Saving handoff..." : "Save canonical handoff"}
                </Button>
              </form>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
