"""Unit and integration tests for the `oryo` distribution CLI and agent skill."""

from __future__ import annotations

import io
import json
import os
import stat
import tomllib
from pathlib import Path

from pytest import MonkeyPatch

from memora.cli.credentials import read_env_value, write_credentials_env
from memora.cli.main import main, setup_entrypoint
from memora.cli.scaffold import scaffold_workspace_protocols
from memora.integrations.geniffy.client import AuthStatus, SkillsReviewStatus
from memora.mcp.server import resolve_credentials_env_file

_TEST_KEY = "gnf_live_cli_test_key_1234567890"


def test_resolve_credentials_env_file_precedence(
    tmp_path: Path,
    monkeypatch: MonkeyPatch,
) -> None:
    workspace = tmp_path / "repo"
    workspace.mkdir()
    creds_file = tmp_path / "user" / "credentials.env"
    creds_file.parent.mkdir(parents=True)
    creds_file.write_text(f"GENIFFY_API_KEY={_TEST_KEY}\n", encoding="utf-8")

    monkeypatch.delenv("GENIFFY_API_KEY", raising=False)
    monkeypatch.setenv("ORYO_CREDENTIALS_FILE", str(creds_file))

    # Local .env without GENIFFY_API_KEY must NOT shadow user credentials.env.
    local_env = workspace / ".env"
    local_env.write_text("DATABASE_URL=sqlite:///local.db\n", encoding="utf-8")
    assert resolve_credentials_env_file(cwd=workspace) == creds_file

    # Workspace .env WITH GENIFFY_API_KEY overrides user credentials.env.
    local_env.write_text(f"GENIFFY_API_KEY={_TEST_KEY}\n", encoding="utf-8")
    assert resolve_credentials_env_file(cwd=workspace) == local_env

    # Explicit environment GENIFFY_API_KEY takes top priority (returns None).
    monkeypatch.setenv("GENIFFY_API_KEY", _TEST_KEY)
    assert resolve_credentials_env_file(cwd=workspace) is None


def test_write_credentials_env_permissions_and_read_back(tmp_path: Path) -> None:
    creds_path = tmp_path / "config" / "oryo" / "credentials.env"
    write_credentials_env(
        creds_path,
        api_key=_TEST_KEY,
        space="team_alpha",
        project_id="team_alpha",
    )

    assert creds_path.is_file()
    if os.name == "posix":
        assert stat.S_IMODE(creds_path.stat().st_mode) == 0o600
    assert read_env_value(creds_path, "GENIFFY_API_KEY") == _TEST_KEY
    assert read_env_value(creds_path, "GENIFFY_PROJECT_SPACE") == "team_alpha"
    assert read_env_value(creds_path, "MEMORA_PROJECT_ID") == "team_alpha"


