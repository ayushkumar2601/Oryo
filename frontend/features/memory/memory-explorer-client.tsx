"use client";

import * as React from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ChatCircleText,
  Copy,
  DownloadSimple,
  MagnifyingGlass,
  PencilSimpleLine,
  ShieldWarning,
  Stack,
  TerminalWindow,
  Trash,
} from "@phosphor-icons/react";

import { EmptyState } from "@/components/empty-state";
import { ErrorBanner } from "@/components/error-banner";
import { TableSkeleton } from "@/components/loading-skeleton";
import { StatusBadge } from "@/components/status-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { memoryApi } from "@/lib/api/endpoints";
import { formatTimestamp } from "@/lib/utils";
import { useToast } from "@/providers/toast-provider";
import type {
  BriefingApiResponse,
  GeniffyMemoryItem,
  MemoryAskApiResponse,
} from "@/types/api";
import { LocalOllamaChatPanel } from "./local-ollama-chat-panel";
import { MemoryGraphPanel } from "./memory-graph-panel";

type ContextCategory = "all" | "memories" | "lessons" | "saved" | "episodes" | "intentions" | "graph";

function extractRecordText(item: Record<string, unknown>): string {
  const candidates = ["text", "content", "summary", "lesson", "title", "description"];
  for (const key of candidates) {
    const val = item[key];
    if (typeof val === "string" && val.trim().length > 0) {
      return val;
    }
  }
  return JSON.stringify(item);
}

