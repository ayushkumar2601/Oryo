"""Main CLI entrypoint for `oryo init`, `oryo doctor`, `oryo mcp`, and `oryo-setup`."""

from __future__ import annotations

import argparse
import getpass
import os
import stat
import sys
from collections.abc import Sequence
from pathlib import Path

from memora import __version__
from memora.config.settings import load_settings
from memora.core.exceptions import MemoraError
from memora.integrations.geniffy.client import GeniffyClientWrapper
from memora.mcp.server import main as mcp_main
from memora.mcp.server import resolve_credentials_env_file
from memora.utils.logging import redact_secrets

from .credentials import (
    default_credentials_path,
    read_env_value,
    verify_geniffy_credentials,
    write_credentials_env,
)
from .mcp_configs import (
    SUPPORTED_AGENTS,
    apply_agent_mcp_config,
    detect_installed_agents,
    inspect_agent_config,
    resolve_mcp_command,
)
from .scaffold import scaffold_workspace_protocols


def _parse_agents(raw: str | None, *, home: Path | None = None) -> list[str]:
    if not raw:
        return detect_installed_agents(home=home)
    items = [part.strip().lower() for part in raw.split(",") if part.strip()]
    if "all" in items:
        return list(SUPPORTED_AGENTS)
    invalid = [item for item in items if item not in SUPPORTED_AGENTS]
    if invalid:
        raise ValueError(
            f"Unsupported agent target(s): {', '.join(invalid)}. "
            f"Choose from: {', '.join(SUPPORTED_AGENTS)}, all."
        )
    # Preserve order without duplicates.
    return list(dict.fromkeys(items))


def _resolve_init_inputs(args: argparse.Namespace, creds_path: Path) -> tuple[str, str, str]:
    env_key = os.environ.get("GENIFFY_API_KEY", "").strip()
    existing_key = read_env_value(creds_path, "GENIFFY_API_KEY")
    existing_space = read_env_value(creds_path, "GENIFFY_PROJECT_SPACE") or "memora_studio1"

    api_key = ""
    if getattr(args, "api_key_stdin", False):
        api_key = sys.stdin.read().strip()
    elif env_key:
        api_key = env_key
    elif existing_key and getattr(args, "yes", False):
        api_key = existing_key
    else:
        hint = " [press Enter to keep existing key]" if existing_key else ""
        entered = getpass.getpass(f"Geniffy API key (space-scoped){hint}: ").strip()
        api_key = entered or (existing_key or "")

    space = (getattr(args, "space", None) or "").strip()
    if not space:
        if getattr(args, "yes", False):
            space = existing_space
        else:
            prompt_space = input(f"Shared Geniffy space [{existing_space}]: ").strip()
            space = prompt_space or existing_space

    project_id = (getattr(args, "project_id", None) or "").strip() or space
    return api_key, space, project_id


