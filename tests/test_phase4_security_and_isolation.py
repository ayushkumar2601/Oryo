"""Phase 4 security, secret-redaction, and cross-project isolation regression tests."""

from __future__ import annotations

import os
import uuid
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from memora.api.main import create_app
from memora.config.settings import load_backend_settings, load_settings
from memora.core.exceptions import (
    ConfigurationError,
    SecretContentError,
    WorkflowValidationError,
)
from memora.core.models import ConfidenceLevel, FindingCategory
from memora.db.base import Base
from memora.integrations.geniffy import GeniffyClientWrapper, GeniffyMemory
from memora.services.memory import ApplicationMemoryService
from memora.workflows.session import MemoraWorkflow


def _make_client() -> tuple[TestClient, MagicMock]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(engine)

    settings = load_backend_settings(
        overrides={
            "database_url": "sqlite+pysqlite:///:memory:",
            "memora_auth_secret": "phase4-security-test-secret-over-32-chars",
            "memora_env": "test",
            "geniffy_api_key": "gnf_live_phase4_test_secret_token_99999",
            "geniffy_project_space": "memora_studio1",
        }
    )

    mock_sdk = MagicMock()
    mock_scoped = MagicMock()
    mock_sdk.space.return_value = mock_scoped
    mock_scoped.briefing_full.return_value = {
        "project": "team_alice_private",
        "briefing": "<memory>XSS <script>alert(1)</script></memory>",
        "now": [],
        "due": [],
        "lessons": [],
        "episodes": [],
        "attempts": [],
        "memories": [],
    }
    mock_scoped.memories.list.return_value = []
    mock_scoped.memories.correct.return_value = {"status": "corrected"}
    mock_search = MagicMock(memories=[], saved=[], lessons=[], episodes=[], intentions=[])
    mock_scoped.search_full.return_value = mock_search

    wrapper = GeniffyClientWrapper(settings.to_geniffy_settings(), sdk_client=mock_sdk)
    memory_service = ApplicationMemoryService(settings, base_wrapper=wrapper)
    app = create_app(settings=settings, engine=engine, memory_service=memory_service)
    return TestClient(app), mock_scoped


def _register(client: TestClient, email: str, name: str) -> dict[str, str]:
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "display_name": name, "password": "StrongPassword123!"},
    )
    assert resp.status_code == 201
    return resp.json()


def test_unauthenticated_and_invalid_tokens_rejected_across_protected_endpoints() -> None:
    client, _ = _make_client()
    pid = uuid.uuid4()
    sid = uuid.uuid4()
    aid = uuid.uuid4()

    protected_calls = [
        ("GET", "/api/auth/me", None),
        ("GET", "/api/projects", None),
        ("POST", "/api/projects", {"name": "Blocked", "slug": "blocked"}),
        ("GET", f"/api/projects/{pid}", None),
        ("GET", f"/api/projects/{pid}/sessions", None),
        ("GET", f"/api/sessions/{sid}", None),
        ("GET", f"/api/projects/{pid}/handoffs", None),
        ("GET", f"/api/projects/{pid}/agents", None),
        ("PATCH", f"/api/agents/{aid}", {"connection_status": "connected"}),
        ("POST", f"/api/projects/{pid}/memory/briefing", {"cue": "pool"}),
        ("GET", f"/api/projects/{pid}/memory/context", None),
        ("GET", f"/api/projects/{pid}/evaluations", None),
        ("GET", f"/api/projects/{pid}/audit-events", None),
    ]

    for method, url, payload in protected_calls:
        res_anon = client.request(method, url, json=payload)
        assert res_anon.status_code == 401, f"{method} {url} allowed unauthenticated caller"

        res_bad = client.request(
            method, url, json=payload, headers={"Authorization": "Bearer invalid.jwt.token"}
        )
        assert res_bad.status_code == 401, f"{method} {url} accepted forged JWT"


