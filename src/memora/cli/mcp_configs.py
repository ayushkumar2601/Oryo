"""Non-destructive MCP client config mergers and diagnostics for coding agents."""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SUPPORTED_AGENTS = ("kiro", "antigravity", "gemini", "claude", "codex")


@dataclass(frozen=True)
class ConfigUpdateResult:
    """Outcome of updating an individual coding agent MCP config."""

    agent: str
    path: Path
    status: str
    note: str = ""


@dataclass(frozen=True)
class ConfigInspection:
    """Diagnostic status of an agent MCP configuration file."""

    agent: str
    path: Path
    exists: bool
    has_oryo: bool
    has_legacy_memora: bool
    plaintext_key_detected: bool
    valid: bool
    note: str = ""


def resolve_mcp_command() -> tuple[str, list[str]]:
    """Resolve `oryo-mcp` binary cleanly, falling back to `python -m memora.mcp.server`."""
    sibling = Path(sys.executable).parent / "oryo-mcp"
    if sibling.is_file() and os.access(sibling, os.X_OK):
        return str(sibling), []
    found = shutil.which("oryo-mcp")
    if found:
        return found, []
    return sys.executable, ["-m", "memora.mcp.server"]


def detect_installed_agents(*, home: Path | None = None) -> list[str]:
    """Detect coding agents present locally to pre-select clean setup defaults."""
    root = home or Path.home()
    detected: list[str] = []
    if (root / ".kiro").exists() or shutil.which("kiro"):
        detected.append("kiro")
    if (root / ".gemini" / "antigravity").exists() or (root / ".gemini" / "config").exists():
        detected.append("antigravity")
    if (root / ".gemini" / "settings.json").exists() or shutil.which("gemini"):
        detected.append("gemini")
    if (root / ".claude").exists() or shutil.which("claude"):
        detected.append("claude")
    if (root / ".codex").exists() or shutil.which("codex"):
        detected.append("codex")
    return detected or ["kiro", "antigravity", "gemini"]


def get_config_target(
    agent: str,
    *,
    scope: str,
    home: Path | None = None,
    workspace: Path | None = None,
) -> Path:
    """Resolve the target MCP config path for an agent under global or workspace scope."""
    root = home or Path.home()
    repo = workspace or Path.cwd()
    if agent == "kiro":
        return (
            repo / ".kiro" / "settings" / "mcp.json"
            if scope == "workspace"
            else root / ".kiro" / "settings" / "mcp.json"
        )
    if agent == "antigravity":
        return root / ".gemini" / "config" / "mcp_config.json"
    if agent == "gemini":
        return root / ".gemini" / "settings.json"
    if agent == "claude":
        return repo / ".mcp.json"
    if agent == "codex":
        return (
            repo / ".codex" / "config.toml"
            if scope == "workspace"
            else root / ".codex" / "config.toml"
        )
    raise ValueError(f"Unsupported agent target: {agent}")


def build_json_entry(
    *,
    command: str,
    args: list[str],
    space: str,
    project_id: str,
    agent: str,
) -> dict[str, Any]:
    """Build secret-free MCP server entry for JSON-configured agents."""
    entry: dict[str, Any] = {
        "command": command,
        "args": args,
        "env": {
            "GENIFFY_PROJECT_SPACE": space,
            "MEMORA_PROJECT_ID": project_id,
        },
    }
    if agent == "claude":
        entry["type"] = "stdio"
    if agent == "kiro":
        entry["disabled"] = False
        entry["autoApprove"] = ["memora_start_session", "memora_search_history"]
    return entry


def merge_json_mcp_config(
    path: Path,
    *,
    agent: str,
    command: str,
    args: list[str],
    space: str,
    project_id: str,
    remove_legacy_memora: bool = True,
) -> ConfigUpdateResult:
    """Safely insert or update `mcpServers.oryo` without touching sibling settings."""
    data: dict[str, Any] = {}
    if path.exists():
        raw = path.read_text(encoding="utf-8")
        if raw.strip():
            try:
                parsed = json.loads(raw)
                if not isinstance(parsed, dict):
                    raise ValueError("Top-level JSON must be an object.")
                data = parsed
            except (json.JSONDecodeError, ValueError):
                backup = path.with_suffix(path.suffix + ".bak")
                backup.write_text(raw, encoding="utf-8")
                data = {}

    servers = data.get("mcpServers")
    if not isinstance(servers, dict):
        servers = {}
        data["mcpServers"] = servers

    had_legacy = "memora" in servers
    if remove_legacy_memora and had_legacy:
        servers.pop("memora", None)

    servers["oryo"] = build_json_entry(
        command=command,
        args=args,
        space=space,
        project_id=project_id,
        agent=agent,
    )

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    note = "migrated legacy 'memora' entry" if (remove_legacy_memora and had_legacy) else ""
    return ConfigUpdateResult(agent=agent, path=path, status="updated", note=note)


