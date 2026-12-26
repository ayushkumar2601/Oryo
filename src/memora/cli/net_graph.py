"""24-bit ANSI Braille neural-network constellation graph for `oryo net`."""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass

from memora.config.settings import load_settings
from memora.core.exceptions import MemoraError
from memora.integrations.geniffy.client import GeniffyClientWrapper
from memora.integrations.geniffy.operations import detect_agent_from_memory

from .graphs import _BRAILLE_BITS, _bresenham
from .telemetry import _DISPLAY_NAMES, AGENT_BRAND_COLORS
from .ui import (
    RGB_CYAN,
    RGB_MUTED,
    RGB_RED,
    RGB_WHITE,
    render_panel,
    style,
    use_color,
)

RGB_DIM_EDGE = (68, 82, 102)
RGB_ORYO_GOLD = (251, 191, 36)
RGB_GENIFFY_EMERALD = (52, 211, 153)

_GOLDEN_ANGLE = math.pi * (3.0 - math.sqrt(5.0))


@dataclass(frozen=True)
class MemoryNode:
    """Single memory node attributed to an agent cluster."""

    memory_id: int
    agent_key: str
    kind_tag: str  # "fix" | "dead_end" | "memory"


def _classify_memory(text: str, source_title: str | None) -> str:
    lower = f"{source_title or ''}\n{text}".lower()
    if (
        "failed_attempt" in lower
        or "dead end" in lower
        or "dead_end" in lower
        or "blocked" in lower
    ):
        return "dead_end"
    if "verified_fix" in lower or "fix:" in lower or "resolved" in lower:
        return "fix"
    return "memory"


class _ColorBrailleCanvas:
    """2x4 Braille subpixel canvas with per-cell foreground RGB blending."""

    def __init__(self, width_cells: int, height_cells: int) -> None:
        self.width_cells = width_cells
        self.height_cells = height_cells
        self.px_w = width_cells * 2
        self.px_h = height_cells * 4
        self._bits = [[0] * width_cells for _ in range(height_cells)]
        self._rgb: list[list[tuple[int, int, int] | None]] = [
            [None] * width_cells for _ in range(height_cells)
        ]
        self._priority = [[0] * width_cells for _ in range(height_cells)]
        self._labels: dict[tuple[int, int], tuple[str, tuple[int, int, int], bool]] = {}

    def plot(
        self,
        px: int,
        py: int,
        rgb: tuple[int, int, int],
        *,
        priority: int = 1,
    ) -> None:
        if not (0 <= px < self.px_w and 0 <= py < self.px_h):
            return
        cx, cy = px // 2, py // 4
        bx, by = px % 2, py % 4
        self._bits[cy][cx] |= _BRAILLE_BITS[by][bx]
        if priority >= self._priority[cy][cx]:
            self._rgb[cy][cx] = rgb
            self._priority[cy][cx] = priority

    def draw_line(
        self,
        x0: int,
        y0: int,
        x1: int,
        y1: int,
        rgb: tuple[int, int, int],
        *,
        priority: int = 1,
        step: int = 1,
    ) -> None:
        pts = _bresenham(x0, y0, x1, y1)
        for idx, (px, py) in enumerate(pts):
            if step > 1 and idx % step != 0:
                continue
            self.plot(px, py, rgb, priority=priority)

    def draw_dot(
        self,
        cx_px: int,
        cy_px: int,
        radius_px: int,
        rgb: tuple[int, int, int],
        *,
        priority: int = 3,
    ) -> None:
        r2 = radius_px * radius_px
        for dy in range(-radius_px, radius_px + 1):
            for dx in range(-radius_px, radius_px + 1):
                if dx * dx + dy * dy <= r2:
                    self.plot(cx_px + dx, cy_px + dy, rgb, priority=priority)

    def put_label(
        self,
        cell_x: int,
        cell_y: int,
        text: str,
        rgb: tuple[int, int, int],
        *,
        bold: bool = True,
    ) -> None:
        if 0 <= cell_y < self.height_cells:
            clamped_x = max(0, min(self.width_cells - len(text), cell_x))
            self._labels[(clamped_x, cell_y)] = (text, rgb, bold)

    def render_lines(self) -> list[str]:
        color = use_color()
        label_map: dict[int, list[tuple[int, str, tuple[int, int, int], bool]]] = defaultdict(list)
        for (lx, ly), (text, rgb, bold) in self._labels.items():
            label_map[ly].append((lx, text, rgb, bold))

        lines: list[str] = []
        for cy in range(self.height_cells):
            row_labels = sorted(label_map.get(cy, []), key=lambda item: item[0])
            overrides: dict[int, tuple[str, tuple[int, int, int], bool]] = {}
            for lx, text, rgb, bold in row_labels:
                for offset, ch in enumerate(text):
                    if 0 <= lx + offset < self.width_cells:
                        overrides[lx + offset] = (ch, rgb, bold)

            parts: list[str] = []
            for cx in range(self.width_cells):
                if cx in overrides:
                    ch, lrgb, lbold = overrides[cx]
                    parts.append(style(ch, rgb=lrgb, bold=lbold, color=color))
                    continue
                bits = self._bits[cy][cx]
                if bits == 0:
                    parts.append(" ")
                else:
                    glyph = chr(0x2800 + bits)
                    rgb = self._rgb[cy][cx] or RGB_MUTED
                    parts.append(style(glyph, rgb=rgb, color=color))
            lines.append("".join(parts))
        return lines


