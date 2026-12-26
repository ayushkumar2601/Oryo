"""PR & diff dead-end guardrail (`oryo check` / `memora_check_diff`)."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from memora.core.exceptions import WorkflowValidationError
from memora.core.models import DiffCheckResult, DiffWarning
from memora.integrations.geniffy.operations import MemoryItem

MAX_DIFF_BYTES = 64 * 1024

_FILES_AFFECTED_RE = re.compile(r"(?im)^Files Affected:\s*(.+?)\s*$")
_TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{3,}")
_STOP_WORDS = frozenset({
    "this", "that", "with", "from", "have", "were", "been", "into", "when", "then",
    "than", "also", "only", "does", "didn", "failed", "attempt", "error", "none",
    "true", "false", "null", "return", "import", "class", "async", "await", "const",
    "function", "project", "session", "agent", "category", "confidence", "timestamp",
    "files", "affected", "finding", "evidence", "stale", "invalidated", "memory",
    "dead", "ends", "broken", "fix", "code", "file", "line", "test", "tests",
    "python", "pytest", "because", "using", "used", "after", "before", "should",
    "would", "could", "there", "their", "about", "which", "while", "where",
    "caused", "issue", "change", "changed", "instead", "still", "always", "never",
    "self", "dict", "list", "str", "int", "float", "bool", "pass", "else", "elif",
})


@dataclass(frozen=True)
class ParsedDiff:
    """Extracted changed files and added lines from a unified git diff."""

    files: list[str]
    added_lines: list[str]


def parse_unified_diff(diff_text: str) -> ParsedDiff:
    """Parse changed file paths and added lines (ignoring deleted lines and headers)."""
    encoded_size = len(diff_text.encode("utf-8"))
    if encoded_size > MAX_DIFF_BYTES:
        raise WorkflowValidationError(
            f"Diff exceeds {MAX_DIFF_BYTES // 1024} KB limit ({encoded_size} bytes)."
        )

    files: list[str] = []
    seen_files: set[str] = set()
    added_lines: list[str] = []

    for raw_line in diff_text.splitlines():
        if raw_line.startswith("+++ "):
            target = raw_line[4:].strip()
            if target == "/dev/null":
                continue
            if target.startswith("b/"):
                target = target[2:]
            if target and target not in seen_files:
                seen_files.add(target)
                files.append(target)
            continue
        if raw_line.startswith(("--- ", "@@ ", "diff --git ", "index ")):
            continue
        if raw_line.startswith("+"):
            added_lines.append(raw_line[1:])

    return ParsedDiff(files=files, added_lines=added_lines)


def _extract_tokens(text: str) -> set[str]:
    return {
        tok.lower()
        for tok in _TOKEN_RE.findall(text)
        if tok.lower() not in _STOP_WORDS and len(tok) >= 4
    }


_NEGATIVE_PHRASES = (
    "failed",
    "dead end",
    "truncat",
    "overdraft",
    "exceeding the expected limit",
    "do not repeat",
)


def _classify_negative_memory(mem: MemoryItem) -> str | None:
    text = (mem.text or "").strip()
    upper = text.upper()
    if upper.startswith("STALE:") or "[INVALIDATED]" in upper:
        return "stale"
    if "[FAILED_ATTEMPT]" in upper or "CATEGORY: FAILED_ATTEMPT" in upper or "[DEAD END]" in upper:
        return "failed_attempt"
    if mem.kind == "mistake":
        return "failed_attempt"
    lower = text.lower()
    if any(phrase in lower for phrase in _NEGATIVE_PHRASES) and "fixed" not in lower:
        return "failed_attempt"
    return None


def _extract_memory_files(text: str) -> list[str]:
    match = _FILES_AFFECTED_RE.search(text)
    if match:
        raw = match.group(1).strip()
        if raw and raw.lower() != "none":
            return [part.strip() for part in raw.split(",") if part.strip()]
    return re.findall(r"\b[A-Za-z0-9_/-]+\.(?:py|ts|tsx|js|jsx|sql|go|rs)\b", text)


def _extract_memory_title(mem: MemoryItem) -> str:
    first_line = (mem.text or "").splitlines()[0].strip() if mem.text else ""
    if first_line:
        return first_line[:160]
    return mem.source_title or f"Memory #{mem.id}"


def check_diff_against_memory(
    diff_text: str,
    memories: Sequence[MemoryItem],
) -> DiffCheckResult:
    """Compare a unified diff against recorded failed_attempt and STALE memories."""
    parsed = parse_unified_diff(diff_text)
    if not parsed.files and not parsed.added_lines:
        return DiffCheckResult(
            status="clean",
            files_changed=[],
            warnings=[],
            checked_memories=0,
        )

    added_blob = "\n".join(parsed.added_lines)
    added_tokens = _extract_tokens(added_blob)
    changed_file_basenames = {f.rsplit("/", 1)[-1].lower(): f for f in parsed.files}

    warnings: list[DiffWarning] = []
    checked = 0

    for mem in memories:
        kind = _classify_negative_memory(mem)
        if kind is None:
            continue
        checked += 1

        mem_files = _extract_memory_files(mem.text)
        matched_files: list[str] = []
        for mf in mem_files:
            base = mf.rsplit("/", 1)[-1].lower()
            if mf in parsed.files or base in changed_file_basenames:
                matched_files.append(mf)

        mem_tokens = _extract_tokens(mem.text)
        matched_tokens = sorted(mem_tokens & added_tokens)

        if matched_files and matched_tokens:
            severity = "blocked"
        elif len(matched_tokens) >= 2:
            severity = "warn"
        else:
            continue

        warnings.append(
            DiffWarning(
                memory_id=str(mem.id),
                title=_extract_memory_title(mem),
                severity=severity,
                kind=kind,
                matched_files=matched_files,
                matched_tokens=matched_tokens[:8],
                excerpt=(mem.text or "").strip()[:260],
            )
        )

    if any(w.severity == "blocked" for w in warnings):
        status = "blocked"
    elif warnings:
        status = "warn"
    else:
        status = "clean"

    return DiffCheckResult(
        status=status,
        files_changed=parsed.files,
        warnings=warnings,
        checked_memories=checked,
    )


def format_diff_report_markdown(result: DiffCheckResult) -> str:
    """Format a PR-comment-ready Markdown report from a DiffCheckResult."""
    badge = {
        "clean": "CLEAN",
        "warn": "WARNING",
        "blocked": "BLOCKED — DEAD END REINTRODUCED",
    }.get(result.status, result.status.upper())

    lines = [
        f"## Oryo Diff Guardrail: `{badge}`",
        "",
        f"- **Files changed:** {len(result.files_changed)}",
        f"- **Negative/stale memories checked:** {result.checked_memories}",
        f"- **Warnings:** {len(result.warnings)}",
        "",
        f"> {result.trust_notice}",
        "",
    ]

    if not result.warnings:
        lines.append("No recorded `failed_attempt` or `STALE:` patterns matched the added lines.")
        return "\n".join(lines)

    for idx, w in enumerate(result.warnings, start=1):
        lines.append(f"### {idx}. [{w.severity.upper()}] {w.title}")
        lines.append(f"- **Memory ID:** `{w.memory_id}` (`{w.kind}`)")
        if w.matched_files:
            lines.append(f"- **Matched files:** {', '.join(f'`{f}`' for f in w.matched_files)}")
        if w.matched_tokens:
            lines.append(f"- **Matched tokens:** {', '.join(f'`{t}`' for t in w.matched_tokens)}")
        if w.excerpt:
            lines.append(f"- **Note:** {w.excerpt.replace(chr(10), ' ')}")
        lines.append("")

    return "\n".join(lines).strip() + "\n"
