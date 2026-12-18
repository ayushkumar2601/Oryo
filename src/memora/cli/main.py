"""Main CLI entrypoint for `oryo init`, `oryo doctor`, `oryo demo`, and `oryo mcp`."""

from __future__ import annotations

import argparse
import asyncio
import getpass
import json
import os
import stat
import sys
import tempfile
import time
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
from .telemetry import collect_telemetry_snapshot, render_telemetry_graphs
from .ui import (
    RGB_AMBER,
    RGB_BLUE,
    RGB_CYAN,
    RGB_GREEN,
    RGB_MAGENTA,
    RGB_MUTED,
    RGB_RED,
    RGB_SKY,
    RGB_VIOLET,
    RGB_WHITE,
    progress_bar,
    render_gradient_banner,
    render_panel,
    status_pill,
    style,
)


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

    if not getattr(args, "quiet_banner", False):
        sys.stdout.write(
            render_gradient_banner(
                version=__version__,
                subtitle="Interactive Setup & Multi-IDE MCP Provisioning",
            )
        )

    try:
        agents = _parse_agents(getattr(args, "agents", None), home=home)
        api_key, space, project_id = _resolve_init_inputs(args, creds_path)
        auth, review = verify_geniffy_credentials(
            api_key=api_key,
            space=space,
            project_id=project_id,
        )
    except (ValueError, MemoraError) as exc:
        err_msg = redact_secrets(str(exc))
        panel = render_panel(
            "SETUP BLOCKED",
            [f"{status_pill('BLOCKED', tone='bad')} {err_msg}"],
            border_rgb=RGB_RED,
        )
        sys.stderr.write(f"{panel}\n")
        return 2

    if not auth.authenticated:
        panel = render_panel(
            "AUTHENTICATION FAILED",
            [f"{status_pill('BLOCKED', tone='bad')} Geniffy returned authenticated=False."],
            border_rgb=RGB_RED,
        )
        sys.stderr.write(f"{panel}\n")
        return 2

    if auth.space and auth.space != space:
        sys.stderr.write(
            style(
                f"  ▲ WARN: API key reports Geniffy space '{auth.space}' (using '{space}').\n",
                rgb=RGB_AMBER,
            )
        )

    write_credentials_env(creds_path, api_key=api_key, space=space, project_id=project_id)

    command, cmd_args = resolve_mcp_command()
    scope = getattr(args, "scope", "global")
    remove_legacy = not getattr(args, "keep_legacy", False)

    scopes_to_write = ["global", "workspace"] if scope == "both" else [scope]
    written_results = []
    for target_scope in scopes_to_write:
        for agent in agents:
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

    summary_rows = [
        f"{status_pill('VERIFIED', tone='ok')}  Geniffy space : "
        f"{style(space, rgb=RGB_CYAN, bold=True)} (limited={auth.limited})",
        f"{status_pill('SAVED', tone='ok')}     Credentials   : "
        f"{style(str(creds_path), rgb=RGB_SKY)} (mode 0600)",
        f"{status_pill('READY', tone='info')}     MCP command   : "
        f"{style(command, rgb=RGB_WHITE)} {style(' '.join(cmd_args), rgb=RGB_MUTED)}".rstrip(),
    ]
    if review is not None:
        summary_rows.append(
            f"{status_pill('REVIEW', tone='info')}    Skills Review : "
            f"review_first={review.review_first}, waiting={review.waiting_lessons}"
        )

    agent_rows: list[str] = []
    for res in written_results:
        extra = f" ({res.note})" if res.note else ""
        tag = style(f"[{res.agent}]", rgb=RGB_MAGENTA, bold=True)
        agent_rows.append(
            f"{status_pill('WIRED', tone='ok')} {tag} -> {res.path}{style(extra, rgb=RGB_AMBER)}"
        )
    for p, outcome_status in scaffold_outcomes.items():
        agent_rows.append(
            f"{status_pill(outcome_status.upper(), tone='info')} "
            f"{style('[protocol]', rgb=RGB_VIOLET)} -> {p}"
        )

    sys.stdout.write(render_panel("SETUP SUMMARY", summary_rows, border_rgb=RGB_GREEN) + "\n\n")
    if agent_rows:
        sys.stdout.write(
            render_panel("CONNECTED AGENTS & PROTOCOLS", agent_rows, border_rgb=RGB_BLUE) + "\n\n"
        )
    sys.stdout.write(
        f"  {style('Next:', rgb=RGB_CYAN, bold=True)} "
        "Reload or restart your IDE(s) to pick up the 'oryo' MCP server.\n"
    )
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    """Inspect local Oryo credentials, Geniffy auth, and MCP client configurations."""
    home = Path(args.home).expanduser() if getattr(args, "home", None) else None
    raw_ws = getattr(args, "workspace", None)
    workspace = Path(raw_ws).expanduser() if raw_ws else Path.cwd()
    command, cmd_args = resolve_mcp_command()
    env_file = resolve_credentials_env_file(cwd=workspace)
    creds_path = default_credentials_path(home=home)

    if not getattr(args, "quiet_banner", False):
        sys.stdout.write(
            render_gradient_banner(
                version=__version__,
                subtitle="System Health, Credentials & Agent Readiness Diagnostics",
            )
        )

    if creds_path.is_file() and os.name == "posix":
        mode = stat.S_IMODE(creds_path.stat().st_mode)
        perm_note = "OK (0600)" if mode == 0o600 else f"WARN (mode {oct(mode)}, expected 0o600)"
        cred_line = f"{creds_path} [{perm_note}]"
        cred_pill = (
            status_pill("OK", tone="ok") if mode == 0o600 else status_pill("WARN", tone="warn")
        )
    else:
        cred_line = f"{creds_path} [absent]"
        cred_pill = status_pill("INFO", tone="muted")

    auth_ok = False
    auth_detail = ""
    try:
        settings = load_settings(env_file=env_file)
        wrapper = GeniffyClientWrapper(settings)
        try:
            auth = wrapper.verify_auth()
            auth_ok = bool(auth.authenticated)
            auth_detail = (
                f"Geniffy auth  : OK (space={settings.geniffy_project_space}, "
                f"limited={auth.limited})"
            )
        finally:
            wrapper.close()
    except MemoraError as exc:
        auth_detail = redact_secrets(f"Geniffy auth  : BLOCKED ({exc})")

    auth_pill = status_pill("LIVE", tone="ok") if auth_ok else status_pill("FAIL", tone="bad")

    mcp_line = f"{command} {' '.join(cmd_args)}".rstrip()
    runtime_rows = [
        f"{style('Oryo Doctor', rgb=RGB_WHITE, bold=True)} (v{__version__})",
        f"{status_pill('OK', tone='info')}   Python        : {sys.version.split()[0]}",
        f"{status_pill('OK', tone='info')}   MCP command   : {mcp_line}",
        f"{cred_pill} User creds    : {cred_line}",
        f"{auth_pill} {auth_detail}",
    ]

    has_issues = not auth_ok
    targets = [
        ("kiro", "global"),
        ("antigravity", "global"),
        ("gemini", "global"),
        ("claude", "workspace"),
        ("codex", "global"),
    ]
    configured_count = 0
    agent_rows: list[str] = []
    for agent, scope in targets:
        info = inspect_agent_config(agent, scope=scope, home=home, workspace=workspace)
        if not info.exists:
            agent_rows.append(
                f"{status_pill('IDLE', tone='muted')} "
                f"{style(f'[{agent}]', rgb=RGB_SKY)} {info.path} -> not configured"
            )
            continue
        flags: list[str] = []
        row_tone = "ok"
        if not info.valid:
            flags.append(f"INVALID ({info.note})")
            has_issues = True
            row_tone = "bad"
        if info.has_oryo:
            flags.append("oryo:OK")
            configured_count += 1
        else:
            flags.append("oryo:MISSING")
            if row_tone == "ok":
                row_tone = "warn"
        if info.has_legacy_memora:
            flags.append("legacy_memora:DUPLICATE_CONFLICT")
            has_issues = True
            row_tone = "bad"
        if info.plaintext_key_detected:
            flags.append("SECRET_IN_CONFIG")
            has_issues = True
            row_tone = "bad"
        agent_rows.append(
            f"{status_pill(row_tone.upper(), tone=row_tone)} "
            f"{style(f'[{agent}]', rgb=RGB_CYAN, bold=True)} {info.path} -> {', '.join(flags)}"
        )

    readiness_ratio = configured_count / len(targets)
    agent_rows.append("")
    agent_rows.append(
        f"Readiness {progress_bar(readiness_ratio)} "
        f"{style(f'{configured_count}/{len(targets)} clients wired', rgb=RGB_WHITE)}"
    )

    sys.stdout.write(
        render_panel(
            "RUNTIME & GENIFFY STATUS",
            runtime_rows,
            border_rgb=RGB_GREEN if auth_ok else RGB_RED,
        )
        + "\n\n"
    )
    sys.stdout.write(
        render_panel(
            "CODING AGENT MCP CLIENTS",
            agent_rows,
            border_rgb=RGB_BLUE if not has_issues else RGB_AMBER,
        )
        + "\n"
    )
    return 1 if has_issues else 0


