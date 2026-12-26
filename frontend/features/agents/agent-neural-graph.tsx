"use client";

import * as React from "react";
import {
  MagnifyingGlass,
  Minus,
  Plus,
  ArrowsOutCardinal,
  ShareNetwork,
} from "@phosphor-icons/react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { MemoryContributionsApiResponse, NeuralMemoryGraphItem } from "@/types/api";

interface HubSpec {
  key: string;
  label: string;
  color: string;
  defaultX: number;
  defaultY: number;
  role: "core" | "agent";
}

const GOLDEN_ANGLE = Math.PI * (3 - Math.sqrt(5));

const HUB_SPECS: HubSpec[] = [
  { key: "oryo", label: "ORYO", color: "#fbbf24", defaultX: 430, defaultY: 290, role: "core" },
  { key: "geniffy", label: "Geniffy", color: "#34d399", defaultX: 640, defaultY: 290, role: "core" },
  { key: "codex", label: "Codex", color: "#10b981", defaultX: 230, defaultY: 150, role: "agent" },
  { key: "claude", label: "Claude", color: "#f97316", defaultX: 250, defaultY: 435, role: "agent" },
  { key: "antigravity", label: "Antigravity", color: "#3b82f6", defaultX: 830, defaultY: 150, role: "agent" },
  { key: "kiro", label: "Kiro", color: "#a855f7", defaultX: 815, defaultY: 435, role: "agent" },
  { key: "gemini", label: "Gemini", color: "#06b6d4", defaultX: 525, defaultY: 95, role: "agent" },
  { key: "local_llm", label: "Local Qwen", color: "#f59e0b", defaultX: 525, defaultY: 485, role: "agent" },
];

const AGENT_HUBS = HUB_SPECS.filter((h) => h.role === "agent");

const SYNAPSE_PAIRS: Array<[string, string]> = [
  ["codex", "gemini"],
  ["gemini", "antigravity"],
  ["antigravity", "kiro"],
  ["kiro", "local_llm"],
  ["local_llm", "claude"],
  ["claude", "codex"],
];

interface RenderedMemoryNode {
  id: number;
  agentKey: string;
  kind: "fix" | "dead_end" | "memory";
  title: string;
  dx: number;
  dy: number;
  color: string;
}

function buildDefaultPositions(): Record<string, { x: number; y: number }> {
  const out: Record<string, { x: number; y: number }> = {};
  for (const h of HUB_SPECS) {
    out[h.key] = { x: h.defaultX, y: h.defaultY };
  }
  return out;
}

