"""Preflight environment check for Memora Phase 0 (never exposes secrets)."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from memora.config.settings import load_settings  # noqa: E402
from memora.core.exceptions import ConfigurationError  # noqa: E402


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    print(f"Project root: {root}")
    print(f"Python version: {sys.version.split()[0]}")
    # Check Python 3.12+ (pyproject requires >=3.12, guard for direct invocation)
    if sys.version_info < (3, 12):  # noqa: UP036
        print("FAIL: Python 3.12+ is required.")
        return 1

    # Check installed coding agent CLIs
    claude_path = shutil.which("claude")
    codex_path = shutil.which("codex")
    print(f"Claude Code CLI: {claude_path or 'not found in PATH'}")
    print(f"Codex CLI: {codex_path or 'not found in PATH'}")

    # Check project files
    gitignore_path = root / ".gitignore"
    env_ignored = False
    if gitignore_path.exists():
        lines = {line.strip() for line in gitignore_path.read_text(encoding="utf-8").splitlines()}
        env_ignored = ".env" in lines
    print(f".env ignored by .gitignore: {env_ignored}")
    print(f".env file present: {(root / '.env').exists()}")
    mcp_exists = (root / ".mcp.json").exists()
    mcp_example = (root / ".mcp.json.example").exists()
    print(f".mcp.json present: {mcp_exists} (example: {mcp_example})")

    # Validate MemoraSettings without printing secrets
    env_file = root / ".env" if (root / ".env").exists() else None
    try:
        settings = load_settings(env_file=env_file)
    except ConfigurationError as exc:
        print(f"CONFIG INCOMPLETE: {exc}")
        if not os.environ.get("GENIFFY_API_KEY") and not (root / ".env").exists():
            print("Hint: Copy .env.example to .env and set a space-scoped GENIFFY_API_KEY.")
        return 2

    print("Settings validated successfully (secrets redacted):")
    for key, val in settings.redacted_summary().items():
        print(f"  {key}: {val}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
