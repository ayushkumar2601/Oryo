"""Git pre-commit hook manager for automatic dead-end blocking (`oryo hook`)."""

from __future__ import annotations

import os
import stat
import sys
from pathlib import Path

from memora.core.exceptions import MemoraError

ORYO_HOOK_MARKER = "# ORYO_PRE_COMMIT_HOOK"

_HOOK_TEMPLATE = """#!/usr/bin/env sh
{marker}
# Blocks commits that reintroduce recorded failed_attempt or STALE memories.
# Bypass once intentionally with: git commit --no-verify

set -e

ORYO_BIN=""
if command -v oryo >/dev/null 2>&1; then
  ORYO_BIN="$(command -v oryo)"
elif [ -x "{fallback_bin}" ]; then
  ORYO_BIN="{fallback_bin}"
fi

if [ -z "$ORYO_BIN" ]; then
  exit 0
fi

echo "Oryo pre-commit: checking staged diff against shared memory..."
exec "$ORYO_BIN" check --staged
"""


def _resolve_hook_path(repo_root: Path) -> Path:
    git_dir = repo_root / ".git"
    if not git_dir.is_dir():
        raise MemoraError(f"Not a git repository root (missing .git directory): {repo_root}")
    return git_dir / "hooks" / "pre-commit"


def install_pre_commit_hook(
    repo_root: Path,
    *,
    force: bool = False,
    fallback_bin: str | None = None,
) -> Path:
    """Install an executable `.git/hooks/pre-commit` hook running `oryo check --staged`."""
    hook_path = _resolve_hook_path(repo_root.resolve())
    hook_path.parent.mkdir(parents=True, exist_ok=True)

    if hook_path.exists():
        existing = hook_path.read_text(encoding="utf-8", errors="replace")
        if ORYO_HOOK_MARKER not in existing and not force:
            raise MemoraError(
                f"Existing non-Oryo pre-commit hook found at {hook_path}. "
                "Re-run with --force to replace it."
            )

    resolved_bin = fallback_bin or str(Path(sys.executable).parent / "oryo")
    content = _HOOK_TEMPLATE.format(marker=ORYO_HOOK_MARKER, fallback_bin=resolved_bin)
    hook_path.write_text(content, encoding="utf-8")
    current_mode = hook_path.stat().st_mode
    hook_path.chmod(current_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return hook_path


def uninstall_pre_commit_hook(repo_root: Path) -> bool:
    """Remove the Oryo pre-commit hook if present. Returns True if removed."""
    hook_path = _resolve_hook_path(repo_root.resolve())
    if not hook_path.exists():
        return False
    existing = hook_path.read_text(encoding="utf-8", errors="replace")
    if ORYO_HOOK_MARKER not in existing:
        raise MemoraError(
            f"Refusing to remove non-Oryo pre-commit hook at {hook_path}."
        )
    hook_path.unlink()
    return True


def inspect_pre_commit_hook(repo_root: Path) -> dict[str, object]:
    """Return installation status of the Oryo pre-commit hook."""
    hook_path = _resolve_hook_path(repo_root.resolve())
    if not hook_path.exists():
        return {"installed": False, "path": str(hook_path), "executable": False}
    text = hook_path.read_text(encoding="utf-8", errors="replace")
    is_oryo = ORYO_HOOK_MARKER in text
    executable = os.access(hook_path, os.X_OK)
    return {
        "installed": is_oryo,
        "path": str(hook_path),
        "executable": executable,
        "custom_hook_present": not is_oryo,
    }