def _blend(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        int(c1[0] * (1.0 - t) + c2[0] * t),
        int(c1[1] * (1.0 - t) + c2[1] * t),
        int(c1[2] * (1.0 - t) + c2[2] * t),
    )


def fetch_neural_memory_nodes() -> tuple[str, list[MemoryNode], int]:
    """Fetch all memories from Geniffy and attribute each to an agent node."""
    settings = load_settings()
    space = settings.geniffy_project_space
    nodes: list[MemoryNode] = []
    total_scanned = 0
    wrapper = GeniffyClientWrapper(settings)
    try:
        raw_items = list(wrapper.client.memories.iter())
        total_scanned = len(raw_items)
        for item in raw_items:
            text = str(getattr(item, "text", "") or "")
            source_title = getattr(item, "source_title", None)
            agent_key = detect_agent_from_memory(text, source_title) or "geniffy"
            mem_id = int(getattr(item, "id", 0) or 0)
            nodes.append(
                MemoryNode(
                    memory_id=mem_id,
                    agent_key=agent_key,
                    kind_tag=_classify_memory(text, source_title),
                )
            )
    finally:
        wrapper.close()
    return space, nodes, total_scanned


def render_neural_network_cli() -> str:
    """Render the full-space Oryo neural memory constellation in 24-bit ANSI Braille."""
    color = use_color()
    try:
        space, nodes, total_scanned = fetch_neural_memory_nodes()
    except MemoraError as exc:
        return style(f"oryo net: {exc}", rgb=RGB_RED, bold=True, color=color)

    width_cells = 104
    height_cells = 32
    canvas = _ColorBrailleCanvas(width_cells, height_cells)

    # Core hubs in subpixel space (208 x 128)
    oryo_px = (92, 64)
    geniffy_px = (120, 64)

    # 6 agent hubs arranged around ORYO <-> GENIFFY in an organic neural ring
    agent_positions: dict[str, tuple[int, int]] = {
        "codex": (44, 34),
        "claude": (50, 96),
        "antigravity": (162, 32),
        "kiro": (158, 96),
        "gemini": (106, 18),
        "local_llm": (106, 112),
    }

    by_agent: dict[str, list[MemoryNode]] = defaultdict(list)
    for node in nodes:
        by_agent[node.agent_key].append(node)

    # 1. Subtle background synapse mesh between neighboring hubs
    synapse_pairs = [
        ("codex", "gemini"),
        ("gemini", "antigravity"),
        ("antigravity", "kiro"),
        ("kiro", "local_llm"),
        ("local_llm", "claude"),
        ("claude", "codex"),
    ]
    for a_key, b_key in synapse_pairs:
        ax, ay = agent_positions[a_key]
        bx, by = agent_positions[b_key]
        canvas.draw_line(ax, ay, bx, by, (38, 48, 64), priority=0, step=3)

    # 2. Render every single memory as an edge + glowing satellite node
    edge_count = 1  # ORYO <-> GENIFFY bridge
    for agent_key, hub_pos in agent_positions.items():
        agent_rgb = AGENT_BRAND_COLORS[agent_key]
        edge_rgb = _blend(RGB_DIM_EDGE, agent_rgb, 0.42)
        agent_nodes = by_agent.get(agent_key, [])
        hx, hy = hub_pos

        # Link agent hub -> ORYO (and ORYO <-> GENIFFY)
        canvas.draw_line(
            hx,
            hy,
            oryo_px[0],
            oryo_px[1],
            _blend(RGB_ORYO_GOLD, agent_rgb, 0.6),
            priority=2,
        )
        edge_count += 1

        # Also link agent hub -> GENIFFY directly as faint dashed synapse
        canvas.draw_line(
            hx,
            hy,
            geniffy_px[0],
            geniffy_px[1],
            _blend(RGB_DIM_EDGE, RGB_GENIFFY_EMERALD, 0.3),
            priority=1,
            step=2,
        )

        # Distribute each memory node in a golden-angle phyllotaxis starburst
        n_count = len(agent_nodes)
        for idx, mem in enumerate(agent_nodes):
            angle = idx * _GOLDEN_ANGLE + (hash(agent_key) % 7)
            radius = 8.0 + 3.1 * math.sqrt(idx + 1)
            mx = int(round(hx + radius * math.cos(angle) * 1.15))
            my = int(round(hy + radius * math.sin(angle) * 0.88))
            mx = max(3, min(canvas.px_w - 4, mx))
            my = max(3, min(canvas.px_h - 4, my))

            canvas.draw_line(hx, hy, mx, my, edge_rgb, priority=1, step=2)
            edge_count += 1

            if mem.kind_tag == "dead_end":
                node_rgb = _blend(agent_rgb, RGB_RED, 0.45)
            elif mem.kind_tag == "fix":
                node_rgb = _blend(agent_rgb, RGB_WHITE, 0.35)
            else:
                node_rgb = agent_rgb

            dot_r = 1 if n_count > 15 else 2
            canvas.draw_dot(mx, my, dot_r, node_rgb, priority=3)

    # 3. Direct Geniffy-unattributed memories around GENIFFY hub
    geniffy_direct = by_agent.get("geniffy", [])
    for idx, _mem in enumerate(geniffy_direct):
        angle = idx * _GOLDEN_ANGLE
        radius = 7.0 + 2.5 * math.sqrt(idx + 1)
        mx = max(3, min(canvas.px_w - 4, int(round(geniffy_px[0] + radius * math.cos(angle)))))
        my = max(
            3,
            min(canvas.px_h - 4, int(round(geniffy_px[1] + radius * math.sin(angle) * 0.8))),
        )
        canvas.draw_line(
            geniffy_px[0],
            geniffy_px[1],
            mx,
            my,
            _blend(RGB_DIM_EDGE, RGB_GENIFFY_EMERALD, 0.45),
            priority=1,
            step=2,
        )
        canvas.draw_dot(mx, my, 1, RGB_GENIFFY_EMERALD, priority=3)
        edge_count += 1

    # 4. Draw central ORYO <-> GENIFFY bridge + hubs on top
    canvas.draw_line(
        oryo_px[0],
        oryo_px[1],
        geniffy_px[0],
        geniffy_px[1],
        RGB_ORYO_GOLD,
        priority=4,
    )
    canvas.draw_dot(oryo_px[0], oryo_px[1], 3, RGB_ORYO_GOLD, priority=5)
    canvas.draw_dot(geniffy_px[0], geniffy_px[1], 3, RGB_GENIFFY_EMERALD, priority=5)
    for agent_key, (hx, hy) in agent_positions.items():
        canvas.draw_dot(hx, hy, 2, AGENT_BRAND_COLORS[agent_key], priority=4)

    # 5. Overlay crisp hub labels
    canvas.put_label(oryo_px[0] // 2 - 3, oryo_px[1] // 4 - 1, "◆ ORYO", RGB_ORYO_GOLD)
    canvas.put_label(
        geniffy_px[0] // 2 - 4,
        geniffy_px[1] // 4 + 1,
        "◈ GENIFFY",
        RGB_GENIFFY_EMERALD,
    )
    for agent_key, (hx, hy) in agent_positions.items():
        cnt = len(by_agent.get(agent_key, []))
        name = _DISPLAY_NAMES[agent_key]
        label_str = f"● {name} ({cnt})"
        cx = hx // 2 - len(label_str) // 2
        cy = hy // 4 - 1 if hy < 64 else hy // 4 + 1
        canvas.put_label(cx, cy, label_str, AGENT_BRAND_COLORS[agent_key])

    panel_body = canvas.render_lines()
    legend_parts = []
    for key in ("claude", "kiro", "antigravity", "gemini", "codex", "local_llm"):
        cnt = len(by_agent.get(key, []))
        legend_parts.append(
            style(
                f"● {_DISPLAY_NAMES[key]}:{cnt}",
                rgb=AGENT_BRAND_COLORS[key],
                bold=True,
                color=color,
            )
        )
    panel_body.append("")
    panel_body.append("  " + "   ".join(legend_parts))
    panel_body.append(
        style(
            f"  Space: {space}  ·  Memories (Nodes): {total_scanned}  ·  "
            f"Synapse Edges: {edge_count}  ·  Router: ORYO <-> Geniffy Vault",
            rgb=RGB_MUTED,
            color=color,
        )
    )

    header = style(
        "  ◆ ORYO NEURAL MEMORY GRAPH  —  Live Multi-Agent Constellation via Geniffy",
        rgb=RGB_CYAN,
        bold=True,
        color=color,
    )
    outer = render_panel(
        f"ORYO NET · {total_scanned} MEMORIES · {edge_count} EDGES",
        panel_body,
        border_rgb=RGB_ORYO_GOLD,
        width=110,
    )
    return f"\n{header}\n{outer}"
