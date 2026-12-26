"""Tests for `oryo hook`, `oryo ask`, and FastAPI `/ask` + `/graph` endpoints."""

from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from memora.api.main import create_app
from memora.config.settings import BackendSettings
from memora.core.exceptions import MemoraError
from memora.db.base import Base
from memora.db.session import create_db_engine
from memora.integrations.geniffy.client import GeniffyClientWrapper
from memora.integrations.geniffy.operations import GeniffyMemory
from memora.services.memory import ApplicationMemoryService
from memora.workflows.hooks import (
    ORYO_HOOK_MARKER,
    inspect_pre_commit_hook,
    install_pre_commit_hook,
    uninstall_pre_commit_hook,
)


def test_git_hook_install_status_and_uninstall(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()

    assert inspect_pre_commit_hook(tmp_path)["installed"] is False
    hook_path = install_pre_commit_hook(tmp_path, fallback_bin="/usr/local/bin/oryo")
    assert hook_path.exists()
    assert os.access(hook_path, os.X_OK)
    content = hook_path.read_text(encoding="utf-8")
    assert ORYO_HOOK_MARKER in content
    assert "check --staged" in content

    info = inspect_pre_commit_hook(tmp_path)
    assert info["installed"] is True
    assert info["executable"] is True

    assert uninstall_pre_commit_hook(tmp_path) is True
    assert not hook_path.exists()
    assert uninstall_pre_commit_hook(tmp_path) is False


def test_git_hook_refuses_to_overwrite_or_delete_custom_hook(tmp_path: Path) -> None:
    hook_dir = tmp_path / ".git" / "hooks"
    hook_dir.mkdir(parents=True)
    hook_path = hook_dir / "pre-commit"
    hook_path.write_text("#!/bin/sh\necho custom\n", encoding="utf-8")

    with pytest.raises(MemoraError, match="non-Oryo"):
        install_pre_commit_hook(tmp_path)
    with pytest.raises(MemoraError, match="non-Oryo"):
        uninstall_pre_commit_hook(tmp_path)

    # --force replaces safely
    install_pre_commit_hook(tmp_path, force=True)
    assert ORYO_HOOK_MARKER in hook_path.read_text(encoding="utf-8")


def test_geniffy_ask_and_graph_wrapper() -> None:
    wrapper = MagicMock()
    wrapper.settings.geniffy_project_space = "memora_studio1"
    wrapper.settings.memora_project_id = "memora_studio1"
    wrapper.client.ask.return_value = SimpleNamespace(
        question="Float or Decimal?",
        answer="Use Decimal ROUND_HALF_UP.",
        memories=[SimpleNamespace(id=9, text="Decimal prevents 19.99 truncation.")],
        message=None,
        clash=True,
        why="Older note mentioned float.",
    )
    wrapper.client.graph.return_value = {
        "nodes": [{"id": "n1", "name": "Kiro", "type": "agent"}],
        "edges": [],
        "possible_duplicates": [],
        "typing": False,
    }
    mem = GeniffyMemory(wrapper)
    ans = mem.ask("Float or Decimal?")
    assert ans.answer == "Use Decimal ROUND_HALF_UP."
    assert ans.clash is True
    assert ans.memories[0].id == 9

    graph = mem.graph(history=False)
    assert len(graph["nodes"]) == 1


def test_fastapi_ask_and_graph_endpoints() -> None:
    settings = BackendSettings(
        _env_file=None,
        database_url="sqlite:///:memory:",
        memora_env="test",
        memora_auth_secret="test-signing-secret-with-at-least-32-chars",
        geniffy_api_key="gnf_live_api_test_key_987654",
        geniffy_project_space="memora_studio1",
    )
    engine = create_db_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    mock_sdk = MagicMock()
    scoped_sdk = MagicMock()
    scoped_sdk.ask.return_value = SimpleNamespace(
        question="Why did float fail?",
        answer="Binary float truncates 19.99 to 1998 paise.",
        memories=[SimpleNamespace(id=15, text="Use Decimal for INR paise.")],
        message=None,
        clash=True,
        why="Conflicting legacy note.",
    )
    scoped_sdk.graph.return_value = {
        "nodes": [
            {"id": "kiro", "name": "Kiro", "type": "agent"},
            {"id": "bug1", "name": "Float Bug", "type": "bug"},
        ],
        "edges": [{"source": "kiro", "target": "bug1", "current": True}],
        "possible_duplicates": [],
        "typing": False,
    }
    mock_sdk.space.return_value = scoped_sdk

    wrapper = GeniffyClientWrapper(settings.to_geniffy_settings(), sdk_client=mock_sdk)
    app = create_app(
        settings=settings,
        engine=engine,
        memory_service=ApplicationMemoryService(settings, base_wrapper=wrapper),
    )

    with TestClient(app) as client:
        reg = client.post(
            "/api/auth/register",
            json={
                "email": "wow@example.com",
                "display_name": "Wow Tester",
                "password": "StrongPass123!",
            },
        )
        headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
        proj = client.post("/api/projects", headers=headers, json={"name": "Wow Proj"}).json()
        pid = proj["id"]

        ask_res = client.post(
            f"/api/projects/{pid}/memory/ask",
            headers=headers,
            json={"question": "Why did float fail?"},
        )
        assert ask_res.status_code == 200
        body = ask_res.json()
        assert body["clash"] is True
        assert body["memories"][0]["id"] == 15

        graph_res = client.get(f"/api/projects/{pid}/memory/graph", headers=headers)
        assert graph_res.status_code == 200
        assert len(graph_res.json()["nodes"]) == 2
        assert len(graph_res.json()["edges"]) == 1

        events = client.get(f"/api/projects/{pid}/audit-events", headers=headers).json()["items"]
        assert any(e["event_type"] == "memory.asked" for e in events)
