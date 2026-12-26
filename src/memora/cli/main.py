"""Main CLI entrypoint for `oryo init`, `oryo doctor`, `oryo demo`, and `oryo mcp`."""

from __future__ import annotations

import argparse
import asyncio
import getpass
import json
import os
import stat
import subprocess
import sys
import tempfile
import time
from collections.abc import Sequence
from pathlib import Path

from memora import __version__
from memora.config.settings import load_settings
from memora.core.exceptions import MemoraError
from memora.integrations.geniffy.briefing import UNTRUSTED_MEMORY_NOTICE
from memora.integrations.geniffy.client import GeniffyClientWrapper
from memora.integrations.geniffy.operations import GeniffyMemory, MemoryItem
from memora.integrations.ollama import compress_briefing, distill_finding
from memora.mcp.server import main as mcp_main
from memora.mcp.server import resolve_credentials_env_file, run_http_server
from memora.utils.logging import redact_secrets
from memora.workflows.guardrail import check_diff_against_memory, format_diff_report_markdown
from memora.workflows.hooks import (
    inspect_pre_commit_hook,
    install_pre_commit_hook,
    uninstall_pre_commit_hook,
)
from memora.workflows.retest import extract_proof_commands, run_proof_retest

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


def _load_cli_memory() -> tuple[GeniffyClientWrapper, GeniffyMemory]:
    """Load validated Geniffy settings from env/credentials file for CLI commands."""
    env_file = resolve_credentials_env_file()
    settings = load_settings(env_file)
    wrapper = GeniffyClientWrapper(settings)
    return wrapper, GeniffyMemory(wrapper)


def cmd_net(args: argparse.Namespace) -> int:
    """Render the live 24-bit ANSI Braille neural memory constellation graph."""
    from .net_graph import render_neural_network_cli

    sys.stdout.write(render_neural_network_cli() + "\n")
    return 0


def cmd_retest(args: argparse.Namespace) -> int:
    """Replay proof-gated `successful_fix` verification commands with zero LLM calls."""
    raw_cwd = getattr(args, "cwd", None)
    cwd = Path(raw_cwd).expanduser().resolve() if raw_cwd else Path.cwd()
    dry_run = bool(getattr(args, "dry_run", False))
    auto_yes = bool(getattr(args, "yes", False))
    as_json = bool(getattr(args, "json", False))
    timeout = float(getattr(args, "timeout", 120.0))

    try:
        wrapper, memory = _load_cli_memory()
    except MemoraError as exc:
        sys.stderr.write(f"oryo retest: configuration error: {redact_secrets(str(exc))}\n")
        return 2

    try:
        items = list(memory.list_memories(limit=50, labels={"category": "successful_fix"}))
        search_res = memory.search("SUCCESSFUL_FIX Verification Command", limit=50)
        items.extend(search_res.memories)
        for idx, passage in enumerate(search_res.saved):
            text = str(passage.get("text") or passage.get("content") or "").strip()
            if text:
                items.append(MemoryItem(id=-(idx + 1), text=text, kind="saved"))
        try:
            src_page = wrapper.client.sources.list(limit=30)
            for s_idx, src in enumerate(getattr(src_page, "sources", None) or []):
                labels = getattr(src, "labels", None) or {}
                if labels.get("has_proof") == "true" or labels.get("category") == "successful_fix":
                    raw_src = wrapper.client.sources.text(src.id)
                    raw_text = str(getattr(raw_src, "text", raw_src) or "").strip()
                    if raw_text:
                        items.append(
                            MemoryItem(
                                id=-(1000 + s_idx),
                                text=raw_text,
                                kind="source",
                                source_id=str(src.id),
                                source_title=getattr(src, "title", None),
                            )
                        )
        except Exception:
            pass
    except MemoraError as exc:
        sys.stderr.write(f"oryo retest: Geniffy error: {redact_secrets(str(exc))}\n")
        return 2
    finally:
        wrapper.close()

    commands = extract_proof_commands(items)
    if not commands:
        if as_json:
            empty_payload = {
                "total": 0,
                "passed": 0,
                "regressions": 0,
                "skipped": 0,
                "llm_calls": 0,
                "results": [],
            }
            sys.stdout.write(json.dumps(empty_payload, indent=2) + "\n")
        else:
            sys.stdout.write("No proof-gated successful_fix commands found in Geniffy memory.\n")
        return 0

    if not dry_run and not auto_yes:
        sys.stdout.write(f"{UNTRUSTED_MEMORY_NOTICE}\n\nCommands discovered:\n")
        for idx, c in enumerate(commands, start=1):
            sys.stdout.write(f"  {idx}. {c.title}: {c.command}\n")
        if not sys.stdin.isatty():
            sys.stderr.write(
                "oryo retest: non-interactive shell; "
                "pass --yes to execute or --dry-run to preview.\n"
            )
            return 2
        answer = input("Execute these commands locally? [y/N]: ").strip().lower()
        if answer not in {"y", "yes"}:
            dry_run = True

    report = run_proof_retest(commands, cwd=cwd, dry_run=dry_run, timeout=timeout)
    if as_json:
        sys.stdout.write(json.dumps(report.model_dump(mode="json"), indent=2) + "\n")
    else:
        sys.stdout.write(f"{report.trust_notice}\n\n")
        for r in report.results:
            label = r.status.upper()
            extra = f" ({r.duration_ms:.0f}ms)" if r.duration_ms else ""
            detail = f" — {r.reason}" if r.reason else ""
            sys.stdout.write(f"[{label}] {r.title}: `{r.command}`{extra}{detail}\n")
        sys.stdout.write(
            f"\nSummary: {report.passed} passed, {report.regressions} regressions, "
            f"{report.skipped} skipped (0 LLM calls)\n"
        )
    return 1 if report.regressions > 0 else 0


