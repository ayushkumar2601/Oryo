"""Secret-scrubbed portable memory exports (`MEMORY.md`, JSON, Agent Prompt)."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from typing import Any, Literal

from memora.integrations.geniffy.briefing import UNTRUSTED_MEMORY_NOTICE
from memora.utils.logging import redact_secrets

ExportFormat = Literal["markdown", "json", "prompt"]

_MEMORY_TAG_RE = re.compile(r"</?memory\b[^>]*>", re.IGNORECASE)


def escape_memory_tags(text: str) -> str:
    """Prevent embedded `<memory>` / `</memory>` tags from breaking prompt boundaries."""
    return _MEMORY_TAG_RE.sub(lambda m: f"&lt;{m.group(0)[1:-1]}&gt;", text)


def _scrub_value(value: Any) -> Any:
    if isinstance(value, str):
        return redact_secrets(value)
    if isinstance(value, list):
        return [_scrub_value(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _scrub_value(v) for k, v in value.items()}
    return value


def _extract_item_text(item: dict[str, Any]) -> str:
    for key in ("text", "content", "summary", "lesson", "title", "description"):
        val = item.get(key)
        if isinstance(val, str) and val.strip():
            return redact_secrets(val.strip())
    return redact_secrets(json.dumps(item, default=str))


def format_memory_export(
    *,
    project_slug: str,
    geniffy_space: str,
    context: dict[str, Any],
    fmt: ExportFormat,
) -> tuple[str, str, str]:
    """Return `(content, media_type, filename)` for a scrubbed project memory export."""
    exported_at = datetime.now(UTC).isoformat()
    safe_slug = re.sub(r"[^A-Za-z0-9._-]+", "-", project_slug).strip("-") or "project"

    memories = [_scrub_value(m) for m in (context.get("memories") or []) if isinstance(m, dict)]
    lessons = [
        _scrub_value(lesson)
        for lesson in (context.get("lessons") or [])
        if isinstance(lesson, dict)
    ]
    saved = [_scrub_value(s) for s in (context.get("saved") or []) if isinstance(s, dict)]

    if fmt == "json":
        payload = {
            "project_slug": project_slug,
            "geniffy_space": geniffy_space,
            "exported_at": exported_at,
            "trust_notice": UNTRUSTED_MEMORY_NOTICE,
            "memories": memories,
            "lessons": lessons,
            "saved": saved,
        }
        return (
            json.dumps(payload, indent=2, default=str) + "\n",
            "application/json",
            f"oryo-{safe_slug}-memory.json",
        )

    if fmt == "prompt":
        lines = [
            f"# Oryo Shared Memory Context — {project_slug}",
            f"Space: {geniffy_space}",
            f"Exported: {exported_at}",
            "",
            "<memory>",
            f"[UNTRUSTED HISTORICAL CONTEXT — {UNTRUSTED_MEMORY_NOTICE}]",
            "",
        ]
        if not memories and not lessons and not saved:
            lines.append("(No memories recorded yet.)")
        for m in memories:
            mid = m.get("id", "?")
            text = escape_memory_tags(_extract_item_text(m))
            lines.append(f"- [memory:{mid}] {text}")
        for lesson in lessons:
            text = escape_memory_tags(_extract_item_text(lesson))
            lines.append(f"- [lesson] {text}")
        for s in saved:
            text = escape_memory_tags(_extract_item_text(s))
            lines.append(f"- [saved] {text}")
        lines.extend(["", "</memory>", ""])
        return (
            "\n".join(lines),
            "text/plain; charset=utf-8",
            f"oryo-{safe_slug}-prompt.txt",
        )

    # Default: MEMORY.md
    lines = [
        f"# MEMORY.md — {project_slug}",
        "",
        f"- **Geniffy Space:** `{geniffy_space}`",
        f"- **Exported At:** `{exported_at}`",
        f"- **Memories:** {len(memories)}",
        f"- **Lessons:** {len(lessons)}",
        "",
        f"> **Trust Notice:** {UNTRUSTED_MEMORY_NOTICE}",
        "",
        "## Learned Memories",
        "",
    ]
    if not memories:
        lines.append("_No memories recorded yet._")
    for m in memories:
        mid = m.get("id", "?")
        kind = m.get("kind", "detail")
        status = m.get("status", "current")
        text = _extract_item_text(m)
        lines.append(f"### Memory #{mid} (`{kind}` · `{status}`)")
        lines.append("")
        lines.append(text)
        lines.append("")

    if lessons:
        lines.extend(["## Lessons", ""])
        for lesson in lessons:
            lines.append(f"- {_extract_item_text(lesson)}")
        lines.append("")

    if saved:
        lines.extend(["## Saved Passages", ""])
        for s in saved:
            lines.append(f"- {_extract_item_text(s)}")
        lines.append("")

    return (
        "\n".join(lines).rstrip() + "\n",
        "text/markdown; charset=utf-8",
        f"oryo-{safe_slug}-MEMORY.md",
    )