export function AgentNeuralGraph({
  contributions,
}: {
  contributions: MemoryContributionsApiResponse | null;
}) {
  const svgRef = React.useRef<SVGSVGElement | null>(null);
  const [hubPositions, setHubPositions] = React.useState<Record<string, { x: number; y: number }>>(
    () => buildDefaultPositions()
  );
  const [pan, setPan] = React.useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const [zoom, setZoom] = React.useState<number>(1);
  const [selectedAgent, setSelectedAgent] = React.useState<string | null>(null);
  const [searchQuery, setSearchQuery] = React.useState<string>("");
  const [hoveredNode, setHoveredNode] = React.useState<{
    id: number;
    title: string;
    agent: string;
    kind: string;
  } | null>(null);

  const dragState = React.useRef<
    | { type: "pan"; startX: number; startY: number; origPanX: number; origPanY: number }
    | { type: "hub"; key: string; startX: number; startY: number; origX: number; origY: number }
    | null
  >(null);

  // Build deterministic dandelion clusters from real Geniffy items (or counts fallback)
  const { satNodes, totalMemories, totalEdges, spaceName } = React.useMemo(() => {
    const rawItems: NeuralMemoryGraphItem[] = contributions?.items ?? [];
    const grouped = new Map<string, NeuralMemoryGraphItem[]>();
    for (const h of HUB_SPECS) {
      grouped.set(h.key, []);
    }

    if (rawItems.length > 0) {
      for (const item of rawItems) {
        const key = grouped.has(item.agent) ? item.agent : "geniffy";
        grouped.get(key)!.push(item);
      }
    } else if (contributions?.agents) {
      let syntheticId = 1;
      for (const ag of AGENT_HUBS) {
        const counts = contributions.agents[ag.key];
        const n = counts?.memories ?? 0;
        const fixes = counts?.fixes ?? 0;
        const deadEnds = counts?.dead_ends ?? 0;
        for (let i = 0; i < n; i++) {
          const kind = i < deadEnds ? "dead_end" : i < deadEnds + fixes ? "fix" : "memory";
          grouped.get(ag.key)!.push({
            id: syntheticId++,
            agent: ag.key,
            kind,
            title: `${ag.label} memory #${i + 1}`,
          });
        }
      }
    }

    const built: RenderedMemoryNode[] = [];
    let edges = 1 + AGENT_HUBS.length * 2;

    for (const [hIdx, hub] of HUB_SPECS.entries()) {
      if (hub.key === "oryo") continue;
      const list = grouped.get(hub.key) ?? [];
      for (const [i, item] of list.entries()) {
        const angle = i * GOLDEN_ANGLE + hIdx * 0.72;
        const radius = hub.key === "geniffy"
          ? 22 + 6.8 * Math.sqrt(i + 1)
          : 28 + 10.8 * Math.sqrt(i + 1);
        built.push({
          id: item.id,
          agentKey: hub.key,
          kind: item.kind,
          title: item.title || `Memory #${item.id}`,
          dx: radius * Math.cos(angle) * 1.12,
          dy: radius * Math.sin(angle) * 0.92,
          color: hub.color,
        });
        edges += 1;
      }
    }

    return {
      satNodes: built,
      totalMemories: contributions?.total_memories ?? built.length,
      totalEdges: edges,
      spaceName: contributions?.geniffy_space ?? "memora_studio1",
    };
  }, [contributions]);

  const queryLower = searchQuery.trim().toLowerCase();

  const clientToSvgDelta = React.useCallback(
    (dxPx: number, dyPx: number) => {
      const el = svgRef.current;
      if (!el) return { dx: dxPx / zoom, dy: dyPx / zoom };
      const rect = el.getBoundingClientRect();
      const scaleX = 1040 / Math.max(1, rect.width);
      const scaleY = 580 / Math.max(1, rect.height);
      return { dx: (dxPx * scaleX) / zoom, dy: (dyPx * scaleY) / zoom };
    },
    [zoom]
  );

  const handlePointerMove = (e: React.PointerEvent<SVGSVGElement>) => {
    const st = dragState.current;
    if (!st) return;
    if (st.type === "pan") {
      const rect = svgRef.current?.getBoundingClientRect();
      const scaleX = rect ? 1040 / Math.max(1, rect.width) : 1;
      const scaleY = rect ? 580 / Math.max(1, rect.height) : 1;
      setPan({
        x: st.origPanX + (e.clientX - st.startX) * scaleX,
        y: st.origPanY + (e.clientY - st.startY) * scaleY,
      });
    } else if (st.type === "hub") {
      const { dx, dy } = clientToSvgDelta(e.clientX - st.startX, e.clientY - st.startY);
      setHubPositions((prev) => ({
        ...prev,
        [st.key]: { x: st.origX + dx, y: st.origY + dy },
      }));
    }
  };

  const handlePointerUp = () => {
    dragState.current = null;
  };

  const handleWheel = (e: React.WheelEvent<SVGSVGElement>) => {
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.12 : 0.9;
    setZoom((z) => Math.max(0.45, Math.min(4.2, Number((z * factor).toFixed(2)))));
  };

  const resetView = () => {
    setHubPositions(buildDefaultPositions());
    setPan({ x: 0, y: 0 });
    setZoom(1);
    setSelectedAgent(null);
    setSearchQuery("");
  };

  const oryoPos = hubPositions.oryo ?? { x: 430, y: 290 };
  const geniffyPos = hubPositions.geniffy ?? { x: 640, y: 290 };

  return (
    <Card className="overflow-hidden">
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <CardTitle className="flex items-center gap-2">
              <ShareNetwork className="h-4 w-4 text-amber-400" weight="duotone" />
              Interactive Neural Memory Graph (ORYO ↔ Geniffy)
            </CardTitle>
            <CardDescription>
              Drag any hub, scroll to zoom, drag canvas to pan, or hover any memory node to inspect it.
            </CardDescription>
          </div>
          <div className="flex items-center gap-2">
            <Badge variant="default">{totalMemories} nodes</Badge>
            <Badge variant="default">{totalEdges} edges</Badge>
          </div>
        </div>
      </CardHeader>
      <CardContent className="p-0">
        <div className="relative w-full overflow-hidden border-t border-border bg-[#05080f]">
          {/* Left Obsidian Sidebar HUD */}
          <div className="pointer-events-auto absolute left-3 top-3 z-10 hidden w-56 rounded-lg border border-slate-800/90 bg-[#0b101b]/92 p-2.5 text-[11px] shadow-xl backdrop-blur sm:block">
            <div className="relative mb-2">
              <MagnifyingGlass className="pointer-events-none absolute left-2 top-2 h-3.5 w-3.5 text-slate-500" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search memories..."
                className="w-full rounded border border-slate-800 bg-[#060911] py-1 pl-7 pr-2 font-mono text-[11px] text-slate-200 placeholder:text-slate-500 focus:border-amber-500/60 focus:outline-none"
              />
            </div>

            <div className="mb-1 flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-slate-400">
              <span>Groups</span>
              {(selectedAgent || searchQuery) && (
                <button
                  type="button"
                  onClick={() => {
                    setSelectedAgent(null);
                    setSearchQuery("");
                  }}
                  className="text-amber-400 hover:underline"
                >
                  clear
                </button>
              )}
            </div>

            <div className="space-y-1">
              {AGENT_HUBS.map((ag) => {
                const count = contributions?.agents?.[ag.key]?.memories ?? 0;
                const isSelected = selectedAgent === ag.key;
                const isDim = selectedAgent !== null && !isSelected;
                return (
                  <button
                    key={ag.key}
                    type="button"
                    onClick={() => setSelectedAgent(isSelected ? null : ag.key)}
                    className={`flex w-full items-center justify-between rounded px-1.5 py-0.5 text-left font-mono transition ${
                      isSelected
                        ? "bg-slate-800 text-white"
                        : isDim
                          ? "opacity-45 hover:opacity-80"
                          : "text-slate-200 hover:bg-slate-800/60"
                    }`}
                  >
                    <span className="flex items-center gap-1.5">
                      <span
                        className="inline-block h-2.5 w-2.5 rounded-full"
                        style={{ backgroundColor: ag.color, boxShadow: `0 0 8px ${ag.color}` }}
                      />
                      {ag.label}
                    </span>
                    <span className="text-slate-400">{count}</span>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Top-Right Zoom & Reset Controls */}
          <div className="pointer-events-auto absolute right-3 top-3 z-10 flex items-center gap-1 rounded-lg border border-slate-800/90 bg-[#0b101b]/92 p-1 font-mono text-[11px] text-slate-300 shadow-xl backdrop-blur">
            <button
              type="button"
              onClick={() => setZoom((z) => Math.min(4.2, Number((z * 1.2).toFixed(2))))}
              title="Zoom in"
              className="rounded p-1.5 hover:bg-slate-800 hover:text-white"
            >
              <Plus className="h-3.5 w-3.5" />
            </button>
            <span className="min-w-[42px] text-center text-[10px] text-slate-400">
              {Math.round(zoom * 100)}%
            </span>
            <button
              type="button"
              onClick={() => setZoom((z) => Math.max(0.45, Number((z * 0.85).toFixed(2))))}
              title="Zoom out"
              className="rounded p-1.5 hover:bg-slate-800 hover:text-white"
            >
              <Minus className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={resetView}
              title="Reset layout & zoom"
              className="flex items-center gap-1 rounded px-2 py-1 text-[10px] text-amber-300 hover:bg-slate-800"
            >
              <ArrowsOutCardinal className="h-3.5 w-3.5" />
              Reset
            </button>
          </div>

          {/* Bottom-Right Live Node Inspector Tooltip */}
          <div className="pointer-events-none absolute bottom-3 right-3 z-10 max-w-sm rounded-lg border border-slate-800/90 bg-[#0b101b]/92 px-3 py-2 font-mono text-[11px] text-slate-300 shadow-xl backdrop-blur">
            {hoveredNode ? (
              <div className="space-y-0.5">
                <div className="flex items-center gap-2 text-[10px]">
                  <span className="text-amber-300 font-semibold">
                    {hoveredNode.id > 0 ? `#${hoveredNode.id}` : "HUB"}
                  </span>
                  <span className="uppercase text-slate-400">{hoveredNode.agent}</span>
                  <span className="rounded bg-slate-800 px-1.5 py-0.2 text-[9px] text-emerald-300">
                    {hoveredNode.kind}
                  </span>
                </div>
                <div className="truncate text-slate-100">{hoveredNode.title}</div>
              </div>
            ) : (
              <div className="text-[10px] text-slate-400">
                Space: <span className="text-emerald-400">{spaceName}</span> · Drag hubs or scroll to zoom
              </div>
            )}
          </div>

          <svg
            ref={svgRef}
            viewBox="0 0 1040 580"
            onWheel={handleWheel}
            onPointerMove={handlePointerMove}
            onPointerUp={handlePointerUp}
            onPointerLeave={handlePointerUp}
            onPointerDown={(e) => {
              if ((e.target as Element).getAttribute("data-hub")) return;
              dragState.current = {
                type: "pan",
                startX: e.clientX,
                startY: e.clientY,
                origPanX: pan.x,
                origPanY: pan.y,
              };
            }}
            className="h-[540px] w-full cursor-grab select-none active:cursor-grabbing"
            role="img"
            aria-label="Interactive Obsidian-style Neural Memory Graph"
          >
            <defs>
              <radialGradient id="obsidian-aura" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stopColor="#fbbf24" stopOpacity="0.18" />
                <stop offset="55%" stopColor="#6366f1" stopOpacity="0.06" />
                <stop offset="100%" stopColor="#05080f" stopOpacity="0" />
              </radialGradient>
              <filter id="obsidian-glow" x="-50%" y="-50%" width="200%" height="200%">
                <feGaussianBlur stdDeviation="2.5" result="blur" />
                <feMerge>
                  <feMergeNode in="blur" />
                  <feMergeNode in="SourceGraphic" />
                </feMerge>
              </filter>
            </defs>

            <g
              transform={`translate(${520 + pan.x}, ${290 + pan.y}) scale(${zoom}) translate(-520, -290)`}
            >
              <circle cx={oryoPos.x} cy={oryoPos.y} r="310" fill="url(#obsidian-aura)" />

              {/* Synapse mesh between agent hubs */}
              {SYNAPSE_PAIRS.map(([aKey, bKey]) => {
                const a = hubPositions[aKey]!;
                const b = hubPositions[bKey]!;
                return (
                  <line
                    key={`${aKey}-${bKey}`}
                    x1={a.x}
                    y1={a.y}
                    x2={b.x}
                    y2={b.y}
                    stroke="#1e293b"
                    strokeWidth={1 / zoom}
                    strokeDasharray="3 5"
                    opacity={selectedAgent || queryLower ? 0.2 : 0.55}
                  />
                );
              })}

              {/* Memory-to-hub edges */}
              {satNodes.map((node, idx) => {
                const hub = hubPositions[node.agentKey]!;
                const matchesSearch =
                  !queryLower ||
                  node.title.toLowerCase().includes(queryLower) ||
                  node.agentKey.toLowerCase().includes(queryLower) ||
                  String(node.id).includes(queryLower);
                const matchesAgent = !selectedAgent || selectedAgent === node.agentKey;
                const active = matchesSearch && matchesAgent;
                const isHovered = hoveredNode?.id === node.id;

                return (
                  <line
                    key={`e-${node.agentKey}-${node.id}-${idx}`}
                    x1={hub.x}
                    y1={hub.y}
                    x2={hub.x + node.dx}
                    y2={hub.y + node.dy}
                    stroke={isHovered ? "#fde68a" : node.color}
                    strokeWidth={(isHovered ? 1.8 : 0.75) / Math.sqrt(zoom)}
                    opacity={isHovered ? 0.95 : active ? 0.34 : 0.05}
                  />
                );
              })}

              {/* Agent hubs -> ORYO & GENIFFY */}
              {AGENT_HUBS.map((ag) => {
                const pos = hubPositions[ag.key]!;
                const dimmed = selectedAgent !== null && selectedAgent !== ag.key;
                return (
                  <g key={`link-${ag.key}`} opacity={dimmed ? 0.16 : 0.82}>
                    <line
                      x1={pos.x}
                      y1={pos.y}
                      x2={oryoPos.x}
                      y2={oryoPos.y}
                      stroke={ag.color}
                      strokeWidth={1.8 / Math.sqrt(zoom)}
                    />
                    <line
                      x1={pos.x}
                      y1={pos.y}
                      x2={geniffyPos.x}
                      y2={geniffyPos.y}
                      stroke="#34d399"
                      strokeWidth={1 / Math.sqrt(zoom)}
                      strokeDasharray="4 4"
                      opacity="0.45"
                    />
                  </g>
                );
              })}

              {/* Memory satellite nodes */}
              {satNodes.map((node, idx) => {
                const hub = hubPositions[node.agentKey]!;
                const nx = hub.x + node.dx;
                const ny = hub.y + node.dy;
                const matchesSearch =
                  !queryLower ||
                  node.title.toLowerCase().includes(queryLower) ||
                  node.agentKey.toLowerCase().includes(queryLower) ||
                  String(node.id).includes(queryLower);
                const matchesAgent = !selectedAgent || selectedAgent === node.agentKey;
                const active = matchesSearch && matchesAgent;
                const isHovered = hoveredNode?.id === node.id;

                const fill =
                  node.kind === "dead_end"
                    ? "#fb7185"
                    : node.kind === "fix"
                      ? "#f8fafc"
                      : node.color;

                return (
                  <g
                    key={`n-${node.agentKey}-${node.id}-${idx}`}
                    onPointerEnter={() =>
                      setHoveredNode({
                        id: node.id,
                        title: node.title,
                        agent: node.agentKey,
                        kind: node.kind,
                      })
                    }
                    onPointerLeave={() => setHoveredNode(null)}
                    className="cursor-pointer"
                  >
                    <circle
                      cx={nx}
                      cy={ny}
                      r={(isHovered ? 5.2 : node.kind === "memory" ? 2.5 : 3.2) / Math.sqrt(zoom)}
                      fill={fill}
                      stroke={isHovered ? "#fde68a" : node.color}
                      strokeWidth={(isHovered ? 1.8 : node.kind === "memory" ? 0 : 1) / Math.sqrt(zoom)}
                      opacity={isHovered ? 1 : active ? 0.92 : 0.08}
                    />
                  </g>
                );
              })}

              {/* Draggable Core & Agent Hubs */}
              {/* Central ORYO <-> GENIFFY bridge rendered above memory dots so connection is unmistakable */}
              <line
                x1={oryoPos.x}
                y1={oryoPos.y}
                x2={geniffyPos.x}
                y2={geniffyPos.y}
                stroke="#fbbf24"
                strokeWidth={4 / Math.sqrt(zoom)}
                filter="url(#obsidian-glow)"
              />
              {HUB_SPECS.map((hub) => {
                const pos = hubPositions[hub.key]!;
                const isCore = hub.role === "core";
                const count =
                  hub.key === "oryo"
                    ? totalMemories
                    : hub.key === "geniffy"
                      ? totalMemories
                      : contributions?.agents?.[hub.key]?.memories ?? 0;
                const dimmed =
                  !isCore && selectedAgent !== null && selectedAgent !== hub.key;
                const r = isCore ? 13 : 9.5;
                const labelY = pos.y < 290 ? pos.y - (r + 8) : pos.y + (r + 16);

                return (
                  <g
                    key={hub.key}
                    data-hub={hub.key}
                    opacity={dimmed ? 0.25 : 1}
                    className="cursor-grab active:cursor-grabbing"
                    onPointerDown={(e) => {
                      e.stopPropagation();
                      dragState.current = {
                        type: "hub",
                        key: hub.key,
                        startX: e.clientX,
                        startY: e.clientY,
                        origX: pos.x,
                        origY: pos.y,
                      };
                    }}
                    onClick={() => {
                      if (!isCore) {
                        setSelectedAgent(selectedAgent === hub.key ? null : hub.key);
                      }
                    }}
                    onPointerEnter={() =>
                      setHoveredNode({
                        id: 0,
                        title: isCore
                          ? `${hub.label} — ${totalMemories} shared memories`
                          : `${hub.label} cluster (${count} memories)`,
                        agent: hub.key,
                        kind: isCore ? "core hub" : "agent hub",
                      })
                    }
                    onPointerLeave={() => setHoveredNode(null)}
                  >
                    <circle
                      data-hub={hub.key}
                      cx={pos.x}
                      cy={pos.y}
                      r={r * 1.7}
                      fill={hub.color}
                      opacity="0.18"
                    />
                    <circle
                      data-hub={hub.key}
                      cx={pos.x}
                      cy={pos.y}
                      r={r}
                      fill={hub.color}
                      stroke="#05080f"
                      strokeWidth="2.2"
                      filter="url(#obsidian-glow)"
                    />
                    <text
                      data-hub={hub.key}
                      x={pos.x}
                      y={labelY}
                      textAnchor="middle"
                      fill="#f8fafc"
                      fontSize={12 / Math.sqrt(zoom)}
                      fontWeight="700"
                      fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace"
                    >
                      {isCore ? (hub.key === "oryo" ? "◆ ORYO" : "◈ GENIFFY") : `${hub.label} (${count})`}
                    </text>
                  </g>
                );
              })}
            </g>
          </svg>
        </div>
      </CardContent>
    </Card>
  );
}