def test_oryo_init_wires_all_agents_preserves_siblings_and_migrates_legacy(
    tmp_path: Path,
    monkeypatch: MonkeyPatch,
) -> None:
    home = tmp_path / "home"
    workspace = tmp_path / "workspace"
    workspace.mkdir(parents=True)
    creds_path = tmp_path / "oryo-creds" / "credentials.env"

    kiro_path = home / ".kiro" / "settings" / "mcp.json"
    kiro_path.parent.mkdir(parents=True)
    kiro_path.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "devrelay-gateway": {"command": "devrelay", "args": []},
                    "memora": {"command": "old-memora", "args": []},
                }
            }
        ),
        encoding="utf-8",
    )

    codex_path = home / ".codex" / "config.toml"
    codex_path.parent.mkdir(parents=True)
    codex_path.write_text('model = "gpt-5"\n\n[mcp_servers.memora]\ncommand = "old"\n', "utf-8")

    monkeypatch.delenv("GENIFFY_API_KEY", raising=False)
    monkeypatch.setenv("ORYO_CREDENTIALS_FILE", str(creds_path))
    monkeypatch.setattr(
        "memora.cli.main.verify_geniffy_credentials",
        lambda **_: (
            AuthStatus(authenticated=True, space="team_oryo", limited=True),
            SkillsReviewStatus(review_first=True, waiting_lessons=0, rules_count=1),
        ),
    )
    monkeypatch.setattr("sys.stdin", io.StringIO(_TEST_KEY + "\n"))

    exit_code = main(
        [
            "init",
            "--space",
            "team_oryo",
            "--agents",
            "all",
            "--scope",
            "both",
            "--scaffold",
            "--yes",
            "--api-key-stdin",
            "--home",
            str(home),
            "--workspace",
            str(workspace),
        ]
    )
    assert exit_code == 0
    assert read_env_value(creds_path, "GENIFFY_API_KEY") == _TEST_KEY

    kiro_data = json.loads(kiro_path.read_text(encoding="utf-8"))
    assert "devrelay-gateway" in kiro_data["mcpServers"]
    assert "memora" not in kiro_data["mcpServers"]
    assert kiro_data["mcpServers"]["oryo"]["env"]["GENIFFY_PROJECT_SPACE"] == "team_oryo"
    assert _TEST_KEY not in kiro_path.read_text(encoding="utf-8")

    antigravity_path = home / ".gemini" / "config" / "mcp_config.json"
    gemini_path = home / ".gemini" / "settings.json"
    claude_path = workspace / ".mcp.json"
    for cfg_path in (antigravity_path, gemini_path, claude_path):
        assert cfg_path.is_file()
        raw = cfg_path.read_text(encoding="utf-8")
        assert _TEST_KEY not in raw
        parsed = json.loads(raw)
        assert "oryo" in parsed["mcpServers"]

    codex_parsed = tomllib.loads(codex_path.read_text(encoding="utf-8"))
    assert codex_parsed["model"] == "gpt-5"
    assert "memora" not in codex_parsed["mcp_servers"]
    assert codex_parsed["mcp_servers"]["oryo"]["env"]["GENIFFY_PROJECT_SPACE"] == "team_oryo"
    assert _TEST_KEY not in codex_path.read_text(encoding="utf-8")

    assert (workspace / "AGENTS.md").is_file()
    assert (workspace / "CLAUDE.md").is_file()
    assert (workspace / ".kiro" / "steering" / "oryo-protocol.md").is_file()


def test_scaffold_workspace_protocols_is_idempotent(tmp_path: Path) -> None:
    agents_file = tmp_path / "AGENTS.md"
    agents_file.write_text("# Custom Repo Rules\n\nAlways run pytest.\n", encoding="utf-8")

    first = scaffold_workspace_protocols(
        tmp_path,
        space="team_oryo",
        project_id="team_oryo",
        agents=["kiro"],
    )
    assert first[agents_file] == "appended"

    second = scaffold_workspace_protocols(
        tmp_path,
        space="team_oryo",
        project_id="team_oryo",
        agents=["kiro"],
    )
    assert second[agents_file] == "updated"

    content = agents_file.read_text(encoding="utf-8")
    assert "# Custom Repo Rules" in content
    assert content.count("<!-- ORYO:START -->") == 1

    manual_dir = tmp_path / "manual"
    manual_dir.mkdir()
    manual_agents = manual_dir / "AGENTS.md"
    manual_agents.write_text(
        "# Handcrafted\nCall memora_start_session and memora_finish_session.\n",
        encoding="utf-8",
    )
    third = scaffold_workspace_protocols(
        manual_dir,
        space="team_oryo",
        project_id="team_oryo",
        agents=[],
    )
    assert third[manual_agents] == "unchanged"


