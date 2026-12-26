"use client";

import * as React from "react";
import { ChartBar } from "@phosphor-icons/react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type {
  AgentResponse,
  GeniffyMemoryItem,
  MemoryContributionsApiResponse,
  SessionResponse,
} from "@/types/api";

interface AgentBrand {
  key: string;
  label: string;
  color: string;
  badgeClass: string;
}

const AGENT_BRANDS: AgentBrand[] = [
  {
    key: "claude",
    label: "Claude",
    color: "#f97316",
    badgeClass: "border-orange-500/30 bg-orange-500/10 text-orange-500",
  },
  {
    key: "kiro",
    label: "Kiro",
    color: "#8b5cf6",
    badgeClass: "border-violet-500/30 bg-violet-500/10 text-violet-400",
  },
  {
    key: "antigravity",
    label: "Antigravity",
    color: "#3b82f6",
    badgeClass: "border-blue-500/30 bg-blue-500/10 text-blue-400",
  },
  {
    key: "gemini",
    label: "Gemini",
    color: "#06b6d4",
    badgeClass: "border-cyan-500/30 bg-cyan-500/10 text-cyan-400",
  },
  {
    key: "codex",
    label: "Codex",
    color: "#10b981",
    badgeClass: "border-emerald-500/30 bg-emerald-500/10 text-emerald-400",
  },
  {
    key: "local_llm",
    label: "Local Qwen",
    color: "#eab308",
    badgeClass: "border-amber-500/30 bg-amber-500/10 text-amber-400",
  },
];

function matchAgentKey(raw: string): string | null {
  const lower = raw.toLowerCase();
  if (lower.includes("ollama") || lower.includes("qwen") || lower.includes("distilled by")) {
    return "local_llm";
  }
  if (lower.includes("claude")) return "claude";
  if (lower.includes("kiro")) return "kiro";
  if (lower.includes("antigravity")) return "antigravity";
  if (lower.includes("gemini")) return "gemini";
  if (lower.includes("codex")) return "codex";
  return null;
}

