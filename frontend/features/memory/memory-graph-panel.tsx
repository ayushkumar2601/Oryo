"use client";

import * as React from "react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { MemoryGraphApiResponse, MemoryGraphNode } from "@/types/api";

function nodeLabel(node: MemoryGraphNode): string {
  return String(node.name ?? node.label ?? node.id ?? "node").slice(0, 26);
}

function nodeCategory(node: MemoryGraphNode): { color: string; stroke: string; badge: string } {
  const raw = `${node.type ?? ""} ${node.kind ?? ""} ${node.name ?? ""}`.toLowerCase();
  if (raw.includes("fail") || raw.includes("dead") || raw.includes("bug") || raw.includes("stale")) {
    return { color: "#fee2e2", stroke: "#dc2626", badge: "dead-end / bug" };
  }
  if (raw.includes("fix") || raw.includes("pass") || raw.includes("proof") || raw.includes("verified")) {
    return { color: "#dcfce7", stroke: "#16a34a", badge: "verified fix" };
  }
  if (raw.includes("handoff") || raw.includes("session") || raw.includes("project")) {
    return { color: "#dbeafe", stroke: "#2563eb", badge: "project / handoff" };
  }
  if (raw.includes("kiro") || raw.includes("antigravity") || raw.includes("claude") || raw.includes("codex") || raw.includes("person") || raw.includes("agent")) {
    return { color: "#f3e8ff", stroke: "#9333ea", badge: "agent / person" };
  }
  return { color: "#f1f5f9", stroke: "#475569", badge: String(node.type ?? node.kind ?? "entity") };
}

export function MemoryGraphPanel({ data }: { data: MemoryGraphApiResponse }) {
  const nodes = data.nodes.slice(0, 24);
  const edges = data.edges;
  const [selectedId, setSelectedId] = React.useState<string | null>(
    nodes[0] ? String(nodes[0].id) : null
  );

  const width = 760;
  const height = 400;
  const cx = width / 2;
  const cy = height / 2;
  const radius = nodes.length <= 1 ? 0 : Math.min(155, Math.max(95, nodes.length * 14));

  const positions = new Map<string, { x: number; y: number }>();
  nodes.forEach((node, idx) => {
    if (nodes.length === 1) {
      positions.set(String(node.id), { x: cx, y: cy });
      return;
    }
    const angle = (idx / nodes.length) * Math.PI * 2 - Math.PI / 2;
    positions.set(String(node.id), {
      x: cx + Math.cos(angle) * radius * 1.45,
      y: cy + Math.sin(angle) * radius * 0.9,
    });
  });

  const selectedNode = nodes.find((n) => String(n.id) === selectedId) ?? null;

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <CardTitle>Memory knowledge graph ({data.nodes.length} nodes · {edges.length} links)</CardTitle>
            <CardDescription>
              Live Geniffy graph for <span className="font-mono">{data.geniffy_space}</span>. Click any node to inspect details.
            </CardDescription>
          </div>
          {data.possible_duplicates.length > 0 ? (
            <Badge variant="warning">
              {data.possible_duplicates.length} possible duplicate{data.possible_duplicates.length === 1 ? "" : "s"}
            </Badge>
          ) : null}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex flex-wrap gap-3 text-[11px] text-muted-foreground">
          <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-purple-600" />Agent / Person</span>
          <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-red-600" />Dead End / Bug</span>
          <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-emerald-600" />Verified Fix</span>
          <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-blue-600" />Project / Handoff</span>
        </div>

        {nodes.length === 0 ? (
          <div className="rounded-lg border border-dashed border-border bg-muted/20 p-8 text-center text-sm text-muted-foreground">
            No graph entities returned yet. Record findings across Kiro or Antigravity to populate the knowledge graph.
          </div>
        ) : (
          <div className="grid gap-4 lg:grid-cols-[1fr_240px]">
            <div className="overflow-x-auto rounded-lg border border-border bg-surface-2 p-2">
              <svg
                viewBox={`0 0 ${width} ${height}`}
                className="h-auto w-full min-w-[480px]"
                role="img"
                aria-label="Shared memory knowledge graph"
              >
                {edges.map((edge, idx) => {
                  const sId = String(edge.source ?? edge.from ?? "");
                  const tId = String(edge.target ?? edge.to ?? "");
                  const p1 = positions.get(sId);
                  const p2 = positions.get(tId);
                  if (!p1 || !p2) return null;
                  const ended = edge.current === false;
                  return (
                    <line
                      key={idx}
                      x1={p1.x}
                      y1={p1.y}
                      x2={p2.x}
                      y2={p2.y}
                      stroke={ended ? "#94a3b8" : "#64748b"}
                      strokeWidth={ended ? 1.2 : 1.8}
                      strokeDasharray={ended ? "4 4" : undefined}
                      opacity={0.65}
                    />
                  );
                })}
                {nodes.map((node) => {
                  const id = String(node.id);
                  const pos = positions.get(id);
                  if (!pos) return null;
                  const style = nodeCategory(node);
                  const active = id === selectedId;
                  return (
                    <g
                      key={id}
                      className="cursor-pointer"
                      role="button"
                      tabIndex={0}
                      aria-label={`Inspect graph node ${nodeLabel(node)}`}
                      onClick={() => setSelectedId(id)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" || e.key === " ") {
                          e.preventDefault();
                          setSelectedId(id);
                        }
                      }}
                    >
                      <circle
                        cx={pos.x}
                        cy={pos.y}
                        r={active ? 26 : 21}
                        fill={style.color}
                        stroke={style.stroke}
                        strokeWidth={active ? 3 : 2}
                      />
                      <text
                        x={pos.x}
                        y={pos.y + 36}
                        textAnchor="middle"
                        fontSize="11"
                        fill="currentColor"
                        className="fill-foreground font-medium"
                      >
                        {nodeLabel(node)}
                      </text>
                    </g>
                  );
                })}
              </svg>
            </div>

            <div className="rounded-lg border border-border bg-muted/20 p-3 text-xs">
              {selectedNode ? (
                <div className="space-y-2">
                  <Badge variant="default">{nodeCategory(selectedNode).badge}</Badge>
                  <p className="text-sm font-semibold text-foreground">{nodeLabel(selectedNode)}</p>
                  <p className="font-mono text-[11px] text-muted-foreground">id: {String(selectedNode.id)}</p>
                  <pre className="max-h-56 overflow-auto whitespace-pre-wrap rounded border border-border bg-background/60 p-2 font-mono text-[10.5px] text-foreground">
                    {JSON.stringify(selectedNode, null, 2)}
                  </pre>
                </div>
              ) : (
                <p className="text-muted-foreground">Select a node to inspect its metadata.</p>
              )}
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