def test_oryo_doctor_detects_conflicts_and_passes_when_clean(
    tmp_path: Path,
    monkeypatch: MonkeyPatch,
    capsys,
) -> None:
    home = tmp_path / "home"
    workspace = tmp_path / "workspace"
    workspace.mkdir(parents=True)
    creds_path = tmp_path / "creds" / "credentials.env"
    write_credentials_env(creds_path, api_key=_TEST_KEY, space="team_oryo", project_id="team_oryo")

    monkeypatch.delenv("GENIFFY_API_KEY", raising=False)
    monkeypatch.setenv("ORYO_CREDENTIALS_FILE", str(creds_path))

    class _FakeWrapper:
        def __init__(self, _settings) -> None:
            pass

        def verify_auth(self) -> AuthStatus:
            return AuthStatus(authenticated=True, space="team_oryo", limited=True)

        def get_skills_review_status(self) -> SkillsReviewStatus:
            return SkillsReviewStatus(
                review_first=True,
                waiting_lessons=2,
                draft_lessons=1,
                open_findings=3,
            )

        def close(self) -> None:
            return None

    monkeypatch.setattr("memora.cli.main.GeniffyClientWrapper", _FakeWrapper)
    monkeypatch.setattr("memora.cli.telemetry.GeniffyClientWrapper", _FakeWrapper)

    kiro_path = home / ".kiro" / "settings" / "mcp.json"
    kiro_path.parent.mkdir(parents=True)
    kiro_path.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "oryo": {"command": "oryo-mcp", "args": [], "env": {}},
                    "memora": {"command": "oryo-mcp", "args": [], "env": {}},
                }
            }
        ),
        encoding="utf-8",
    )
    gemini_path = home / ".gemini" / "settings.json"
    gemini_path.parent.mkdir(parents=True)
    gemini_path.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "oryo": {
                        "command": "oryo-mcp",
                        "args": [],
                        "env": {"GENIFFY_API_KEY": _TEST_KEY},
                    }
                }
            }
        ),
        encoding="utf-8",
    )

    bad_code = main(["doctor", "--home", str(home), "--workspace", str(workspace)])
    bad_out = capsys.readouterr().out
    assert bad_code == 1
    assert "legacy_memora:DUPLICATE_CONFLICT" in bad_out
    assert "SECRET_IN_CONFIG" in bad_out

    # Clean configs -> doctor passes cleanly.
    kiro_path.write_text(
        json.dumps({"mcpServers": {"oryo": {"command": "oryo-mcp", "args": [], "env": {}}}}),
        encoding="utf-8",
    )
    gemini_path.write_text(
        json.dumps({"mcpServers": {"oryo": {"command": "oryo-mcp", "args": [], "env": {}}}}),
        encoding="utf-8",
    )
    good_code = main(["doctor", "--home", str(home), "--workspace", str(workspace)])
    good_out = capsys.readouterr().out
    assert good_code == 0
    assert "Geniffy auth  : OK" in good_out
    assert "oryo:OK" in good_out


