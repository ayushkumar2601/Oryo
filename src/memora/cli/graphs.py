"""Braille line charts, sparklines, vertical bar charts, and side-by-side layout helpers."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .ui import (
    RGB_MUTED,
    RGB_WHITE,
    style,
    use_color,
    visible_len,
)

# Standard Unicode Braille 2x4 dot bitmask: row 0..3, col 0..1 -> bit value.
_BRAILLE_BITS: tuple[tuple[int, int], ...] = (
    (0x01, 0x08),
    (0x02, 0x10),
    (0x04, 0x20),
    (0x40, 0x80),
)

_SPARK_CHARS = "▁▂▃▄▅▆▇█"


@dataclass(frozen=True)
class LineSeries:
    """Data series for a Braille multi-line chart."""

    name: str
    values: Sequence[float]
    rgb: tuple[int, int, int]


@dataclass(frozen=True)
class BarItem:
    """Single column in a vertical bar chart."""

    label: str
    value: int
    rgb: tuple[int, int, int]


def sparkline(
    values: Sequence[float],
    *,
    rgb: tuple[int, int, int],
    max_val: float | None = None,
) -> str:
    """Render compact Unicode block sparkline (`▁▂▃▄▅▆▇█`)."""
    if not values:
        return ""
    lo = min(values)
    hi = max(values) if max_val is None else max_val
    if abs(hi - lo) < 1e-9:
        glyph = _SPARK_CHARS[-1] if hi > 0 else _SPARK_CHARS[0]
        return style(glyph * len(values), rgb=rgb, color=use_color())
    span = hi - lo
    glyphs: list[str] = []
    for val in values:
        norm = max(0.0, min(1.0, (val - lo) / span))
        idx = int(round(norm * (len(_SPARK_CHARS) - 1)))
        glyphs.append(_SPARK_CHARS[idx])
    return style("".join(glyphs), rgb=rgb, color=use_color())


def tick_gauge(
    ratio: float,
    *,
    width: int = 24,
    rgb: tuple[int, int, int],
) -> str:
    """Render sampler-inspired crisp vertical tick bar gauge (`|||||||||||`)."""
    clamped = max(0.0, min(1.0, ratio))
    filled = int(round(clamped * width))
    empty = width - filled
    color = use_color()
    return (
        style("|" * filled, rgb=rgb, bold=True, color=color)
        + style("·" * empty, rgb=RGB_MUTED, dim=True, color=color)
    )


def _bresenham(x0: int, y0: int, x1: int, y1: int) -> list[tuple[int, int]]:
    points: list[tuple[int, int]] = []
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        points.append((x0, y0))
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy
    return points


def braille_multiline_chart(
    series_list: Sequence[LineSeries],
    *,
    width: int = 44,
    height: int = 7,
    y_max: float = 100.0,
    y_min: float = 0.0,
    y_unit: str = "%",
    x_left: str = "S1",
    x_right: str = "S12",
) -> list[str]:
    """Render a crisp 2x4 subpixel Unicode Braille multi-series line graph."""
    px_w = width * 2
    px_h = height * 4
    bits: list[list[int]] = [[0] * width for _ in range(height)]
    owners: list[list[tuple[int, int, int] | None]] = [[None] * width for _ in range(height)]

    span = max(1e-9, y_max - y_min)
    for series in series_list:
        vals = series.values
        if len(vals) < 2:
            continue
        pts: list[tuple[int, int]] = []
        for idx, val in enumerate(vals):
            x = int(round(idx / (len(vals) - 1) * (px_w - 1)))
            norm_y = max(0.0, min(1.0, (val - y_min) / span))
            y = int(round((1.0 - norm_y) * (px_h - 1)))
            pts.append((x, y))

        for (x0, y0), (x1, y1) in zip(pts, pts[1:], strict=False):
            for px, py in _bresenham(x0, y0, x1, y1):
                cx = max(0, min(width - 1, px // 2))
                cy = max(0, min(height - 1, py // 4))
                dx = px % 2
                dy = py % 4
                bits[cy][cx] |= _BRAILLE_BITS[dy][dx]
                owners[cy][cx] = series.rgb

    color = use_color()
    lines: list[str] = []
    for row in range(height):
        val_at_row = y_max - (row / max(1, height - 1)) * span
        axis_label = f"{int(round(val_at_row)):>3}{y_unit}"
        sep = style("│", rgb=RGB_MUTED, dim=True, color=color)

        row_chars: list[str] = []
        for col in range(width):
            b = bits[row][col]
            if b == 0:
                row_chars.append(" ")
            else:
                glyph = chr(0x2800 + b)
                rgb = owners[row][col]
                row_chars.append(style(glyph, rgb=rgb, color=color))
        lines.append(f"{style(axis_label, rgb=RGB_MUTED, color=color)}{sep}{''.join(row_chars)}")

    axis_base = style("    └" + "─" * width, rgb=RGB_MUTED, dim=True, color=color)
    lines.append(axis_base)
    gap = max(1, width - len(x_left) - len(x_right))
    lines.append(
        "     "
        + style(x_left, rgb=RGB_MUTED, color=color)
        + (" " * gap)
        + style(x_right, rgb=RGB_MUTED, color=color)
    )
    return lines


def vertical_bar_chart(
    bars: Sequence[BarItem],
    *,
    height: int = 5,
    col_width: int = 6,
) -> list[str]:
    """Render a vertical column bar chart matching termui/sampler widgets."""
    if not bars:
        return []
    max_val = max(1, *(b.value for b in bars))
    color = use_color()

    bar_heights = [max(1 if b.value > 0 else 0, round((b.value / max_val) * height)) for b in bars]

    rows: list[str] = []
    # Top row with exact numeric labels directly above each column's height.
    for level in range(height, 0, -1):
        cells: list[str] = []
        for b, h in zip(bars, bar_heights, strict=False):
            if h >= level:
                block = "████"
                pad_left = (col_width - len(block)) // 2
                pad_right = col_width - len(block) - pad_left
                cells.append(
                    (" " * pad_left)
                    + style(block, rgb=b.rgb, color=color)
                    + (" " * pad_right)
                )
            else:
                cells.append(" " * col_width)
        rows.append(" ".join(cells))

    val_line = " ".join(
        style(f"{b.value:^{col_width}}", rgb=RGB_WHITE, bold=True, color=color) for b in bars
    )
    sep_line = style("─" * (len(bars) * (col_width + 1) - 1), rgb=RGB_MUTED, dim=True, color=color)
    lbl_line = " ".join(
        style(f"{b.label[:col_width]:^{col_width}}", rgb=RGB_MUTED, color=color) for b in bars
    )
    return [val_line, *rows, sep_line, lbl_line]


def hstack_panels(left_block: str, right_block: str, *, gap: int = 2) -> str:
    """Place two rendered panels side-by-side cleanly preserving ANSI alignment."""
    left_lines = left_block.splitlines()
    right_lines = right_block.splitlines()
    left_w = max((visible_len(line) for line in left_lines), default=0)
    right_w = max((visible_len(line) for line in right_lines), default=0)
    total_rows = max(len(left_lines), len(right_lines))
    spacer = " " * gap

    merged: list[str] = []
    for i in range(total_rows):
        left_line = left_lines[i] if i < len(left_lines) else ""
        right_line = right_lines[i] if i < len(right_lines) else ""
        l_pad = " " * max(0, left_w - visible_len(left_line))
        r_pad = " " * max(0, right_w - visible_len(right_line))
        merged.append(f"{left_line}{l_pad}{spacer}{right_line}{r_pad}")
    return "\n".join(merged)