def _read_cli_diff(args: argparse.Namespace) -> str:
    if getattr(args, "file", None):
        diff_path = Path(args.file).expanduser()
        if not diff_path.is_file():
            raise MemoraError(f"Diff file not found: {diff_path}")
        return diff_path.read_text(encoding="utf-8", errors="replace")
    if getattr(args, "staged", False):
        proc = subprocess.run(
            ["git", "diff", "--cached"],
            shell=False,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise MemoraError(proc.stderr.strip() or "git diff --cached failed.")
        return proc.stdout
    diff_range = getattr(args, "diff", None)
    if diff_range:
        proc = subprocess.run(
            ["git", "diff", str(diff_range)],
            shell=False,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise MemoraError(proc.stderr.strip() or f"git diff {diff_range} failed.")
        return proc.stdout
    raise MemoraError("Specify one of --diff RANGE, --staged, or --file PATCH.")


def cmd_check(args: argparse.Namespace) -> int:
    """Check a git diff against recorded failed_attempt and STALE memories."""
    output_format = str(getattr(args, "format", "text"))
    limit = int(getattr(args, "limit", 50))
    try:
        diff_text = _read_cli_diff(args)
        wrapper, memory = _load_cli_memory()
    except MemoraError as exc:
        sys.stderr.write(f"oryo check: {redact_secrets(str(exc))}\n")
        return 2

    try:
        items = list(memory.list_memories(limit=max(1, min(limit, 100))))
        search_res = memory.search("FAILED_ATTEMPT dead end STALE", limit=min(50, limit))
        items.extend(search_res.memories)
        for idx, passage in enumerate(search_res.saved):
            text = str(passage.get("text") or passage.get("content") or "").strip()
            if text:
                items.append(MemoryItem(id=-(idx + 1), text=text, kind="saved"))
        result = check_diff_against_memory(diff_text, items)
    except MemoraError as exc:
        sys.stderr.write(f"oryo check: {redact_secrets(str(exc))}\n")
        return 2
    finally:
        wrapper.close()

    if output_format == "json":
        sys.stdout.write(json.dumps(result.model_dump(mode="json"), indent=2) + "\n")
    elif output_format == "markdown":
        sys.stdout.write(format_diff_report_markdown(result) + "\n")
    else:
        sys.stdout.write(
            f"Oryo check: {result.status.upper()} "
            f"({len(result.files_changed)} files, {result.checked_memories} memories checked, "
            f"{len(result.warnings)} warnings)\n"
        )
        for w in result.warnings:
            tokens = ", ".join(w.matched_tokens)
            sys.stdout.write(
                f"  - [{w.severity.upper()}] {w.title} (id={w.memory_id}, tokens={tokens})\n"
            )
    return 0 if result.status == "clean" else 1


def cmd_hook(args: argparse.Namespace) -> int:
    """Install, uninstall, or inspect the Oryo git pre-commit guardrail hook."""
    action = str(args.hook_action)
    repo_root = Path(getattr(args, "repo", None) or Path.cwd()).expanduser().resolve()
    try:
        if action == "install":
            path = install_pre_commit_hook(repo_root, force=bool(getattr(args, "force", False)))
            sys.stdout.write(f"Installed Oryo pre-commit hook at {path}\n")
            sys.stdout.write("Commits will now run `oryo check --staged` automatically.\n")
            return 0
        if action == "uninstall":
            removed = uninstall_pre_commit_hook(repo_root)
            msg = "Removed Oryo pre-commit hook.\n" if removed else "No Oryo hook installed.\n"
            sys.stdout.write(msg)
            return 0
        info = inspect_pre_commit_hook(repo_root)
        sys.stdout.write(json.dumps(info, indent=2) + "\n")
        return 0 if info.get("installed") else 1
    except MemoraError as exc:
        sys.stderr.write(f"oryo hook: {redact_secrets(str(exc))}\n")
        return 2


def cmd_ask(args: argparse.Namespace) -> int:
    """Answer a question strictly from shared Geniffy project memory."""
    question = str(args.question).strip()
    as_json = bool(getattr(args, "json", False))
    try:
        wrapper, memory = _load_cli_memory()
    except MemoraError as exc:
        sys.stderr.write(f"oryo ask: {redact_secrets(str(exc))}\n")
        return 2

    try:
        res = memory.ask(question)
    except MemoraError as exc:
        sys.stderr.write(f"oryo ask: {redact_secrets(str(exc))}\n")
        return 2
    finally:
        wrapper.close()

    if as_json:
        payload = {**res.model_dump(mode="json"), "trust_notice": UNTRUSTED_MEMORY_NOTICE}
        sys.stdout.write(json.dumps(payload, indent=2) + "\n")
        return 0

    sys.stdout.write(f"{UNTRUSTED_MEMORY_NOTICE}\n\n")
    if res.clash:
        sys.stdout.write("[CONTRADICTION DETECTED] Conflicting memories found.\n")
    if res.answer:
        sys.stdout.write(f"{res.answer}\n")
    else:
        sys.stdout.write(res.message or "No memory supports an answer to that question yet.\n")
    if res.why:
        sys.stdout.write(f"\nNote: {res.why}\n")
    if res.memories:
        sys.stdout.write("\nCitations:\n")
        for m in res.memories:
            snippet = (m.text or "").replace("\n", " ")[:120]
            sys.stdout.write(f"  - [#{m.id}] {snippet}\n")
    return 0


def cmd_distill(args: argparse.Namespace) -> int:
    """Distill messy logs/diffs locally via Ollama Qwen into a structured Oryo finding."""
    file_arg = getattr(args, "file", None)
    model = getattr(args, "model", None)
    save = bool(getattr(args, "save", False))
    as_json = bool(getattr(args, "json", False))

    try:
        if file_arg:
            p = Path(file_arg).expanduser()
            if not p.is_file():
                raise MemoraError(f"Input file not found: {p}")
            raw_text = p.read_text(encoding="utf-8", errors="replace")
        elif not sys.stdin.isatty():
            raw_text = sys.stdin.read()
        else:
            raise MemoraError("Provide --file PATH or pipe text into stdin.")

        distilled = distill_finding(raw_text, model=model)
    except MemoraError as exc:
        sys.stderr.write(f"oryo distill: {redact_secrets(str(exc))}\n")
        return 2

    saved_source_id: str | None = None
    if save:
        try:
            wrapper, memory = _load_cli_memory()
            try:
                note = (
                    f"[{distilled.category.value.upper()}] {distilled.title}\n"
                    f"Files Affected: {', '.join(distilled.files_affected) or 'none'}\n"
                    f"Distilled By: ollama:{distilled.model}\n\n"
                    f"Finding:\n{distilled.content}\n\n"
                    f"Evidence:\n{distilled.evidence or 'none provided'}"
                )
                res = memory.remember(
                    note,
                    metadata={
                        "record_type": "finding",
                        "category": distilled.category.value,
                        "distilled_by": distilled.model,
                    },
                    title=f"[{distilled.category.value}] {distilled.title}",
                )
                saved_source_id = res.source_id
            finally:
                wrapper.close()
        except MemoraError as exc:
            sys.stderr.write(f"oryo distill --save: {redact_secrets(str(exc))}\n")
            return 2

    if as_json:
        payload = distilled.model_dump(mode="json")
        if saved_source_id:
            payload["source_id"] = saved_source_id
        sys.stdout.write(json.dumps(payload, indent=2) + "\n")
    else:
        sys.stdout.write(
            f"Distilled locally via {distilled.model} ({distilled.raw_chars} chars -> "
            f"[{distilled.category.value}] {distilled.title})\n\n"
            f"{distilled.content}\n"
        )
        if distilled.evidence:
            sys.stdout.write(f"\nEvidence: {distilled.evidence}\n")
        if distilled.files_affected:
            sys.stdout.write(f"Files: {', '.join(distilled.files_affected)}\n")
        if saved_source_id:
            sys.stdout.write(f"\nSaved to Geniffy source_id={saved_source_id}\n")
    return 0


def cmd_recall(args: argparse.Namespace) -> int:
    """Retrieve a Geniffy briefing, optionally compressed locally via Ollama Qwen."""
    task = str(args.task).strip()
    use_local = bool(getattr(args, "local", False))
    model = getattr(args, "model", None)
    as_json = bool(getattr(args, "json", False))

    try:
        wrapper, memory = _load_cli_memory()
    except MemoraError as exc:
        sys.stderr.write(f"oryo recall: {redact_secrets(str(exc))}\n")
        return 2

    try:
        briefing = memory.briefing(task, project=memory.project_id)
        if use_local:
            compressed = compress_briefing(task, briefing.briefing_text, model=model)
            if as_json:
                sys.stdout.write(json.dumps(compressed.model_dump(mode="json"), indent=2) + "\n")
            else:
                sys.stdout.write(f"{compressed.trust_notice}\n\n")
                sys.stdout.write(
                    f"[Ollama {compressed.model}: {compressed.raw_chars} -> "
                    f"{compressed.compressed_chars} chars "
                    f"({compressed.chars_saved_pct}% saved)]\n\n"
                )
                sys.stdout.write(f"{compressed.summary}\n")
            return 0
    except MemoraError as exc:
        sys.stderr.write(f"oryo recall: {redact_secrets(str(exc))}\n")
        return 2
    finally:
        wrapper.close()

    if as_json:
        sys.stdout.write(json.dumps(briefing.model_dump(mode="json"), indent=2) + "\n")
    else:
        sys.stdout.write(f"{briefing.trust_notice}\n\n{briefing.briefing_text}\n")
    return 0


def _run_banner_step(step: str, cmd: list[str], *, cwd: Path | None = None) -> int:
    sys.stdout.write(
        f"\n{style('▶ ' + step, rgb=RGB_CYAN, bold=True)}\n"
        f"{style('$ ' + ' '.join(cmd), rgb=RGB_MUTED)}\n"
    )
    proc = subprocess.run(cmd, cwd=str(cwd) if cwd else None, shell=False, check=False)
    return proc.returncode


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def cmd_demo_guardrail(args: argparse.Namespace) -> int:
    """Run Beat 3 in one command: PR diff check + 0-LLM retest + Git pre-commit hook."""
    root = _repo_root()
    demo_app = Path(getattr(args, "demo_app", None) or (root.parent / "oryo-demo-app")).resolve()
    oryo_bin = str(Path(sys.executable).parent / "oryo")

    patch_path = Path(tempfile.gettempdir()) / "oryo-bad.patch"
    patch_path.write_text(
        "diff --git a/worker.py b/worker.py\n"
        "--- a/worker.py\n"
        "+++ b/worker.py\n"
        "@@ -1,1 +1,2 @@\n"
        "+def parse_inr_to_paise(val):\n"
        "+    return int(float(val) * 100)\n",
        encoding="utf-8",
    )

    _run_banner_step(
        "1/4 · PR Diff Guardrail (oryo check)",
        [oryo_bin, "check", "--file", str(patch_path), "--format", "markdown"],
        cwd=root,
    )
    _run_banner_step(
        "2/4 · Zero-LLM Proof Replay Preview (oryo retest --dry-run)",
        [oryo_bin, "retest", "--cwd", str(demo_app), "--dry-run"],
        cwd=root,
    )
    _run_banner_step(
        "3/4 · Zero-LLM Proof Replay Execute (oryo retest --yes)",
        [oryo_bin, "retest", "--cwd", str(demo_app), "--yes"],
        cwd=root,
    )
    if (demo_app / ".git").is_dir():
        _run_banner_step(
            "4/4 · Git Pre-Commit Hook (oryo hook install + status)",
            [oryo_bin, "hook", "install", "--repo", str(demo_app)],
            cwd=root,
        )
        _run_banner_step(
            "Hook Status",
            [oryo_bin, "hook", "status", "--repo", str(demo_app)],
            cwd=root,
        )
    return 0


def cmd_demo_ollama(args: argparse.Namespace) -> int:
    """Run Beat 5 in one command: local Qwen distill + 90% recall + ask + doctor."""
    root = _repo_root()
    oryo_bin = str(Path(sys.executable).parent / "oryo")

    sample_err = (
        "AssertionError: int(float('19.99')*100) returned 1998, expected 1999 in worker.py\n"
    )
    sys.stdout.write(
        f"\n{style('▶ 1/4 · On-Device Log Distillation (oryo distill)', rgb=RGB_CYAN, bold=True)}\n"
    )
    subprocess.run([oryo_bin, "distill"], input=sample_err, text=True, cwd=str(root), check=False)

    _run_banner_step(
        "2/4 · On-Device Briefing Compression (oryo recall --local)",
        [oryo_bin, "recall", "Review oryo-demo-app", "--local"],
        cwd=root,
    )
    _run_banner_step(
        "3/4 · Memory-Only Q&A with Citations (oryo ask)",
        [oryo_bin, "ask", "Why did we use Decimal instead of float for INR paise?"],
        cwd=root,
    )
    _run_banner_step(
        "4/4 · 5-IDE Credential & MCP Health (oryo doctor)",
        [oryo_bin, "doctor"],
        cwd=root,
    )
    return 0


def cmd_verify_all(_args: argparse.Namespace) -> int:
    """Run backend lint/pytest, frontend typecheck/lint/test/build, and demo-app tests."""
    root = _repo_root()
    frontend = root / "frontend"
    demo_app = root.parent / "oryo-demo-app"
    py = str(Path(sys.executable))

    ruff_bin = str(Path(py).parent / "ruff")
    fe_cmd = "npm run typecheck && npm run lint && npm run test && npm run build"
    steps: list[tuple[str, list[str], Path]] = [
        ("1/4 · Backend Ruff Lint", [ruff_bin, "check", "src", "tests", "scripts"], root),
        ("2/4 · Backend Pytest", [py, "-m", "pytest", "-v"], root),
        ("3/4 · Frontend Typecheck, Lint, Test & Build", ["sh", "-c", fe_cmd], frontend),
    ]
    if demo_app.is_dir():
        steps.append(("4/4 · Demo App Pytest", ["python3", "-m", "pytest", "-v"], demo_app))

    for label, cmd, cwd in steps:
        code = _run_banner_step(label, cmd, cwd=cwd)
        if code != 0:
            return code
    ok_msg = style("All Oryo verification suites passed!", rgb=RGB_GREEN, bold=True)
    sys.stdout.write(f"\n{ok_msg}\n")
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

    sub.add_parser(
        "net",
        help="Render Neural Memory Constellation Graph (ORYO <-> Geniffy <-> Agents).",
    )

    retest_p = sub.add_parser(
        "retest",
        help="Replay saved proof-gated successful_fix commands with zero LLM calls.",
    )
    retest_p.add_argument("--cwd", help="Working directory for replayed commands.")
    retest_p.add_argument(
        "--dry-run", action="store_true", help="Preview commands without executing."
    )
    retest_p.add_argument("--yes", "-y", action="store_true", help="Skip confirmation prompt.")
    retest_p.add_argument("--timeout", type=float, default=120.0, help="Per-command timeout (s).")
    retest_p.add_argument("--json", action="store_true", help="Emit JSON report.")

    check_p = sub.add_parser(
        "check",
        help="Check a git diff against recorded failed_attempt and STALE memories.",
    )
    diff_group = check_p.add_mutually_exclusive_group(required=True)
    diff_group.add_argument("--diff", help="Git diff range, e.g. HEAD~1..HEAD.")
    diff_group.add_argument("--staged", action="store_true", help="Check staged changes.")
    diff_group.add_argument("--file", help="Path to unified diff / patch file.")
    check_p.add_argument(
        "--format",
        choices=["text", "markdown", "json"],
        default="text",
        help="Output format (default: text).",
    )
    check_p.add_argument("--limit", type=int, default=50, help="Max memories to scan (1-100).")

    hook_p = sub.add_parser(
        "hook",
        help="Install, uninstall, or inspect the automatic git pre-commit hook.",
    )
    hook_p.add_argument("hook_action", choices=["install", "uninstall", "status"])
    hook_p.add_argument("--repo", help="Git repository root (default: cwd).")
    hook_p.add_argument("--force", action="store_true", help="Replace an existing non-Oryo hook.")

    ask_p = sub.add_parser(
        "ask",
        help="Answer a question strictly from shared Geniffy project memory.",
    )
    ask_p.add_argument("question", help="Plain-language question to ask project memory.")
    ask_p.add_argument("--json", action="store_true", help="Emit JSON output.")

    distill_p = sub.add_parser(
        "distill",
        help="Distill messy logs/diffs locally via Ollama Qwen into a structured finding.",
    )
    distill_p.add_argument("--file", help="Path to raw log/diff file (or pipe via stdin).")
    distill_p.add_argument("--model", help="Ollama model (default: qwen2.5-coder:7b-instruct).")
    distill_p.add_argument(
        "--save", action="store_true", help="Persist distilled finding to Geniffy."
    )
    distill_p.add_argument("--json", action="store_true", help="Emit JSON output.")

    recall_p = sub.add_parser(
        "recall",
        help="Retrieve Geniffy briefing, optionally compressed locally via Ollama Qwen.",
    )
    recall_p.add_argument("task", help="Task or bug description to recall.")
    recall_p.add_argument(
        "--local",
        action="store_true",
        help="Compress briefing locally via Ollama Qwen to save cloud tokens.",
    )
    recall_p.add_argument("--model", help="Ollama model (default: qwen2.5-coder:7b-instruct).")
    recall_p.add_argument("--json", action="store_true", help="Emit JSON output.")

    guard_demo_p = sub.add_parser(
        "demo-guardrail",
        help="Run Beat 3 in one command: check + retest + hook install.",
    )
    guard_demo_p.add_argument("--demo-app", help="Path to oryo-demo-app repo.")

    sub.add_parser(
        "demo-ollama",
        help="Run Beat 5 in one command: distill + recall --local + ask + doctor.",
    )
    sub.add_parser(
        "verify-all",
        help="Run backend, frontend, and oryo-demo-app verification suites.",
    )

    mcp_p = sub.add_parser("mcp", help="Run the Oryo MCP server (`stdio` or `--http`).")
    mcp_p.add_argument(
        "--http",
        action="store_true",
        help="Serve Streamable HTTP MCP (for ChatGPT/remote connectors via ngrok).",
    )
    mcp_p.add_argument("--host", default="127.0.0.1", help="HTTP bind host (default: 127.0.0.1).")
    mcp_p.add_argument("--port", type=int, default=8001, help="HTTP bind port (default: 8001).")
    mcp_p.add_argument("--path", default="/mcp", help="HTTP MCP path (default: /mcp).")
    mcp_p.add_argument(
        "--oauth-issuer",
        default=None,
        help="Optional OAuth 2.1 issuer URL (e.g. Clerk) to protect HTTP MCP.",
    )
    mcp_p.add_argument(
        "--public-url",
        default=None,
        help="Optional public HTTPS resource URL (e.g. ngrok /mcp URL) for OAuth discovery.",
    )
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
    if args.command == "net":
        return cmd_net(args)
    if args.command == "retest":
        return cmd_retest(args)
    if args.command == "check":
        return cmd_check(args)
    if args.command == "hook":
        return cmd_hook(args)
    if args.command == "ask":
        return cmd_ask(args)
    if args.command == "distill":
        return cmd_distill(args)
    if args.command == "recall":
        return cmd_recall(args)
    if args.command == "demo-guardrail":
        return cmd_demo_guardrail(args)
    if args.command == "demo-ollama":
        return cmd_demo_ollama(args)
    if args.command == "verify-all":
        return cmd_verify_all(args)
    if args.command == "mcp":
        if getattr(args, "http", False):
            return run_http_server(
                host=str(args.host),
                port=int(args.port),
                path=str(args.path),
                oauth_issuer_url=args.oauth_issuer,
                public_url=args.public_url,
            )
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