def cmd_init(args: argparse.Namespace) -> int:
    """Validate Geniffy key, persist user creds safely, and configure coding-agent MCPs."""
    home = Path(args.home).expanduser() if getattr(args, "home", None) else None
    raw_ws = getattr(args, "workspace", None)
    workspace = Path(raw_ws).expanduser() if raw_ws else Path.cwd()
    creds_path = default_credentials_path(home=home)

    try:
        agents = _parse_agents(getattr(args, "agents", None), home=home)
        api_key, space, project_id = _resolve_init_inputs(args, creds_path)
        auth, review = verify_geniffy_credentials(
            api_key=api_key,
            space=space,
            project_id=project_id,
        )
    except (ValueError, MemoraError) as exc:
        sys.stderr.write(redact_secrets(f"[BLOCKED] Oryo setup failed: {exc}\n"))
        return 2

    if not auth.authenticated:
        sys.stderr.write("[BLOCKED] Geniffy authentication returned authenticated=False.\n")
        return 2

    if auth.space and auth.space != space:
        sys.stderr.write(
            f"[WARN] API key reports Geniffy space '{auth.space}' "
            f"(requested '{space}'). Using '{space}'.\n"
        )

    write_credentials_env(creds_path, api_key=api_key, space=space, project_id=project_id)

    command, cmd_args = resolve_mcp_command()
    scope = getattr(args, "scope", "global")
    remove_legacy = not getattr(args, "keep_legacy", False)

    scopes_to_write = ["global", "workspace"] if scope == "both" else [scope]
    written_results = []
    for target_scope in scopes_to_write:
        for agent in agents:
            # Antigravity & Gemini use user-global config; Claude uses workspace .mcp.json.
            if target_scope == "workspace" and agent in {"antigravity", "gemini"}:
                continue
            if target_scope == "global" and agent == "claude" and scope == "both":
                continue
            written_results.append(
                apply_agent_mcp_config(
                    agent,
                    scope=target_scope,
                    command=command,
                    args=cmd_args,
                    space=space,
                    project_id=project_id,
                    home=home,
                    workspace=workspace,
                    remove_legacy_memora=remove_legacy,
                )
            )

    scaffold_outcomes: dict[Path, str] = {}
    if getattr(args, "scaffold", False):
        scaffold_outcomes = scaffold_workspace_protocols(
            workspace,
            space=space,
            project_id=project_id,
            agents=agents,
        )

    sys.stdout.write("Oryo setup verified cleanly.\n")
    sys.stdout.write(f"  Geniffy space : {space} (limited={auth.limited})\n")
    if review is not None:
        sys.stdout.write(
            f"  Skills Review : review_first={review.review_first}, "
            f"waiting={review.waiting_lessons}\n"
        )
    sys.stdout.write(f"  Credentials   : {creds_path} (mode 0600)\n")
    sys.stdout.write(f"  MCP command   : {command} {' '.join(cmd_args)}\n".rstrip() + "\n")
    for res in written_results:
        extra = f" ({res.note})" if res.note else ""
        sys.stdout.write(f"  [{res.agent}] -> {res.path}{extra}\n")
    for p, status in scaffold_outcomes.items():
        sys.stdout.write(f"  [protocol:{status}] -> {p}\n")
    sys.stdout.write("Next: Reload or restart your IDE(s) to pick up the 'oryo' MCP server.\n")
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    """Inspect local Oryo credentials, Geniffy auth, and MCP client configurations."""
    home = Path(args.home).expanduser() if getattr(args, "home", None) else None
    raw_ws = getattr(args, "workspace", None)
    workspace = Path(raw_ws).expanduser() if raw_ws else Path.cwd()
    command, cmd_args = resolve_mcp_command()
    env_file = resolve_credentials_env_file(cwd=workspace)
    creds_path = default_credentials_path(home=home)

    sys.stdout.write(f"Oryo Doctor (v{__version__})\n")
    sys.stdout.write(f"  Python        : {sys.version.split()[0]}\n")
    sys.stdout.write(f"  MCP command   : {command} {' '.join(cmd_args)}\n".rstrip() + "\n")

    if creds_path.is_file() and os.name == "posix":
        mode = stat.S_IMODE(creds_path.stat().st_mode)
        perm_note = "OK (0600)" if mode == 0o600 else f"WARN (mode {oct(mode)}, expected 0o600)"
        sys.stdout.write(f"  User creds    : {creds_path} [{perm_note}]\n")
    else:
        sys.stdout.write(f"  User creds    : {creds_path} [absent]\n")

    auth_ok = False
    try:
        settings = load_settings(env_file=env_file)
        wrapper = GeniffyClientWrapper(settings)
        try:
            auth = wrapper.verify_auth()
            auth_ok = bool(auth.authenticated)
            sys.stdout.write(
                f"  Geniffy auth  : OK (space={settings.geniffy_project_space}, "
                f"limited={auth.limited})\n"
            )
        finally:
            wrapper.close()
    except MemoraError as exc:
        sys.stdout.write(redact_secrets(f"  Geniffy auth  : BLOCKED ({exc})\n"))

    has_issues = not auth_ok
    targets = [
        ("kiro", "global"),
        ("antigravity", "global"),
        ("gemini", "global"),
        ("claude", "workspace"),
        ("codex", "global"),
    ]
    for agent, scope in targets:
        info = inspect_agent_config(agent, scope=scope, home=home, workspace=workspace)
        if not info.exists:
            sys.stdout.write(f"  [{agent}] {info.path} -> not configured\n")
            continue
        flags: list[str] = []
        if not info.valid:
            flags.append(f"INVALID ({info.note})")
            has_issues = True
        if info.has_oryo:
            flags.append("oryo:OK")
        else:
            flags.append("oryo:MISSING")
        if info.has_legacy_memora:
            flags.append("legacy_memora:DUPLICATE_CONFLICT")
            has_issues = True
        if info.plaintext_key_detected:
            flags.append("SECRET_IN_CONFIG")
            has_issues = True
        sys.stdout.write(f"  [{agent}] {info.path} -> {', '.join(flags)}\n")

    return 1 if has_issues else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="oryo",
        description="Oryo CLI — Configure shared Geniffy memory across coding agents.",
    )
    sub = parser.add_subparsers(dest="command")

    def _add_init_args(p: argparse.ArgumentParser) -> None:
        p.add_argument("--space", help="Shared Geniffy space identifier (e.g. team_oryo).")
        p.add_argument("--project-id", help="Logical Oryo project ID (defaults to --space).")
        p.add_argument(
            "--scope",
            choices=["global", "workspace", "both"],
            default="global",
            help="Write user-global configs, workspace configs, or both (default: global).",
        )
        p.add_argument(
            "--agents",
            help="Comma-separated agents: kiro,antigravity,gemini,claude,codex,all.",
        )
        p.add_argument(
            "--scaffold",
            action="store_true",
            help="Scaffold/update AGENTS.md, CLAUDE.md, and .kiro/steering in workspace.",
        )
        p.add_argument(
            "--api-key-stdin",
            action="store_true",
            help="Read GENIFFY_API_KEY from stdin cleanly.",
        )
        p.add_argument(
            "--keep-legacy",
            action="store_true",
            help="Keep existing legacy 'memora' MCP entries instead of migrating to 'oryo'.",
        )
        p.add_argument("--yes", "-y", action="store_true", help="Non-interactive mode.")
        p.add_argument("--home", help="Override home directory (for testing).")
        p.add_argument("--workspace", help="Override workspace directory (default: cwd).")

    init_p = sub.add_parser("init", help="Configure Geniffy credentials and IDE MCP clients.")
    _add_init_args(init_p)

    setup_p = sub.add_parser("setup", help="Alias for `oryo init`.")
    _add_init_args(setup_p)

    doc_p = sub.add_parser("doctor", help="Check credentials, Geniffy auth, and MCP configs.")
    doc_p.add_argument("--home", help="Override home directory (for testing).")
    doc_p.add_argument("--workspace", help="Override workspace directory (default: cwd).")

    sub.add_parser("mcp", help="Run the Oryo stdio MCP server (`oryo-mcp`).")
    sub.add_parser("version", help="Show Oryo CLI version.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command in {"init", "setup"}:
        return cmd_init(args)
    if args.command == "doctor":
        return cmd_doctor(args)
    if args.command == "mcp":
        return mcp_main()
    if args.command == "version":
        sys.stdout.write(f"oryo {__version__}\n")
        return 0
    parser.print_help()
    return 0


def setup_entrypoint(argv: Sequence[str] | None = None) -> int:
    """Direct entrypoint for `oryo-setup` (`uvx ... oryo-setup`)."""
    args = list(argv) if argv is not None else sys.argv[1:]
    return main(["init", *args])


if __name__ == "__main__":
    raise SystemExit(main())