def test_setup_entrypoint_delegates_to_init(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    home = tmp_path / "home"
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    creds_path = tmp_path / "creds" / "credentials.env"

    monkeypatch.delenv("GENIFFY_API_KEY", raising=False)
    monkeypatch.setenv("ORYO_CREDENTIALS_FILE", str(creds_path))
    monkeypatch.setattr(
        "memora.cli.main.verify_geniffy_credentials",
        lambda **_: (
            AuthStatus(authenticated=True, space="team_oryo", limited=True),
            SkillsReviewStatus(review_first=True, waiting_lessons=2),
        ),
    )
    monkeypatch.setattr("sys.stdin", io.StringIO(_TEST_KEY + "\n"))

    code = setup_entrypoint(
        [
            "--space",
            "team_oryo",
            "--agents",
            "antigravity",
            "--yes",
            "--api-key-stdin",
            "--home",
            str(home),
            "--workspace",
            str(workspace),
        ]
    )
    assert code == 0
    assert (home / ".gemini" / "config" / "mcp_config.json").is_file()


def test_shared_memory_skill_frontmatter_and_tools() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    skill_path = repo_root / "skills" / "oryo-shared-memory" / "SKILL.md"
    text = skill_path.read_text(encoding="utf-8")

    assert text.startswith("---\n")
    assert "name: oryo-shared-memory" in text
    assert "description:" in text
    assert "license: MIT" in text
    for tool_name in (
        "memora_start_session",
        "memora_search_history",
        "memora_record_finding",
        "memora_correct_memory",
        "memora_finish_session",
    ):
        assert tool_name in text
    assert "oryo init" in text
    assert "oryo doctor" in text


def test_oryo_stats_and_braille_graphs(
    tmp_path: Path,
    monkeypatch: MonkeyPatch,
    capsys,
) -> None:
    from memora.cli.graphs import (
        BarItem,
        LineSeries,
        braille_multiline_chart,
        hstack_panels,
        sparkline,
        vertical_bar_chart,
    )
    from memora.cli.ui import RGB_CYAN, RGB_GREEN, RGB_RED, render_panel

    monkeypatch.setenv("GENIFFY_API_KEY", _TEST_KEY)
    monkeypatch.setenv("GENIFFY_PROJECT_SPACE", "team_oryo")
    monkeypatch.setenv("FORCE_COLOR", "1")

    class _FakeWrapper:
        def __init__(self, _settings) -> None:
            pass

        def verify_auth(self) -> AuthStatus:
            return AuthStatus(authenticated=True, space="team_oryo", limited=True)

        def get_skills_review_status(self) -> SkillsReviewStatus:
            return SkillsReviewStatus(
                review_first=True,
                waiting_lessons=2,
                draft_lessons=1,
                open_findings=5,
            )

        def close(self) -> None:
            return None

    monkeypatch.setattr("memora.cli.telemetry.GeniffyClientWrapper", _FakeWrapper)

    chart = braille_multiline_chart(
        [
            LineSeries("Recall", [20.0, 60.0, 100.0], RGB_CYAN),
            LineSeries("Fail", [80.0, 40.0, 0.0], RGB_RED),
        ],
        width=20,
        height=4,
    )
    assert len(chart) == 6
    assert "▁" in sparkline([1, 2, 3], rgb=RGB_GREEN)
    bars = vertical_bar_chart([BarItem("Fixes", 5, RGB_GREEN), BarItem("Fails", 1, RGB_RED)])
    assert any("Fixes" in row for row in bars)

    stacked = hstack_panels(render_panel("L", ["left"]), render_panel("R", ["right"]))
    assert "left" in stacked and "right" in stacked

    home = tmp_path / "home"
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    code = main(["stats", "--home", str(home), "--workspace", str(workspace)])
    out = capsys.readouterr().out
    assert code == 0
    assert "MEMORY EFFICIENCY" in out
    assert "AGENT HEALTH & MEMORY GAUGES" in out
    assert "AGENT READINESS MATRIX" in out
    assert _TEST_KEY not in out


def test_oryo_demo_fast_and_color_banner(
    tmp_path: Path,
    monkeypatch: MonkeyPatch,
    capsys,
) -> None:
    monkeypatch.setenv("GENIFFY_API_KEY", _TEST_KEY)
    monkeypatch.setenv("GENIFFY_PROJECT_SPACE", "team_oryo")
    monkeypatch.setenv("MEMORA_PROJECT_ID", "team_oryo")
    monkeypatch.setenv("ORYO_CREDENTIALS_FILE", str(tmp_path / "missing_creds.env"))
    monkeypatch.setenv("FORCE_COLOR", "1")

    class _FakeWrapper:
        def __init__(self, _settings) -> None:
            pass

        def verify_auth(self) -> AuthStatus:
            return AuthStatus(authenticated=True, space="team_oryo", limited=True)

        def get_skills_review_status(self) -> SkillsReviewStatus:
            return SkillsReviewStatus(
                review_first=True,
                waiting_lessons=2,
                draft_lessons=1,
                open_findings=3,
            )

        def close(self) -> None:
            return None

    monkeypatch.setattr("memora.cli.main.GeniffyClientWrapper", _FakeWrapper)
    monkeypatch.setattr("memora.cli.telemetry.GeniffyClientWrapper", _FakeWrapper)
    monkeypatch.setattr(
        "memora.cli.main.verify_geniffy_credentials",
        lambda **_: (
            AuthStatus(authenticated=True, space="team_oryo", limited=True),
            SkillsReviewStatus(review_first=True, waiting_lessons=2),
        ),
    )

    async def _fake_probe(_cmd: str, _args: list[str]) -> list[str]:
        return [
            "memora_start_session",
            "memora_search_history",
            "memora_record_finding",
            "memora_correct_memory",
            "memora_finish_session",
        ]

    monkeypatch.setattr("memora.cli.main._probe_mcp_tools", _fake_probe)

    code = main(["demo", "--fast"])
    out = capsys.readouterr().out
    assert code == 0
    assert "\x1b[38;2;" in out
    assert "ORYO CLI" in out
    assert "STEP 1" in out
    assert "STEP 4" in out
    assert "STEP 5" in out
    assert "MEMORY EFFICIENCY" in out
    assert "memora_start_session" in out
    assert _TEST_KEY not in out