def test_full_cross_user_project_isolation_and_no_secret_exposure() -> None:
    client, _ = _make_client()
    with client:
        alice = _register(client, "alice.sec@example.com", "Alice")
        bob = _register(client, "bob.sec@example.com", "Bob")
        alice_hdr = {"Authorization": f"Bearer {alice['access_token']}"}
        bob_hdr = {"Authorization": f"Bearer {bob['access_token']}"}

        proj_resp = client.post(
            "/api/projects",
            headers=alice_hdr,
            json={
                "name": "Alice Private",
                "slug": "alice-private",
                "geniffy_space_name": "team_alice_private",
            },
        )
        assert proj_resp.status_code == 201
        pid = proj_resp.json()["id"]

        agent_id = client.post(
            f"/api/projects/{pid}/agents",
            headers=alice_hdr,
            json={"provider": "CODEX", "display_name": "Alice Codex"},
        ).json()["id"]

        session_id = client.post(
            f"/api/projects/{pid}/sessions",
            headers=alice_hdr,
            json={"agent_id": agent_id, "task_title": "Private task"},
        ).json()["id"]

        client.post(
            f"/api/sessions/{session_id}/handoff",
            headers=alice_hdr,
            json={"done": ["Done"], "next": [], "broken": []},
        )

        # User B (Bob) must receive 403 across every User A resource
        bob_forbidden = [
            client.get(f"/api/projects/{pid}", headers=bob_hdr),
            client.patch(f"/api/projects/{pid}", headers=bob_hdr, json={"name": "Hijacked"}),
            client.get(f"/api/projects/{pid}/members", headers=bob_hdr),
            client.post(
                f"/api/projects/{pid}/members",
                headers=bob_hdr,
                json={"teammate_identity": "bob.sec@example.com"},
            ),
            client.get(f"/api/projects/{pid}/agents", headers=bob_hdr),
            client.patch(
                f"/api/agents/{agent_id}",
                headers=bob_hdr,
                json={"connection_status": "connected"},
            ),
            client.get(f"/api/projects/{pid}/sessions", headers=bob_hdr),
            client.get(f"/api/sessions/{session_id}", headers=bob_hdr),
            client.get(f"/api/sessions/{session_id}/attempts", headers=bob_hdr),
            client.get(f"/api/sessions/{session_id}/handoff", headers=bob_hdr),
            client.get(f"/api/projects/{pid}/handoffs", headers=bob_hdr),
            client.post(
                f"/api/projects/{pid}/memory/briefing", headers=bob_hdr, json={"cue": "secret"}
            ),
            client.get(f"/api/projects/{pid}/memory/context", headers=bob_hdr),
            client.post(
                f"/api/projects/{pid}/memory/correct",
                headers=bob_hdr,
                json={"memory_id": "1", "corrected_content": "hijack"},
            ),
            client.get(f"/api/projects/{pid}/evaluations", headers=bob_hdr),
            client.get(f"/api/projects/{pid}/audit-events", headers=bob_hdr),
        ]
        for resp in bob_forbidden:
            assert resp.status_code == 403, f"Expected 403 for Bob on {resp.request.url}"

        # Verify evaluation session_id cross-project injection is rejected (404)
        bob_pid = client.post(
            "/api/projects",
            headers=bob_hdr,
            json={"name": "Bob Project", "slug": "bob-proj", "geniffy_space_name": "team_bob"},
        ).json()["id"]
        cross_eval = client.post(
            f"/api/projects/{bob_pid}/evaluations",
            headers=bob_hdr,
            json={
                "session_id": session_id,
                "task_label": "cross-project-inject",
                "memory_mode": "on",
                "agent_provider": "CODEX",
            },
        )
        assert cross_eval.status_code == 404

        # Verify Geniffy API key and auth secret never leak in project/briefing/eval payloads
        briefing = client.post(
            f"/api/projects/{pid}/memory/briefing",
            headers=alice_hdr,
            json={"cue": "Inspect pool"},
        )
        assert briefing.status_code == 200
        dumped_responses = (
            proj_resp.text
            + briefing.text
            + cross_eval.text
            + client.get("/api/projects", headers=alice_hdr).text
        )
        assert "gnf_live_phase4_test_secret_token_99999" not in dumped_responses
        assert "phase4-security-test-secret-over-32-chars" not in dumped_responses


def test_secret_rejection_and_space_override_blocking() -> None:
    client, _ = _make_client()
    with client:
        alice = _register(client, "secret.guard@example.com", "Guard")
        hdr = {"Authorization": f"Bearer {alice['access_token']}"}
        pid = client.post(
            "/api/projects",
            headers=hdr,
            json={"name": "GuardProj", "slug": "guard-proj", "geniffy_space_name": "team_guard"},
        ).json()["id"]

        # Attempt to pass arbitrary Geniffy space override is rejected (extra="forbid" -> 422)
        space_override = client.post(
            f"/api/projects/{pid}/memory/briefing",
            headers=hdr,
            json={"cue": "pool", "geniffy_space_name": "other_space"},
        )
        assert space_override.status_code == 422

        # Attempt to save secret token in session/attempt/correction is rejected (422)
        sess = client.post(
            f"/api/projects/{pid}/sessions",
            headers=hdr,
            json={"task_title": "Valid session"},
        ).json()
        secret_attempt = client.post(
            f"/api/sessions/{sess['id']}/attempts",
            headers=hdr,
            json={
                "approach": "Use token gnf_live_exposed_secret_123456",
                "reason": "Testing secret blocker",
                "outcome": "failed",
            },
        )
        assert secret_attempt.status_code == 422


def test_mcp_workflow_fail_closed_and_project_boundary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("GENIFFY_API_KEY", raising=False)
    monkeypatch.setattr(
        os, "environ", {k: v for k, v in os.environ.items() if k != "GENIFFY_API_KEY"}
    )
    with pytest.raises(ConfigurationError):
        load_settings(env_file=tmp_path / "missing.env")

    settings = load_settings(
        env_file=None,
        overrides={
            "geniffy_api_key": "gnf_live_mcp_guard_test_12345",
            "geniffy_project_space": "memora_studio1",
            "memora_project_id": "memora_studio1",
        },
    )
    mock_sdk = MagicMock()
    mock_sdk.briefing_full.return_value = {
        "project": "memora_studio1",
        "briefing": "",
        "now": [],
        "due": [],
        "lessons": [],
        "episodes": [],
        "attempts": [],
        "memories": [],
    }
    mock_sdk.search_full.return_value = MagicMock(
        memories=[], saved=[], lessons=[], episodes=[], intentions=[]
    )
    wrapper = GeniffyClientWrapper(settings, sdk_client=mock_sdk)
    wf = MemoraWorkflow(GeniffyMemory(wrapper))

    # Mismatched project_id fails closed rather than silently creating isolated space
    with pytest.raises(WorkflowValidationError):
        wf.start_session(task="Check pool bug", agent_name="codex", project_id="other_project")

    sess = wf.start_session(task="Check pool bug", agent_name="codex", project_id="memora_studio1")
    assert wf.record_finding is not None
    with pytest.raises(SecretContentError):
        wf.record_finding(
            session_id=sess.session_id,
            category=FindingCategory.BUG_DISCOVERY,
            title="Leaked key test",
            content="Do not store sk-abcdef1234567890abcdef1234567890",
            evidence=None,
            files_affected=[],
            confidence=ConfidenceLevel.VERIFIED,
        )
