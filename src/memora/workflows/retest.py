"""Zero-LLM proof replay workflow (`oryo retest`)."""

from __future__ import annotations

import re
import shlex
import subprocess
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from memora.core.exceptions import SecretContentError
from memora.core.models import RetestItemResult, RetestReport
from memora.integrations.geniffy.operations import MemoryItem, assert_no_secrets

_VERIFY_CMD_RE = re.compile(r"(?im)^Verification Command:\s*(.+?)\s*$")
_EXIT_CODE_RE = re.compile(r"(?im)^Exit Code:\s*(\d+)\s*$")
_TITLE_RE = re.compile(r"(?im)^\[SUCCESSFUL_FIX\]\s*(.+?)\s*$")

_DANGEROUS_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("destructive rm", re.compile(r"(?i)\brm\s+-[^\n]*[rf]")),
    ("pipe to shell", re.compile(r"\|\s*(?:sh|bash|zsh)\b")),
    ("sudo execution", re.compile(r"(?i)\bsudo\b")),
    ("command substitution", re.compile(r"\$\(|`")),
    ("shell chaining", re.compile(r"[;&|]{1,2}|[<>]")),
    ("mkfs/dd disk op", re.compile(r"(?i)\b(?:mkfs|dd\s+if=)")),
    ("chmod 777", re.compile(r"(?i)\bchmod\s+777\b")),
)


@dataclass(frozen=True)
class ProofCommand:
    """Single extracted verification command from a saved memory item."""

    memory_id: int | None
    title: str
    command: str


def is_safe_command(command: str) -> tuple[bool, str]:
    """Validate a saved verification command before local subprocess execution."""
    cleaned = command.strip()
    if not cleaned:
        return False, "Empty command."
    if len(cleaned) > 500:
        return False, "Command exceeds 500 characters."
    if "\n" in cleaned or "\r" in cleaned:
        return False, "Multiline commands are not permitted."
    try:
        assert_no_secrets(cleaned)
    except SecretContentError:
        return False, "Command contains potential secret material."
    for label, pattern in _DANGEROUS_PATTERNS:
        if pattern.search(cleaned):
            return False, f"Blocked unsafe command pattern ({label})."
    try:
        tokens = shlex.split(cleaned)
    except ValueError as exc:
        return False, f"Unparseable shell command: {exc}"
    if not tokens:
        return False, "No executable token found."
    return True, ""


def extract_proof_commands(memories: Sequence[MemoryItem]) -> list[ProofCommand]:
    """Extract unique proof-gated verification commands from saved memories."""
    extracted: list[ProofCommand] = []
    seen_commands: set[str] = set()

    for mem in memories:
        text = mem.text or ""
        if "[FAILED_ATTEMPT]" in text.upper() or text.strip().upper().startswith("STALE:"):
            continue
        cmd_match = _VERIFY_CMD_RE.search(text)
        if not cmd_match:
            continue
        exit_match = _EXIT_CODE_RE.search(text)
        if exit_match and int(exit_match.group(1)) != 0:
            continue
        command = cmd_match.group(1).strip()
        if not command or command in seen_commands:
            continue
        seen_commands.add(command)
        title_match = _TITLE_RE.search(text)
        fallback_title = mem.source_title or f"Memory #{mem.id}"
        title = title_match.group(1).strip() if title_match else fallback_title
        extracted.append(ProofCommand(memory_id=mem.id, title=title, command=command))

    return extracted


def run_proof_retest(
    commands: Sequence[ProofCommand],
    *,
    cwd: Path | None = None,
    dry_run: bool = False,
    timeout: float = 120.0,
) -> RetestReport:
    """Replay saved verification commands locally with zero LLM calls."""
    results: list[RetestItemResult] = []
    passed = 0
    regressions = 0
    skipped = 0
    workdir = str(cwd) if cwd is not None else None

    for item in commands:
        safe, reason = is_safe_command(item.command)
        if not safe:
            skipped += 1
            results.append(
                RetestItemResult(
                    memory_id=item.memory_id,
                    title=item.title,
                    command=item.command,
                    status="skipped",
                    reason=reason,
                )
            )
            continue

        if dry_run:
            skipped += 1
            results.append(
                RetestItemResult(
                    memory_id=item.memory_id,
                    title=item.title,
                    command=item.command,
                    status="skipped",
                    reason="dry-run (not executed)",
                )
            )
            continue

        argv = shlex.split(item.command)
        start = time.perf_counter()
        try:
            proc = subprocess.run(
                argv,
                shell=False,
                cwd=workdir,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
            excerpt = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()[:500]
            if proc.returncode == 0:
                passed += 1
                results.append(
                    RetestItemResult(
                        memory_id=item.memory_id,
                        title=item.title,
                        command=item.command,
                        status="pass",
                        exit_code=0,
                        duration_ms=duration_ms,
                        output_excerpt=excerpt,
                    )
                )
            else:
                regressions += 1
                results.append(
                    RetestItemResult(
                        memory_id=item.memory_id,
                        title=item.title,
                        command=item.command,
                        status="regression",
                        exit_code=proc.returncode,
                        duration_ms=duration_ms,
                        reason=f"Exited with code {proc.returncode}",
                        output_excerpt=excerpt,
                    )
                )
        except (OSError, subprocess.TimeoutExpired) as exc:
            duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
            regressions += 1
            results.append(
                RetestItemResult(
                    memory_id=item.memory_id,
                    title=item.title,
                    command=item.command,
                    status="regression",
                    exit_code=None,
                    duration_ms=duration_ms,
                    reason=f"Execution error: {type(exc).__name__}: {exc}",
                )
            )

    return RetestReport(
        total=len(commands),
        passed=passed,
        regressions=regressions,
        skipped=skipped,
        dry_run=dry_run,
        llm_calls=0,
        results=results,
    )