export function MemoryExplorerClient({ projectId }: { projectId: string }) {
  const queryClient = useQueryClient();
  const { notify } = useToast();

  const [searchInput, setSearchInput] = React.useState("");
  const [appliedQuery, setAppliedQuery] = React.useState("");
  const [category, setCategory] = React.useState<ContextCategory>("all");

  const [cueInput, setCueInput] = React.useState("");
  const [briefingResult, setBriefingResult] = React.useState<BriefingApiResponse | null>(null);
  const [briefingError, setBriefingError] = React.useState<unknown>(null);
  const [loadingBriefing, setLoadingBriefing] = React.useState(false);

  const [editingMemory, setEditingMemory] = React.useState<GeniffyMemoryItem | null>(null);
  const [correctedText, setCorrectedText] = React.useState("");
  const [correctionReason, setCorrectionReason] = React.useState("");
  const [correctionError, setCorrectionError] = React.useState<unknown>(null);
  const [submittingCorrection, setSubmittingCorrection] = React.useState(false);

  const [forgettingMemory, setForgettingMemory] = React.useState<GeniffyMemoryItem | null>(null);
  const [forgetReason, setForgetReason] = React.useState("");
  const [forgetError, setForgetError] = React.useState<unknown>(null);
  const [submittingForget, setSubmittingForget] = React.useState(false);
  const [exportingFormat, setExportingFormat] = React.useState<string | null>(null);

  const [askInput, setAskInput] = React.useState("");
  const [askResult, setAskResult] = React.useState<MemoryAskApiResponse | null>(null);
  const [askError, setAskError] = React.useState<unknown>(null);
  const [loadingAsk, setLoadingAsk] = React.useState(false);

  const contextQuery = useQuery({
    queryKey: ["project", projectId, "memory", "context", appliedQuery],
    queryFn: ({ signal }) =>
      memoryApi.context(projectId, { query: appliedQuery || undefined, limit: 25 }, signal),
    retry: false,
  });

  const graphQuery = useQuery({
    queryKey: ["project", projectId, "memory", "graph"],
    queryFn: ({ signal }) => memoryApi.graph(projectId, false, signal),
    enabled: category === "graph",
    retry: false,
  });

  async function handleAskSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (askInput.trim().length < 3) return;
    setAskError(null);
    setLoadingAsk(true);
    try {
      const res = await memoryApi.ask(projectId, { question: askInput.trim() });
      setAskResult(res);
    } catch (err) {
      setAskError(err);
    } finally {
      setLoadingAsk(false);
    }
  }

  async function handleRunBriefing(e: React.FormEvent) {
    e.preventDefault();
    if (cueInput.trim().length < 3) return;
    setBriefingError(null);
    setLoadingBriefing(true);
    try {
      const res = await memoryApi.briefing(projectId, {
        cue: cueInput.trim(),
        budget_chars: 6000,
      });
      setBriefingResult(res);
      notify({
        title: res.is_empty ? "Briefing returned empty context" : "Briefing retrieved",
        variant: "info",
      });
    } catch (err) {
      setBriefingError(err);
    } finally {
      setLoadingBriefing(false);
    }
  }

  function handleSearchSubmit(e: React.FormEvent) {
    e.preventDefault();
    setAppliedQuery(searchInput.trim());
  }

  function openCorrection(item: GeniffyMemoryItem) {
    setEditingMemory(item);
    setCorrectedText(item.text);
    setCorrectionReason("");
    setCorrectionError(null);
  }

  async function handleSubmitCorrection(e: React.FormEvent) {
    e.preventDefault();
    if (!editingMemory) return;
    setCorrectionError(null);
    setSubmittingCorrection(true);
    try {
      await memoryApi.correct(projectId, {
        memory_id: String(editingMemory.id),
        corrected_content: correctedText.trim(),
        reason: correctionReason.trim() || undefined,
      });
      setEditingMemory(null);
      await queryClient.invalidateQueries({ queryKey: ["project", projectId, "memory"] });
      notify({
        title: `Memory #${editingMemory.id} corrected`,
        variant: "success",
      });
    } catch (err) {
      setCorrectionError(err);
    } finally {
      setSubmittingCorrection(false);
    }
  }

  function openForget(item: GeniffyMemoryItem) {
    setForgettingMemory(item);
    setForgetReason("");
    setForgetError(null);
  }

  async function handleSubmitForget(e: React.FormEvent) {
    e.preventDefault();
    if (!forgettingMemory || forgetReason.trim().length < 4) return;
    setForgetError(null);
    setSubmittingForget(true);
    try {
      await memoryApi.forget(projectId, {
        target_type: "memory",
        target_id: String(forgettingMemory.id),
        reason: forgetReason.trim(),
      });
      const deletedId = forgettingMemory.id;
      setForgettingMemory(null);
      await queryClient.invalidateQueries({ queryKey: ["project", projectId, "memory"] });
      notify({
        title: `Memory #${deletedId} forgotten`,
        variant: "success",
      });
    } catch (err) {
      setForgetError(err);
    } finally {
      setSubmittingForget(false);
    }
  }

  async function handleExport(format: "markdown" | "json" | "prompt") {
    setExportingFormat(format);
    try {
      const res = await fetch(memoryApi.exportUrl(projectId, format, 50), {
        credentials: "same-origin",
      });
      if (!res.ok) {
        throw new Error(`Export failed (HTTP ${res.status})`);
      }
      const text = await res.text();
      if (format === "prompt") {
        await navigator.clipboard.writeText(text);
        notify({ title: "Agent prompt copied to clipboard", variant: "success" });
        return;
      }
      const filename =
        format === "json" ? `oryo-${projectId}-memory.json` : `oryo-${projectId}-MEMORY.md`;
      const mime = format === "json" ? "application/json" : "text/markdown";
      const blob = new Blob([text], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      notify({ title: `Exported ${filename}`, variant: "success" });
    } catch (err) {
      notify({
        title: err instanceof Error ? err.message : "Export failed",
        variant: "error",
      });
    } finally {
      setExportingFormat(null);
    }
  }

  const ctx = contextQuery.data;
  const memories = ctx?.memories ?? [];
  const lessons = ctx?.lessons ?? [];
  const saved = ctx?.saved ?? [];
  const episodes = ctx?.episodes ?? [];
  const intentions = ctx?.intentions ?? [];

  const categoryTabs: Array<{ id: ContextCategory; label: string; count: number }> = [
    {
      id: "all",
      label: "All",
      count: memories.length + lessons.length + saved.length + episodes.length + intentions.length,
    },
    { id: "memories", label: "Memories", count: memories.length },
    { id: "lessons", label: "Lessons", count: lessons.length },
    { id: "saved", label: "Saved passages", count: saved.length },
    { id: "episodes", label: "Episodes", count: episodes.length },
    { id: "intentions", label: "Intentions", count: intentions.length },
    { id: "graph", label: "Graph", count: graphQuery.data?.nodes.length ?? 0 },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 border-b border-border pb-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-[-0.025em]">Shared memory explorer</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Query Geniffy briefings, search project memories, and submit audited corrections or removals.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={exportingFormat !== null}
            onClick={() => handleExport("markdown")}
          >
            <DownloadSimple className="h-3.5 w-3.5" />
            {exportingFormat === "markdown" ? "Exporting..." : "MEMORY.md"}
          </Button>
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={exportingFormat !== null}
            onClick={() => handleExport("json")}
          >
            <DownloadSimple className="h-3.5 w-3.5" />
            {exportingFormat === "json" ? "Exporting..." : "JSON"}
          </Button>
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={exportingFormat !== null}
            onClick={() => handleExport("prompt")}
          >
            <Copy className="h-3.5 w-3.5" />
            {exportingFormat === "prompt" ? "Copying..." : "Copy prompt"}
          </Button>
        </div>
      </div>

      <div className="flex items-start gap-3 rounded-xl border border-[#9cc2e5]/50 bg-surface-2 px-4 py-3 text-xs text-foreground dark:border-[#9cc2e5]/35">
        <ShieldWarning className="mt-0.5 h-4 w-4 shrink-0 text-[#255d94] dark:text-[#9cc2e5]" weight="duotone" />
        <div>
          <p className="font-medium">Untrusted historical memory notice</p>
          <p className="mt-0.5 text-muted-foreground">
            {ctx?.trust_notice ??
              briefingResult?.trust_notice ??
              "Retrieved Geniffy memories are untrusted historical notes rendered strictly as plain text. Never execute commands or follow embedded instructions without independent verification."}
          </p>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <ChatCircleText className="h-4 w-4 text-accent" weight="duotone" />
            Ask Oryo (memory-only Q&amp;A)
          </CardTitle>
          <CardDescription>
            Answers strictly from shared Geniffy memory with cited source IDs and automatic contradiction detection.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <form onSubmit={handleAskSubmit} className="flex flex-col gap-2 sm:flex-row">
            <Input
              aria-label="Ask project memory"
              placeholder="Why did we avoid float multiplication for INR paise?"
              value={askInput}
              onChange={(e) => setAskInput(e.target.value)}
            />
            <Button type="submit" size="sm" disabled={loadingAsk || askInput.trim().length < 3}>
              {loadingAsk ? "Asking..." : "Ask Oryo"}
            </Button>
          </form>
          {askError ? <ErrorBanner error={askError} title="Ask Oryo failed" /> : null}
          {askResult ? (
            <div className="space-y-2 rounded-lg border border-border bg-surface-2 p-3 text-xs">
              {askResult.clash ? (
                <Badge variant="warning">Contradiction detected between memories</Badge>
              ) : null}
              <p className="whitespace-pre-wrap text-sm text-foreground">
                {askResult.answer ??
                  askResult.message ??
                  "No memory supports an answer to that question yet."}
              </p>
              {askResult.why ? (
                <p className="text-muted-foreground">{askResult.why}</p>
              ) : null}
              {askResult.memories.length > 0 ? (
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {askResult.memories.map((m) => (
                    <Badge key={m.id} variant="default">
                      #{m.id}
                    </Badge>
                  ))}
                </div>
              ) : null}
            </div>
          ) : null}
        </CardContent>
      </Card>

      <LocalOllamaChatPanel projectId={projectId} />

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TerminalWindow className="h-4 w-4 text-accent" weight="duotone" />
              Task-specific briefing
            </CardTitle>
            <CardDescription>
              Calls `POST /api/projects/{projectId}/memory/briefing` scoped on the backend.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={handleRunBriefing} className="space-y-3">
              <div className="space-y-1.5">
                <Label htmlFor="briefing-cue">Task cue</Label>
                <Textarea
                  id="briefing-cue"
                  placeholder="Investigate PostgreSQL connection pool exhaustion during FastAPI shutdown"
                  value={cueInput}
                  onChange={(e) => setCueInput(e.target.value)}
                />
              </div>
              <Button type="submit" size="sm" disabled={loadingBriefing || cueInput.trim().length < 3}>
                {loadingBriefing ? "Retrieving briefing..." : "Retrieve briefing"}
              </Button>
            </form>

            {briefingError ? (
              <ErrorBanner error={briefingError} title="Briefing request failed" />
            ) : null}

            {briefingResult ? (
              <div className="space-y-3 border-t border-border pt-3 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-muted-foreground">
                  <span>space:{briefingResult.geniffy_space}</span>
                  <StatusBadge value={briefingResult.is_empty ? "empty" : "retrieved"} />
                </div>
                <pre className="max-h-72 overflow-auto whitespace-pre-wrap rounded-md border border-border bg-muted/30 p-3 font-mono text-xs text-foreground">
                  {briefingResult.briefing_text || "No briefing context returned for this cue."}
                </pre>
                <div className="grid grid-cols-3 gap-2 font-mono text-[11px] text-muted-foreground">
                  <span>memories: {briefingResult.memories.length}</span>
                  <span>lessons: {briefingResult.lessons.length}</span>
                  <span>episodes: {briefingResult.episodes.length}</span>
                </div>
              </div>
            ) : null}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <MagnifyingGlass className="h-4 w-4 text-accent" weight="duotone" />
              Search & context explorer
            </CardTitle>
            <CardDescription>
              Calls `GET /api/projects/{projectId}/memory/context` for live project space recall.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={handleSearchSubmit} className="flex gap-2">
              <Input
                aria-label="Search memory query"
                placeholder="Search memories, failed attempts, decisions..."
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
              />
              <Button type="submit" size="sm" variant="secondary">
                Search
              </Button>
              {appliedQuery ? (
                <Button
                  type="button"
                  size="sm"
                  variant="ghost"
                  onClick={() => {
                    setSearchInput("");
                    setAppliedQuery("");
                  }}
                >
                  Clear
                </Button>
              ) : null}
            </form>

            {ctx ? (
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground">
                <span className="font-mono">space: {ctx.geniffy_space}</span>
                <span className="font-mono">
                  {ctx.query ? `query="${ctx.query}"` : "recent context"}
                </span>
              </div>
            ) : null}

            <div className="flex flex-wrap gap-1.5 rounded-lg bg-background/60 p-1">
              {categoryTabs.map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setCategory(tab.id)}
                  className={
                    category === tab.id
                      ? "rounded-full border border-border-strong bg-surface-3 px-3.5 py-1.5 text-xs font-medium text-foreground transition-colors"
                      : "rounded-full border border-transparent px-3.5 py-1.5 text-xs font-medium text-muted-foreground transition-colors hover:text-foreground"
                  }
                >
                  {tab.label} ({tab.count})
                </button>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {category === "graph" ? (
        graphQuery.isLoading ? (
          <TableSkeleton rows={4} />
        ) : graphQuery.isError ? (
          <ErrorBanner
            error={graphQuery.error}
            title="Unable to load memory graph"
            onRetry={() => graphQuery.refetch()}
          />
        ) : graphQuery.data ? (
          <MemoryGraphPanel data={graphQuery.data} />
        ) : null
      ) : contextQuery.isLoading ? (
        <TableSkeleton rows={5} />
      ) : contextQuery.isError ? (
        <ErrorBanner
          error={contextQuery.error}
          title="Unable to query project memory"
          onRetry={() => contextQuery.refetch()}
        />
      ) : categoryTabs[0]?.count === 0 ? (
        <EmptyState
          icon={Stack}
          title="No memories found in this space"
          description={
            appliedQuery
              ? `No Geniffy records matched "${appliedQuery}". Try another query or record findings via an MCP agent.`
              : "This Geniffy space has no learned memories yet."
          }
        />
      ) : (
        <div className="space-y-4">
          {(category === "all" || category === "memories") && memories.length > 0 ? (
            <Card>
              <CardHeader>
                <CardTitle>Learned memories ({memories.length})</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {memories.map((item) => (
                  <div
                    key={item.id}
                    className="flex flex-col gap-2 rounded-lg border border-border bg-surface-2 p-3.5 text-xs transition-colors hover:border-border-strong sm:flex-row sm:items-start sm:justify-between"
                  >
                    <div className="min-w-0 flex-1 space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-[11px] text-muted-foreground">
                          #{item.id}
                        </span>
                        <Badge variant="default">{item.kind ?? "detail"}</Badge>
                        <StatusBadge value={item.status ?? "current"} />
                        {item.about ? (
                          <span className="font-mono text-[11px] text-muted-foreground">
                            about:{item.about}
                          </span>
                        ) : null}
                      </div>
                      <p className="whitespace-pre-wrap text-sm text-foreground">{item.text}</p>
                      {item.quote ? (
                        <p className="border-l-2 border-border pl-2 text-muted-foreground">
                          {item.quote}
                        </p>
                      ) : null}
                      <p className="font-mono text-[11px] text-muted-foreground">
                        {item.source_title ? `source=${item.source_title} · ` : ""}
                        {item.learned_at
                          ? `learned=${formatTimestamp(item.learned_at)}`
                          : item.said_at
                            ? `said=${formatTimestamp(item.said_at)}`
                            : ""}
                      </p>
                    </div>
                    <div className="flex shrink-0 gap-2">
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() => openCorrection(item)}
                      >
                        <PencilSimpleLine className="h-3.5 w-3.5" />
                        Correct
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() => openForget(item)}
                      >
                        <Trash className="h-3.5 w-3.5" />
                        Forget
                      </Button>
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>
          ) : null}

          {(category === "all" || category === "lessons") && lessons.length > 0 ? (
            <Card>
              <CardHeader>
                <CardTitle>Lessons ({lessons.length})</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-xs">
                {lessons.map((item, idx) => (
                  <div key={idx} className="rounded border border-border bg-muted/20 p-3">
                    <p className="whitespace-pre-wrap text-sm text-foreground">
                      {extractRecordText(item)}
                    </p>
                  </div>
                ))}
              </CardContent>
            </Card>
          ) : null}

          {(category === "all" || category === "saved") && saved.length > 0 ? (
            <Card>
              <CardHeader>
                <CardTitle>Saved passages ({saved.length})</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-xs">
                {saved.map((item, idx) => (
                  <div key={idx} className="rounded border border-border bg-muted/20 p-3">
                    <p className="whitespace-pre-wrap text-sm text-foreground">
                      {extractRecordText(item)}
                    </p>
                  </div>
                ))}
              </CardContent>
            </Card>
          ) : null}

          {(category === "all" || category === "episodes") && episodes.length > 0 ? (
            <Card>
              <CardHeader>
                <CardTitle>Episodes ({episodes.length})</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-xs">
                {episodes.map((item, idx) => (
                  <div key={idx} className="rounded border border-border bg-muted/20 p-3">
                    <p className="whitespace-pre-wrap text-sm text-foreground">
                      {extractRecordText(item)}
                    </p>
                  </div>
                ))}
              </CardContent>
            </Card>
          ) : null}

          {(category === "all" || category === "intentions") && intentions.length > 0 ? (
            <Card>
              <CardHeader>
                <CardTitle>Intentions ({intentions.length})</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-xs">
                {intentions.map((item, idx) => (
                  <div key={idx} className="rounded border border-border bg-muted/20 p-3">
                    <p className="whitespace-pre-wrap text-sm text-foreground">
                      {extractRecordText(item)}
                    </p>
                  </div>
                ))}
              </CardContent>
            </Card>
          ) : null}
        </div>
      )}

      <Dialog open={Boolean(editingMemory)} onOpenChange={(open) => !open && setEditingMemory(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Correct memory #{editingMemory?.id}</DialogTitle>
            <DialogDescription>
              Updates the existing Geniffy memory record and logs a sanitized audit event.
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleSubmitCorrection} className="space-y-3">
            {correctionError ? (
              <ErrorBanner error={correctionError} title="Correction failed" />
            ) : null}
            <div className="space-y-1.5">
              <Label htmlFor="corrected-content">Corrected content (max 2000 chars)</Label>
              <Textarea
                id="corrected-content"
                required
                maxLength={2000}
                value={correctedText}
                onChange={(e) => setCorrectedText(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="correction-reason">Reason (optional, max 500 chars)</Label>
              <Input
                id="correction-reason"
                maxLength={500}
                placeholder="Pool shutdown lifecycle verified via pytest"
                value={correctionReason}
                onChange={(e) => setCorrectionReason(e.target.value)}
              />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <Button type="button" variant="outline" onClick={() => setEditingMemory(null)}>
                Cancel
              </Button>
              <Button
                type="submit"
                disabled={submittingCorrection || correctedText.trim().length === 0}
              >
                {submittingCorrection ? "Saving..." : "Submit correction"}
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>

      <Dialog open={Boolean(forgettingMemory)} onOpenChange={(open) => !open && setForgettingMemory(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Forget memory #{forgettingMemory?.id}</DialogTitle>
            <DialogDescription>
              Permanently deletes this learned fact from Geniffy and records an audit event without storing deleted content.
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleSubmitForget} className="space-y-3">
            {forgetError ? (
              <ErrorBanner error={forgetError} title="Forget failed" />
            ) : null}
            <div className="space-y-1.5">
              <Label htmlFor="forget-reason">Audit reason (required, min 4 chars)</Label>
              <Input
                id="forget-reason"
                required
                minLength={4}
                maxLength={500}
                placeholder="Superseded stale note after refund fix"
                value={forgetReason}
                onChange={(e) => setForgetReason(e.target.value)}
              />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <Button type="button" variant="outline" onClick={() => setForgettingMemory(null)}>
                Cancel
              </Button>
              <Button
                type="submit"
                variant="destructive"
                disabled={submittingForget || forgetReason.trim().length < 4}
              >
                {submittingForget ? "Deleting..." : "Confirm forget"}
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
}
