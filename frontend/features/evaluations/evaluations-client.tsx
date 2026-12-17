"use client";

import * as React from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ChartBar, Plus } from "@phosphor-icons/react";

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
import { evaluationsApi } from "@/lib/api/endpoints";
import { formatDurationSeconds, formatTimestamp } from "@/lib/utils";
import { useToast } from "@/providers/toast-provider";
import type { AgentProvider, AttemptOutcome, EvaluationResponse, MemoryMode } from "@/types/api";

interface TaskComparisonRow {
  taskLabel: string;
  offRun?: EvaluationResponse;
  onRun?: EvaluationResponse;
}

function buildPairedComparisons(runs: EvaluationResponse[]): TaskComparisonRow[] {
  const byTask = new Map<string, TaskComparisonRow>();
  for (const run of runs) {
    const existing = byTask.get(run.task_label) ?? { taskLabel: run.task_label };
    if (run.memory_mode === "off" && !existing.offRun) {
      existing.offRun = run;
    }
    if (run.memory_mode === "on" && !existing.onRun) {
      existing.onRun = run;
    }
    byTask.set(run.task_label, existing);
  }
  return Array.from(byTask.values());
}

export function EvaluationsClient({ projectId }: { projectId: string }) {
  const queryClient = useQueryClient();
  const { notify } = useToast();

  const [modeFilter, setModeFilter] = React.useState<MemoryMode | "">("");
  const [showForm, setShowForm] = React.useState(false);

  const [taskLabel, setTaskLabel] = React.useState("");
  const [memoryMode, setMemoryMode] = React.useState<MemoryMode>("on");
  const [agentProvider, setAgentProvider] = React.useState<AgentProvider>("CLAUDE_CODE");
  const [outcome, setOutcome] = React.useState<AttemptOutcome>("succeeded");
  const [memoryRetrieved, setMemoryRetrieved] = React.useState<string>("true");
  const [elapsedSeconds, setElapsedSeconds] = React.useState("");
  const [stepsCount, setStepsCount] = React.useState("");
  const [failedAttemptsCount, setFailedAttemptsCount] = React.useState("");
  const [tokenCount, setTokenCount] = React.useState("");
  const [repoRev, setRepoRev] = React.useState("");
  const [methodologyNotes, setMethodologyNotes] = React.useState("");
  const [formError, setFormError] = React.useState<unknown>(null);
  const [submitting, setSubmitting] = React.useState(false);

  const evaluationsQuery = useQuery({
    queryKey: ["project", projectId, "evaluations", modeFilter],
    queryFn: ({ signal }) =>
      evaluationsApi.list(
        projectId,
        { memory_mode: modeFilter || undefined, limit: 100, offset: 0 },
        signal
      ),
  });

  async function handleRecord(e: React.FormEvent) {
    e.preventDefault();
    setFormError(null);
    setSubmitting(true);
    try {
      await evaluationsApi.create(projectId, {
        task_label: taskLabel.trim(),
        memory_mode: memoryMode,
        agent_provider: agentProvider,
        outcome,
        memory_retrieved:
          memoryRetrieved === "" ? null : memoryRetrieved === "true",
        elapsed_seconds: elapsedSeconds ? Number(elapsedSeconds) : null,
        steps_count: stepsCount ? Number(stepsCount) : null,
        failed_attempts_count: failedAttemptsCount ? Number(failedAttemptsCount) : null,
        token_count: tokenCount ? Number(tokenCount) : null,
        repository_revision: repoRev.trim() || null,
        methodology_notes: methodologyNotes.trim(),
      });
      setTaskLabel("");
      setElapsedSeconds("");
      setStepsCount("");
      setFailedAttemptsCount("");
      setTokenCount("");
      setRepoRev("");
      setMethodologyNotes("");
      setShowForm(false);
      await queryClient.invalidateQueries({ queryKey: ["project", projectId, "evaluations"] });
      notify({ title: "Observed evaluation recorded", variant: "success" });
    } catch (err) {
      setFormError(err);
    } finally {
      setSubmitting(false);
    }
  }

  const runs = React.useMemo(
    () => evaluationsQuery.data?.items ?? [],
    [evaluationsQuery.data]
  );
  const paired = React.useMemo(() => buildPairedComparisons(runs), [runs]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 border-b border-border pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Evaluations</h1>
          <p className="mt-0.5 text-xs text-muted-foreground">
            Compares real observed runs only. Oryo never synthesizes baseline metrics.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-36">
            <Select
              aria-label="Filter evaluations by memory mode"
              value={modeFilter}
              onChange={(e) => setModeFilter(e.target.value as MemoryMode | "")}
            >
              <option value="">All modes</option>
              <option value="on">memory: on</option>
              <option value="off">memory: off</option>
            </Select>
          </div>
          <Button type="button" size="sm" onClick={() => setShowForm((s) => !s)}>
            <Plus className="h-3.5 w-3.5" />
            {showForm ? "Close form" : "Record run"}
          </Button>
        </div>
      </div>

      {showForm ? (
        <Card>
          <CardHeader>
            <CardTitle>Record observed evaluation run</CardTitle>
            <CardDescription>
              Use identical task labels across &ldquo;off&rdquo; and &ldquo;on&rdquo; runs to build paired comparisons.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleRecord} className="space-y-3">
              {formError ? <ErrorBanner error={formError} title="Failed to record evaluation" /> : null}
              <div className="grid gap-3 sm:grid-cols-3">
                <div className="space-y-1">
                  <Label htmlFor="eval-task">Task label</Label>
                  <Input
                    id="eval-task"
                    required
                    minLength={3}
                    placeholder="pool-shutdown-bug"
                    value={taskLabel}
                    onChange={(e) => setTaskLabel(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="eval-mode">Memory mode</Label>
                  <Select
                    id="eval-mode"
                    value={memoryMode}
                    onChange={(e) => setMemoryMode(e.target.value as MemoryMode)}
                  >
                    <option value="on">on</option>
                    <option value="off">off</option>
                  </Select>
                </div>
                <div className="space-y-1">
                  <Label htmlFor="eval-provider">Agent provider</Label>
                  <Select
                    id="eval-provider"
                    value={agentProvider}
                    onChange={(e) => setAgentProvider(e.target.value as AgentProvider)}
                  >
                    <option value="CLAUDE_CODE">CLAUDE_CODE</option>
                    <option value="CODEX">CODEX</option>
                    <option value="CURSOR">CURSOR</option>
                    <option value="OPENCODE">OPENCODE</option>
                    <option value="OTHER">OTHER</option>
                  </Select>
                </div>
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-1">
                  <Label htmlFor="eval-outcome">Observed outcome</Label>
                  <Select
                    id="eval-outcome"
                    value={outcome}
                    onChange={(e) => setOutcome(e.target.value as AttemptOutcome)}
                  >
                    <option value="succeeded">succeeded</option>
                    <option value="failed">failed</option>
                    <option value="inconclusive">inconclusive</option>
                  </Select>
                </div>
                <div className="space-y-1">
                  <Label htmlFor="eval-retrieved">Memory retrieved</Label>
                  <Select
                    id="eval-retrieved"
                    value={memoryRetrieved}
                    onChange={(e) => setMemoryRetrieved(e.target.value)}
                  >
                    <option value="true">yes</option>
                    <option value="false">no</option>
                    <option value="">not measured</option>
                  </Select>
                </div>
              </div>
              <div className="grid gap-3 sm:grid-cols-4">
                <div className="space-y-1">
                  <Label htmlFor="eval-elapsed">Elapsed (s)</Label>
                  <Input
                    id="eval-elapsed"
                    type="number"
                    step="0.1"
                    min="0"
                    value={elapsedSeconds}
                    onChange={(e) => setElapsedSeconds(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="eval-steps">Steps</Label>
                  <Input
                    id="eval-steps"
                    type="number"
                    min="0"
                    value={stepsCount}
                    onChange={(e) => setStepsCount(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="eval-failed">Failed attempts</Label>
                  <Input
                    id="eval-failed"
                    type="number"
                    min="0"
                    value={failedAttemptsCount}
                    onChange={(e) => setFailedAttemptsCount(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="eval-tokens">Token count</Label>
                  <Input
                    id="eval-tokens"
                    type="number"
                    min="0"
                    value={tokenCount}
                    onChange={(e) => setTokenCount(e.target.value)}
                  />
                </div>
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-1">
                  <Label htmlFor="eval-rev">Repository revision (optional)</Label>
                  <Input
                    id="eval-rev"
                    className="font-mono"
                    placeholder="b1bb5b3"
                    value={repoRev}
                    onChange={(e) => setRepoRev(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="eval-notes">Methodology notes</Label>
                  <Textarea
                    id="eval-notes"
                    className="min-h-[38px]"
                    placeholder="Measured in fresh Claude Code session retrieving Codex dead-end notes."
                    value={methodologyNotes}
                    onChange={(e) => setMethodologyNotes(e.target.value)}
                  />
                </div>
              </div>
              <div className="flex justify-end gap-2">
                <Button type="button" variant="outline" size="sm" onClick={() => setShowForm(false)}>
                  Cancel
                </Button>
                <Button type="submit" size="sm" disabled={submitting}>
                  {submitting ? "Recording..." : "Save evaluation"}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      ) : null}

      {evaluationsQuery.isLoading ? (
        <TableSkeleton rows={4} />
      ) : evaluationsQuery.isError ? (
        <ErrorBanner
          error={evaluationsQuery.error}
          title="Unable to load evaluations"
          onRetry={() => evaluationsQuery.refetch()}
        />
      ) : runs.length === 0 ? (
        <EmptyState
          icon={ChartBar}
          title="No evaluation runs recorded"
          description="Record observed baseline (memory off) and Oryo-enabled (memory on) benchmark runs to measure impact."
        />
      ) : (
        <>
          <Card>
            <CardHeader>
              <CardTitle>Observed paired comparison by task label</CardTitle>
              <CardDescription>
                Shows side-by-side results only when real &ldquo;off&rdquo; and &ldquo;on&rdquo; records exist for the same task label.
              </CardDescription>
            </CardHeader>
            <CardContent className="p-0">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Task label</TableHead>
                    <TableHead>Memory OFF</TableHead>
                    <TableHead>Memory ON</TableHead>
                    <TableHead>Repeated failures delta</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {paired.map((row) => {
                    const offFails = row.offRun?.failed_attempts_count;
                    const onFails = row.onRun?.failed_attempts_count;
                    const delta =
                      typeof offFails === "number" && typeof onFails === "number"
                        ? onFails - offFails
                        : null;
                    return (
                      <TableRow key={row.taskLabel}>
                        <TableCell className="font-mono text-xs font-medium">
                          {row.taskLabel}
                        </TableCell>
                        <TableCell className="text-xs text-muted-foreground">
                          {row.offRun
                            ? `${formatDurationSeconds(row.offRun.elapsed_seconds)} · failures=${row.offRun.failed_attempts_count ?? "—"} · steps=${row.offRun.steps_count ?? "—"}`
                            : "Paired baseline (off) not recorded"}
                        </TableCell>
                        <TableCell className="text-xs text-foreground">
                          {row.onRun
                            ? `${formatDurationSeconds(row.onRun.elapsed_seconds)} · failures=${row.onRun.failed_attempts_count ?? "—"} · steps=${row.onRun.steps_count ?? "—"}`
                            : "Paired run (on) not recorded"}
                        </TableCell>
                        <TableCell className="font-mono text-xs">
                          {delta === null ? "Incomplete pair" : delta > 0 ? `+${delta}` : String(delta)}
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Recorded runs ({evaluationsQuery.data?.total ?? runs.length})</CardTitle>
            </CardHeader>
            <CardContent className="p-0">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Task</TableHead>
                    <TableHead>Mode</TableHead>
                    <TableHead>Outcome</TableHead>
                    <TableHead>Retrieved</TableHead>
                    <TableHead>Provider</TableHead>
                    <TableHead>Elapsed</TableHead>
                    <TableHead>Steps</TableHead>
                    <TableHead>Failures</TableHead>
                    <TableHead>Tokens</TableHead>
                    <TableHead>Recorded</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {runs.map((run) => (
                    <TableRow key={run.id}>
                      <TableCell>
                        <p className="font-mono text-xs font-medium">{run.task_label}</p>
                        {run.methodology_notes ? (
                          <p className="max-w-xs truncate text-[11px] text-muted-foreground">
                            {run.methodology_notes}
                          </p>
                        ) : null}
                      </TableCell>
                      <TableCell>
                        <StatusBadge value={run.memory_mode} />
                      </TableCell>
                      <TableCell>
                        {run.outcome ? <StatusBadge value={run.outcome} /> : "—"}
                      </TableCell>
                      <TableCell className="font-mono text-xs">
                        {run.memory_retrieved === null
                          ? "—"
                          : run.memory_retrieved
                            ? "yes"
                            : "no"}
                      </TableCell>
                      <TableCell className="font-mono text-xs">{run.agent_provider}</TableCell>
                      <TableCell className="font-mono text-xs">
                        {formatDurationSeconds(run.elapsed_seconds)}
                      </TableCell>
                      <TableCell className="font-mono text-xs">{run.steps_count ?? "—"}</TableCell>
                      <TableCell className="font-mono text-xs">
                        {run.failed_attempts_count ?? "—"}
                      </TableCell>
                      <TableCell className="font-mono text-xs">{run.token_count ?? "—"}</TableCell>
                      <TableCell className="font-mono text-xs text-muted-foreground">
                        {formatTimestamp(run.created_at)}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