def _format_toml_string(val: str) -> str:
    return json.dumps(val)


def _remove_toml_section(text: str, section_name: str) -> str:
    pattern = re.compile(
        rf"(?ms)^\[{re.escape(section_name)}\]\s*\n(?:(?!\[).*(?:\n|$))*"
    )
    return pattern.sub("", text).rstrip()


def merge_codex_toml_config(
    path: Path,
    *,
    command: str,
    args: list[str],
    space: str,
    project_id: str,
    remove_legacy_memora: bool = True,
) -> ConfigUpdateResult:
    """Safely insert or replace `[mcp_servers.oryo]` inside Codex `config.toml`."""
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    had_legacy = "[mcp_servers.memora]" in existing
    cleaned = _remove_toml_section(existing, "mcp_servers.oryo")
    if remove_legacy_memora:
        cleaned = _remove_toml_section(cleaned, "mcp_servers.memora")

    args_toml = ", ".join(_format_toml_string(a) for a in args)
    block = (
        "[mcp_servers.oryo]\n"
        f"command = {_format_toml_string(command)}\n"
        f"args = [{args_toml}]\n"
        'env_vars = ["GENIFFY_API_KEY"]\n'
        f"env = {{ GENIFFY_PROJECT_SPACE = {_format_toml_string(space)}, "
        f"MEMORA_PROJECT_ID = {_format_toml_string(project_id)} }}\n"
    )
    final_text = f"{cleaned.rstrip()}\n\n{block}" if cleaned.strip() else block
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(final_text, encoding="utf-8")
    note = "migrated legacy 'memora' entry" if (remove_legacy_memora and had_legacy) else ""
    return ConfigUpdateResult(agent="codex", path=path, status="updated", note=note)


def apply_agent_mcp_config(
    agent: str,
    *,
    scope: str,
    command: str,
    args: list[str],
    space: str,
    project_id: str,
    home: Path | None = None,
    workspace: Path | None = None,
    remove_legacy_memora: bool = True,
) -> ConfigUpdateResult:
    """Configure an individual agent's MCP file according to format and scope."""
    target = get_config_target(agent, scope=scope, home=home, workspace=workspace)
    if agent == "codex":
        return merge_codex_toml_config(
            target,
            command=command,
            args=args,
            space=space,
            project_id=project_id,
            remove_legacy_memora=remove_legacy_memora,
        )
    return merge_json_mcp_config(
        target,
        agent=agent,
        command=command,
        args=args,
        space=space,
        project_id=project_id,
        remove_legacy_memora=remove_legacy_memora,
    )


def inspect_agent_config(
    agent: str,
    *,
    scope: str,
    home: Path | None = None,
    workspace: Path | None = None,
) -> ConfigInspection:
    """Inspect a client's MCP configuration without altering it."""
    path = get_config_target(agent, scope=scope, home=home, workspace=workspace)
    if not path.is_file():
        return ConfigInspection(
            agent=agent,
            path=path,
            exists=False,
            has_oryo=False,
            has_legacy_memora=False,
            plaintext_key_detected=False,
            valid=True,
            note="not configured",
        )

    raw = path.read_text(encoding="utf-8")
    has_secret = "gnf_live_" in raw or "gnf_test_" in raw

    if agent == "codex":
        try:
            parsed_toml = tomllib.loads(raw)
        except tomllib.TOMLDecodeError as exc:
            return ConfigInspection(
                agent=agent,
                path=path,
                exists=True,
                has_oryo=False,
                has_legacy_memora=False,
                plaintext_key_detected=has_secret,
                valid=False,
                note=f"invalid TOML: {exc}",
            )
        mcp_tbl = parsed_toml.get("mcp_servers", {})
        return ConfigInspection(
            agent=agent,
            path=path,
            exists=True,
            has_oryo=isinstance(mcp_tbl, dict) and "oryo" in mcp_tbl,
            has_legacy_memora=isinstance(mcp_tbl, dict) and "memora" in mcp_tbl,
            plaintext_key_detected=has_secret,
            valid=True,
        )

    try:
        parsed_json = json.loads(raw)
        servers = parsed_json.get("mcpServers", {}) if isinstance(parsed_json, dict) else {}
    except json.JSONDecodeError as exc:
        return ConfigInspection(
            agent=agent,
            path=path,
            exists=True,
            has_oryo=False,
            has_legacy_memora=False,
            plaintext_key_detected=has_secret,
            valid=False,
            note=f"invalid JSON: {exc}",
        )

    return ConfigInspection(
        agent=agent,
        path=path,
        exists=True,
        has_oryo=isinstance(servers, dict) and "oryo" in servers,
        has_legacy_memora=isinstance(servers, dict) and "memora" in servers,
        plaintext_key_detected=has_secret,
        valid=True,
    )