export function AgentContributionsChart({
  agents,
  sessions,
  memories = [],
  contributions = null,
}: {
  agents: AgentResponse[];
  sessions: SessionResponse[];
  memories?: GeniffyMemoryItem[];
  contributions?: MemoryContributionsApiResponse | null;
}) {
  const stats = React.useMemo(() => {
    const map = new Map<
      string,
      { sessions: number; memories: number; fixes: number; deadEnds: number }
    >();
    for (const b of AGENT_BRANDS) {
      map.set(b.key, { sessions: 0, memories: 0, fixes: 0, deadEnds: 0 });
    }

    const agentById = new Map<string, AgentResponse>();
    for (const ag of agents) {
      agentById.set(ag.id, ag);
    }

    for (const sess of sessions) {
      const ag = sess.agent_id ? agentById.get(sess.agent_id) : undefined;
      const key =
        (ag ? matchAgentKey(`${ag.provider} ${ag.display_name}`) : null) ??
        matchAgentKey(sess.task_title);
      if (key && map.has(key)) {
        const entry = map.get(key)!;
        entry.sessions += 1;
      }
    }

    if (contributions?.agents) {
      for (const b of AGENT_BRANDS) {
        const remote = contributions.agents[b.key];
        const entry = map.get(b.key);
        if (remote && entry) {
          entry.memories = remote.memories;
          entry.fixes = remote.fixes;
          entry.deadEnds = remote.dead_ends;
        }
      }
    } else {
      for (const mem of memories) {
        const hay = `${mem.source_title ?? ""}\n${mem.text ?? ""}`;
        const key = matchAgentKey(hay);
        if (key && map.has(key)) {
          const entry = map.get(key)!;
          entry.memories += 1;
          const upper = hay.toUpperCase();
          if (upper.includes("SUCCESSFUL_FIX") || upper.includes("FIXED") || upper.includes("PASSED")) {
            entry.fixes += 1;
          }
          if (upper.includes("FAILED_ATTEMPT") || upper.includes("DEAD END")) {
            entry.deadEnds += 1;
          }
        }
      }
    }

    return AGENT_BRANDS.map((brand) => {
      const row = map.get(brand.key)!;
      const total = row.sessions + row.memories;
      return { brand, ...row, total };
    });
  }, [agents, sessions, memories, contributions]);

  const grandTotal = stats.reduce((acc, s) => acc + s.total, 0);
  const maxTotal = Math.max(1, ...stats.map((s) => s.total));

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <CardTitle className="flex items-center gap-2">
              <ChartBar className="h-4 w-4 text-accent" weight="duotone" />
              Agent Work &amp; Contribution Graph
            </CardTitle>
            <CardDescription>
              Combined work share across registered PostgreSQL sessions and live Geniffy memory attribution.
            </CardDescription>
          </div>
          <Badge variant="default">{grandTotal} total units</Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-5">
        {/* Stacked proportional bar */}
        <div className="space-y-2">
          <div className="flex h-4 w-full overflow-hidden rounded-full border border-border bg-surface-2">
            {grandTotal === 0 ? (
              <div className="h-full w-full bg-muted/30" />
            ) : (
              stats.map((s) => {
                if (s.total === 0) return null;
                const widthPct = (s.total / grandTotal) * 100;
                return (
                  <div
                    key={s.brand.key}
                    title={`${s.brand.label}: ${s.total} (${Math.round(widthPct)}%)`}
                    style={{ width: `${widthPct}%`, backgroundColor: s.brand.color }}
                    className="h-full transition-all"
                  />
                );
              })
            )}
          </div>
          <div className="flex flex-wrap gap-3 text-[11px] text-muted-foreground">
            {stats.map((s) => {
              const pct = grandTotal > 0 ? Math.round((s.total / grandTotal) * 100) : 0;
              return (
                <span key={s.brand.key} className="inline-flex items-center gap-1.5">
                  <span
                    className="h-2.5 w-2.5 rounded-full"
                    style={{ backgroundColor: s.brand.color }}
                  />
                  <span className="font-medium text-foreground">{s.brand.label}</span>
                  <span className="font-mono">{pct}%</span>
                </span>
              );
            })}
          </div>
        </div>

        {/* Per-agent horizontal contribution bars */}
        <div className="space-y-3">
          {stats.map((s) => {
            const barPct = grandTotal > 0 ? (s.total / maxTotal) * 100 : 0;
            const rawShare = grandTotal > 0 ? (s.total / grandTotal) * 100 : 0;
            const shareLabel =
              s.total === 0
                ? "0%"
                : Number.isInteger(rawShare)
                  ? `${rawShare}%`
                  : `${rawShare.toFixed(1)}%`;
            return (
              <div key={s.brand.key} className="space-y-1.5">
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div className="flex items-center gap-2">
                    <span
                      className={`inline-flex items-center rounded-full border px-2 py-0.5 font-mono text-[11px] font-semibold ${s.brand.badgeClass}`}
                    >
                      {s.brand.label}
                    </span>
                    <span className="font-mono text-[11px] text-muted-foreground">
                      {s.sessions} {s.sessions === 1 ? "session" : "sessions"} · {s.memories}{" "}
                      {s.memories === 1 ? "memory" : "memories"} · {s.fixes}{" "}
                      {s.fixes === 1 ? "fix" : "fixes"} · {s.deadEnds}{" "}
                      {s.deadEnds === 1 ? "dead end" : "dead ends"}
                    </span>
                  </div>
                  <span className="font-mono text-xs font-semibold text-foreground">
                    {s.total} ({shareLabel})
                  </span>
                </div>
                <div className="h-2.5 w-full overflow-hidden rounded-full bg-surface-2">
                  <div
                    style={{ width: `${barPct}%`, backgroundColor: s.brand.color }}
                    className="h-full rounded-full transition-all duration-300"
                  />
                </div>
              </div>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}
