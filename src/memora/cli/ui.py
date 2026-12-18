"""Terminal UI styling, gradients, and btop-inspired panels for the Oryo CLI."""

from __future__ import annotations

import os
import re
import sys
from collections.abc import Sequence

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

_RESET = "\x1b[0m"
_BOLD = "\x1b[1m"
_DIM = "\x1b[2m"

# 24-bit palette inspired by cyber-telemetry TUIs (violet -> electric blue -> cyan)
RGB_CYAN = (34, 211, 238)
RGB_SKY = (56, 189, 248)
RGB_BLUE = (43, 139, 242)
RGB_VIOLET = (168, 85, 247)
RGB_MAGENTA = (232, 121, 249)
RGB_GREEN = (52, 211, 153)
RGB_AMBER = (251, 191, 36)
RGB_RED = (251, 113, 133)
RGB_MUTED = (148, 163, 184)
RGB_WHITE = (241, 245, 249)

_BANNER_LINES = (
    " ██████╗ ██████╗ ██╗   ██╗ ██████╗ ",
    "██╔═══██╗██╔══██╗╚██╗ ██╔╝██╔═══██╗",
    "██║   ██║██████╔╝ ╚████╔╝ ██║   ██║",
    "██║   ██║██╔══██╗  ╚██╔╝  ██║   ██║",
    "╚██████╔╝██║  ██║   ██║   ╚██████╔╝",
    " ╚═════╝ ╚═╝  ╚═╝   ╚═╝    ╚═════╝ ",
)


def use_color() -> bool:
    """Enable 24-bit color when writing to a TTY or when FORCE_COLOR is set."""
    if os.environ.get("NO_COLOR") or os.environ.get("ORYO_NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR", "").strip() in {"1", "true", "yes"}:
        return True
    return sys.stdout.isatty()


def _fg(rgb: tuple[int, int, int]) -> str:
    return f"\x1b[38;2;{rgb[0]};{rgb[1]};{rgb[2]}m"


def style(
    text: str,
    *,
    rgb: tuple[int, int, int] | None = None,
    bold: bool = False,
    dim: bool = False,
    color: bool | None = None,
) -> str:
    """Apply truecolor ANSI formatting when color output is enabled."""
    enabled = use_color() if color is None else color
    if not enabled:
        return text
    codes = ""
    if bold:
        codes += _BOLD
    if dim:
        codes += _DIM
    if rgb is not None:
        codes += _fg(rgb)
    return f"{codes}{text}{_RESET}" if codes else text


def visible_len(text: str) -> int:
    """Return display width ignoring ANSI escape sequences."""
    return len(_ANSI_RE.sub("", text))


def _lerp_rgb(
    a: tuple[int, int, int],
    b: tuple[int, int, int],
    t: float,
) -> tuple[int, int, int]:
    return (
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
        int(a[2] + (b[2] - a[2]) * t),
    )


def render_gradient_banner(*, version: str, subtitle: str | None = None) -> str:
    """Render the multi-stop gradient ORYO block banner and status subtitle."""
    color = use_color()
    out_lines: list[str] = [""]
    total_rows = max(1, len(_BANNER_LINES) - 1)
    for row_idx, raw in enumerate(_BANNER_LINES):
        if not color:
            out_lines.append(f"  {raw}")
            continue
        t_row = row_idx / total_rows
        # Sweep from violet/magenta on top-left to electric blue & cyan on bottom-right.
        chars: list[str] = ["  "]
        width = max(1, len(raw) - 1)
        for col_idx, ch in enumerate(raw):
            if ch == " ":
                chars.append(" ")
                continue
            t = min(1.0, (col_idx / width) * 0.65 + t_row * 0.35)
            rgb = (
                _lerp_rgb(RGB_MAGENTA, RGB_BLUE, t * 2.0)
                if t < 0.5
                else _lerp_rgb(RGB_BLUE, RGB_CYAN, (t - 0.5) * 2.0)
            )
            chars.append(f"{_fg(rgb)}{ch}")
        chars.append(_RESET)
        out_lines.append("".join(chars))

    badge = style(f"ORYO CLI v{version}", rgb=RGB_WHITE, bold=True, color=color)
    sep = style(" — ", rgb=RGB_MUTED, color=color)
    tag = style(
        subtitle or "Shared Persistent Memory Control Plane for Coding Agents",
        rgb=RGB_SKY,
        color=color,
    )
    out_lines.append(f"  {style('◆', rgb=RGB_MAGENTA, bold=True, color=color)} {badge}{sep}{tag}")
    engine = (
        f"  {style('Engine:', rgb=RGB_MUTED, color=color)} "
        f"{style('Geniffy Space + stdio MCP', rgb=RGB_GREEN, color=color)} "
        f"{style('|', rgb=RGB_MUTED, dim=True, color=color)} "
        f"{style('Clients:', rgb=RGB_MUTED, color=color)} "
        f"{style('Kiro · Antigravity · Gemini CLI · Claude · Codex', rgb=RGB_CYAN, color=color)}"
    )
    out_lines.append(engine)
    out_lines.append("")
    return "\n".join(out_lines)


def render_panel(
    title: str,
    rows: Sequence[str],
    *,
    border_rgb: tuple[int, int, int] = RGB_BLUE,
    width: int = 78,
) -> str:
    """Render a btop-inspired rounded Unicode box panel around pre-formatted rows."""
    color = use_color()
    inner_width = max(width, *(visible_len(r) + 2 for r in rows), visible_len(title) + 8)
    bar_len = max(2, inner_width - len(title) - 3)

    top = (
        style("╭─ ", rgb=border_rgb, color=color)
        + style(title, rgb=RGB_WHITE, bold=True, color=color)
        + style(" " + "─" * bar_len + "╮", rgb=border_rgb, color=color)
    )
    bot = style("╰" + "─" * inner_width + "╯", rgb=border_rgb, color=color)

    body: list[str] = [top]
    left_edge = style("│", rgb=border_rgb, color=color)
    right_edge = style("│", rgb=border_rgb, color=color)
    for row in rows:
        pad = max(0, inner_width - visible_len(row) - 2)
        body.append(f"{left_edge} {row}{' ' * pad} {right_edge}")
    body.append(bot)
    return "\n".join(body)


def status_pill(label: str, *, tone: str = "ok") -> str:
    """Format a compact status indicator badge."""
    rgb = {
        "ok": RGB_GREEN,
        "warn": RGB_AMBER,
        "bad": RGB_RED,
        "info": RGB_CYAN,
        "muted": RGB_MUTED,
    }.get(tone, RGB_MUTED)
    glyph = {
        "ok": "✓",
        "warn": "▲",
        "bad": "✕",
        "info": "●",
        "muted": "○",
    }.get(tone, "•")
    return style(f"{glyph} {label}", rgb=rgb, bold=(tone in {"ok", "bad"}), color=use_color())


def progress_bar(ratio: float, *, width: int = 16) -> str:
    """Render a vibrant Unicode progress bar."""
    clamped = max(0.0, min(1.0, ratio))
    filled = int(round(clamped * width))
    empty = width - filled
    color = use_color()
    fill_rgb = RGB_GREEN if clamped >= 0.75 else (RGB_AMBER if clamped >= 0.4 else RGB_RED)
    return (
        style("█" * filled, rgb=fill_rgb, color=color)
        + style("░" * empty, rgb=RGB_MUTED, dim=True, color=color)
    )