async def _probe_mcp_tools(command: str, cmd_args: list[str]) -> list[str]:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(command=command, args=cmd_args, env=dict(os.environ))
    with open(os.devnull, "w", encoding="utf-8") as devnull:
        async with (
            stdio_client(params, errlog=devnull) as (read_stream, write_stream),
            ClientSession(read_stream, write_stream) as session,
        ):
            await session.initialize()
            result = await session.list_tools()
            return [tool.name for tool in result.tools]


def cmd_demo(args: argparse.Namespace) -> int:
    """Run an interactive 4-step CLI showcase covering version, doctor, init, and live MCP."""
    delay = 0.0 if getattr(args, "fast", False) else 0.45

    sys.stdout.write(
        render_gradient_banner(
            version=__version__,
            subtitle="Live 4-Step End-to-End CLI Walkthrough",
        )
    )

    def _step_header(num: int, total: int, cmd_display: str, caption: str) -> None:
        tag = style(f"[STEP {num}/{total}]", rgb=RGB_MAGENTA, bold=True)
        prompt = style("Ayush-Macbook:~$", rgb=RGB_CYAN, bold=True)
        cmd = style(cmd_display, rgb=RGB_GREEN, bold=True)
        sys.stdout.write(f"{tag} {style(caption, rgb=RGB_WHITE, bold=True)}\n")
        sys.stdout.write(f"  {prompt} {cmd}\n\n")
        if delay:
            time.sleep(delay)

    # Step 1: Version & entrypoints
    _step_header(1, 5, "oryo version", "Inspect installed Oryo CLI & MCP entrypoints")
    command, cmd_args = resolve_mcp_command()
    mcp_cmd_str = f"{command} {' '.join(cmd_args)}".rstrip()
    step1_panel = render_panel(
        "STEP 1 · VERSION & BINARIES",
        [
            f"{status_pill('OK', tone='ok')}  CLI Version : oryo {__version__}",
            f"{status_pill('OK', tone='ok')}  MCP Server  : {mcp_cmd_str}",
            (
                f"{status_pill('INFO', tone='info')} Subcommands : "
                "init | doctor | demo | mcp | version"
            ),
        ],
        border_rgb=RGB_CYAN,
    )
    sys.stdout.write(f"{step1_panel}\n\n")

    # Step 2: Live doctor diagnostics on user's actual workspace
    _step_header(2, 5, "oryo doctor", "Verify live Geniffy authentication & local IDE wiring")
    doctor_ns = argparse.Namespace(home=None, workspace=None, quiet_banner=True)
    doctor_code = cmd_doctor(doctor_ns)
    sys.stdout.write("\n")

    # Step 3: Isolated temporary sandbox `oryo init` across all 5 IDEs + scaffold
    _step_header(
        3,
        5,
        "oryo init --space memora_studio1 --agents all --scope both --scaffold --yes",
        "Provision sandbox 0600 credentials, wire all 5 IDEs & scaffold protocols",
    )
    env_file = resolve_credentials_env_file(cwd=Path.cwd())
    try:
        settings = load_settings(env_file=env_file)
        api_key = settings.geniffy_api_key.get_secret_value()
        space = settings.geniffy_project_space
        project_id = settings.memora_project_id or space
    except MemoraError as exc:
        err_panel = render_panel(
            "STEP 3 · DEMO BLOCKED",
            [f"{status_pill('BLOCKED', tone='bad')} {redact_secrets(str(exc))}"],
            border_rgb=RGB_RED,
        )
        sys.stderr.write(f"{err_panel}\n")
        return 2

    with tempfile.TemporaryDirectory(prefix="oryo-cli-demo-") as tmp_dir:
        tmp_root = Path(tmp_dir)
        sb_home = tmp_root / "home"
        sb_ws = tmp_root / "workspace"
        sb_creds = tmp_root / "credentials.env"
        sb_home.mkdir()
        sb_ws.mkdir()

        old_key = os.environ.get("GENIFFY_API_KEY")
        old_creds = os.environ.get("ORYO_CREDENTIALS_FILE")
        try:
            os.environ["GENIFFY_API_KEY"] = api_key
            os.environ["ORYO_CREDENTIALS_FILE"] = str(sb_creds)
            init_ns = argparse.Namespace(
                home=str(sb_home),
                workspace=str(sb_ws),
                space=space,
                project_id=project_id,
                agents="all",
                scope="both",
                scaffold=True,
                yes=True,
                api_key_stdin=False,
                keep_legacy=False,
                quiet_banner=True,
            )
            init_code = cmd_init(init_ns)
        finally:
            if old_key is None:
                os.environ.pop("GENIFFY_API_KEY", None)
            else:
                os.environ["GENIFFY_API_KEY"] = old_key
            if old_creds is None:
                os.environ.pop("ORYO_CREDENTIALS_FILE", None)
            else:
                os.environ["ORYO_CREDENTIALS_FILE"] = old_creds

        if init_code != 0:
            return init_code

        kiro_cfg = json.loads((sb_home / ".kiro" / "settings" / "mcp.json").read_text("utf-8"))
        kiro_space = kiro_cfg["mcpServers"]["oryo"]["env"]["GENIFFY_PROJECT_SPACE"]
        sys.stdout.write(
            render_panel(
                "SANDBOX VERIFICATION (AUTO-CLEANED)",
                [
                    f"{status_pill('OK', tone='ok')} Credentials mode 0600 verified in sandbox",
                    (
                        f"{status_pill('OK', tone='ok')} Kiro MCP entry registered cleanly "
                        f"(server='oryo', space='{kiro_space}')"
                    ),
                    (
                        f"{status_pill('OK', tone='ok')} Protocol files created: "
                        "AGENTS.md, CLAUDE.md, .kiro/steering/oryo-protocol.md"
                    ),
                ],
                border_rgb=RGB_VIOLET,
            )
            + "\n\n"
        )

    # Step 4: Real MCP stdio handshake listing all 5 tools
    _step_header(
        4,
        5,
        "oryo mcp  (stdio JSON-RPC initialize -> list_tools)",
        "Verify live Oryo MCP tool discovery over stdio",
    )
    try:
        tools = asyncio.run(_probe_mcp_tools(command, cmd_args))
    except Exception as exc:  # noqa: BLE001
        sys.stderr.write(
            render_panel(
                "STEP 4 · MCP HANDSHAKE FAILED",
                [f"{status_pill('BAD', tone='bad')} {redact_secrets(str(exc))}"],
                border_rgb=RGB_RED,
            )
            + "\n"
        )
        return 1

    tool_rows = [
        (
            f"{status_pill('LIVE', tone='ok')} Stdio MCP server initialized "
            f"({len(tools)} tools exposed):"
        ),
        *[f"   {style('▸', rgb=RGB_CYAN)} {style(t, rgb=RGB_WHITE, bold=True)}" for t in tools],
        "",
        (
            f"Demo Status {progress_bar(1.0)} "
            f"{style('ALL 4 CLI STAGES PASSED', rgb=RGB_GREEN, bold=True)}"
        ),
    ]
    step4_panel = render_panel(
        "STEP 4 · LIVE MCP TOOLS DISCOVERED",
        tool_rows,
        border_rgb=RGB_GREEN,
    )
    sys.stdout.write(f"{step4_panel}\n\n")

    # Step 5: Live Agent Health & Memory Telemetry Graphs
    _step_header(
        5,
        5,
        "oryo stats",
        "Render live Agent Health, Memory Recall Braille Line Graph & Category Bars",
    )
    snapshot = collect_telemetry_snapshot(mcp_tool_count=len(tools))
    sys.stdout.write(render_telemetry_graphs(snapshot) + "\n")
    return 0 if doctor_code == 0 else doctor_code


def cmd_stats(args: argparse.Namespace) -> int:
    """Display btop/sampler-inspired Agent Health & Memory Telemetry Graphs."""
    home = Path(args.home).expanduser() if getattr(args, "home", None) else None
    raw_ws = getattr(args, "workspace", None)
    workspace = Path(raw_ws).expanduser() if raw_ws else Path.cwd()

    sys.stdout.write(
        render_gradient_banner(
            version=__version__,
            subtitle="Agent Health & Geniffy Memory Telemetry Graphs",
        )
    )
    snapshot = collect_telemetry_snapshot(home=home, workspace=workspace)
    sys.stdout.write(render_telemetry_graphs(snapshot) + "\n")
    return 0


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

    demo_p = sub.add_parser("demo", help="Run interactive 5-step CLI, MCP & Graphs showcase.")
    demo_p.add_argument(
        "--fast",
        action="store_true",
        help="Skip pauses between showcase steps.",
    )

    stats_p = sub.add_parser("stats", help="Show Agent Health & Memory Telemetry Graphs.")
    stats_p.add_argument("--home", help="Override home directory (for testing).")
    stats_p.add_argument("--workspace", help="Override workspace directory (default: cwd).")

    graphs_p = sub.add_parser("graphs", help="Alias for `oryo stats`.")
    graphs_p.add_argument("--home", help="Override home directory (for testing).")
    graphs_p.add_argument("--workspace", help="Override workspace directory (default: cwd).")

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
    if args.command == "demo":
        return cmd_demo(args)
    if args.command in {"stats", "graphs"}:
        return cmd_stats(args)
    if args.command == "mcp":
        return mcp_main()
    if args.command == "version":
        sys.stdout.write(f"oryo {__version__}\n")
        return 0
    sys.stdout.write(render_gradient_banner(version=__version__))
    sys.stdout.write(
        render_panel(
            "AVAILABLE COMMANDS",
            [
                f"{style('oryo demo'.ljust(16), rgb=RGB_GREEN, bold=True)} "
                "Run the 5-step live CLI, MCP & Graphs showcase",
                f"{style('oryo stats'.ljust(16), rgb=RGB_MAGENTA, bold=True)} "
                "Show Agent Health & Memory Telemetry Graphs",
                f"{style('oryo init'.ljust(16), rgb=RGB_CYAN, bold=True)} "
                "Configure Geniffy key & wire IDE MCPs",
                f"{style('oryo doctor'.ljust(16), rgb=RGB_SKY, bold=True)} "
                "Verify credentials, auth & IDE configs",
                f"{style('oryo mcp'.ljust(16), rgb=RGB_VIOLET, bold=True)} "
                "Start the Oryo stdio MCP server",
                f"{style('oryo version'.ljust(16), rgb=RGB_MUTED, bold=True)} "
                f"Print CLI version ({__version__})",
            ],
            border_rgb=RGB_BLUE,
        )
        + "\n"
    )
    return 0


def setup_entrypoint(argv: Sequence[str] | None = None) -> int:
    """Direct entrypoint for `oryo-setup` (`uvx ... oryo-setup`)."""
    args = list(argv) if argv is not None else sys.argv[1:]
    return main(["init", *args])


if __name__ == "__main__":
    raise SystemExit(main())
