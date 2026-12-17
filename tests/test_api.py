"""FastAPI Phase 2 endpoint, auth, isolation, pagination, and security tests."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import jwt
import pytest
from fastapi.testclient import TestClient

from memora.api.main import create_app
from memora.config.settings import BackendSettings, load_backend_settings
from memora.core.exceptions import ConfigurationError
from memora.db.base import Base
from memora.db.session import create_db_engine
from memora.integrations.geniffy.briefing import UNTRUSTED_MEMORY_NOTICE
from memora.integrations.geniffy.client import GeniffyClientWrapper
from memora.services.memory import ApplicationMemoryService


def _build_test_client(
    *, with_geniffy_key: bool = True
) -> tuple[TestClient, MagicMock, BackendSettings]:
    settings = BackendSettings(
        _env_file=None,
        database_url="sqlite:///:memory:",
        memora_env="test",
        memora_auth_secret="test-signing-secret-with-at-least-32-chars",
        geniffy_api_key="gnf_live_api_test_key_987654" if with_geniffy_key else None,
        geniffy_project_space="memora_studio1",
    )
    engine = create_db_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    mock_sdk = MagicMock()
    scoped_sdk = MagicMock()
    scoped_sdk.briefing_full.return_value = {
        "project": "memora-proj",
        "briefing": "Pool shutdown fix recorded.",
        "now": [],
        "due": [],
        "lessons": [],
        "episodes": [],
        "attempts": [],
        "memories": [{"id": 5, "text": "Close pool in lifespan."}],
    }
    scoped_sdk.search_full.return_value = {
        "memories": [
            SimpleNamespace(
                id=5,
                text="Close pool in lifespan.",
                kind="detail",
                about=None,
                status="current",
                said_at="2026-12-17T00:00:00Z",
                learned_at="2026-12-17T00:00:01Z",
                quote=None,
                source=SimpleNamespace(id="source:s5", title="Fix"),
            )
        ],
        "saved": [],
        "lessons": [],
        "episodes": [],
        "intentions": [],
    }
    scoped_sdk.memories.correct.return_value = {"id": 5, "status": "corrected"}
    mock_sdk.space.return_value = scoped_sdk

    if with_geniffy_key:
        wrapper = GeniffyClientWrapper(settings.to_geniffy_settings(), sdk_client=mock_sdk)
        memory_service = ApplicationMemoryService(settings, base_wrapper=wrapper)
    else:
        memory_service = ApplicationMemoryService(settings)

    app = create_app(settings=settings, engine=engine, memory_service=memory_service)
    return TestClient(app), scoped_sdk, settings


def _register_and_auth(
    client: TestClient, email: str, name: str, password: str = "StrongPass123!"
) -> dict:
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "display_name": name, "password": password},
    )
    assert resp.status_code == 201
    return resp.json()


def test_production_mode_requires_auth_secret(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("MEMORA_ENV", "production")
    monkeypatch.delenv("MEMORA_AUTH_SECRET", raising=False)
    with pytest.raises(ConfigurationError, match="MEMORA_AUTH_SECRET"):
        load_backend_settings(env_file=tmp_path / "missing.env")


def test_health_and_readiness_endpoints() -> None:
    client, _, _ = _build_test_client()
    with client:
        h = client.get("/health")
        assert h.status_code == 200
        assert h.json()["status"] == "ok"
        assert h.json()["service"] == "memora-api"
        assert client.app.title == "Oryo API"
        assert "X-Request-ID" in h.headers
        assert h.headers["X-Content-Type-Options"] == "nosniff"

        r = client.get("/health/ready")
        assert r.status_code == 200
        assert r.json() == {"status": "ready", "database": "ok", "geniffy_configured": True}


def test_readiness_returns_503_when_database_unreachable(monkeypatch: pytest.MonkeyPatch) -> None:
    client, _, _ = _build_test_client(with_geniffy_key=False)
    monkeypatch.setattr("memora.api.routers.health.check_db_health", lambda _engine: False)
    with client:
        r = client.get("/health/ready")
        assert r.status_code == 503
        assert r.json() == {
            "status": "unavailable",
            "database": "unreachable",
            "geniffy_configured": False,
        }


def test_auth_flow_rejects_bad_expired_and_unauthenticated_tokens() -> None:
    client, _, settings = _build_test_client()
    with client:
        assert client.get("/api/projects").status_code == 401

        auth_data = _register_and_auth(client, "alice@example.com", "Alice")
        assert "password_hash" not in str(auth_data)
        token = auth_data["access_token"]

        me_resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me_resp.status_code == 200

        bad_login = client.post(
            "/api/auth/login",
            json={"email": "alice@example.com", "password": "wrong-password"},
        )
        assert bad_login.status_code == 401

        expired_token = jwt.encode(
            {
                "sub": auth_data["user"]["id"],
                "email": "alice@example.com",
                "exp": int((datetime.now(UTC) - timedelta(minutes=5)).timestamp()),
            },
            settings.require_auth_secret(),
            algorithm="HS256",
        )
        expired_resp = client.get(
            "/api/auth/me", headers={"Authorization": f"Bearer {expired_token}"}
        )
        assert expired_resp.status_code == 401
        tampered_resp = client.get(
            "/api/auth/me", headers={"Authorization": "Bearer tampered.jwt.token"}
        )
        assert tampered_resp.status_code == 401


def test_project_isolation_and_owner_vs_member_rbac() -> None:
    client, _, _ = _build_test_client()
    with client:
        alice = _register_and_auth(client, "alice@example.com", "Alice")
        bob = _register_and_auth(client, "bob@example.com", "Bob")
        alice_hdr = {"Authorization": f"Bearer {alice['access_token']}"}
        bob_hdr = {"Authorization": f"Bearer {bob['access_token']}"}

        proj_resp = client.post(
            "/api/projects",
            headers=alice_hdr,
            json={
                "name": "Memora Core",
                "slug": "memora-core",
                "description": "Shared memory workspace",
                "geniffy_space_name": "team_memora_core",
            },
        )
        assert proj_resp.status_code == 201
        project_id = proj_resp.json()["id"]
        assert "gnf_live" not in proj_resp.text

        # Duplicate slug rejected cleanly
        dup_resp = client.post(
            "/api/projects",
            headers=alice_hdr,
            json={"name": "Dup", "slug": "memora-core", "geniffy_space_name": "team_other"},
        )
        assert dup_resp.status_code == 409

        # Bob cannot access Alice's private project or its memory
        assert client.get(f"/api/projects/{project_id}", headers=bob_hdr).status_code == 403
        assert (
            client.post(
                f"/api/projects/{project_id}/memory/briefing",
                headers=bob_hdr,
                json={"cue": "steal context"},
            ).status_code
            == 403
        )

        # Alice adds Bob as MEMBER
        mem_resp = client.post(
            f"/api/projects/{project_id}/members",
            headers=alice_hdr,
            json={"teammate_identity": "bob@example.com", "role": "member"},
        )
        assert mem_resp.status_code == 201
        assert mem_resp.json()["key_setup_instructions"]["geniffy_space"] == "team_memora_core"

        # Bob can read the project, but cannot perform owner-only updates/member additions
        assert client.get(f"/api/projects/{project_id}", headers=bob_hdr).status_code == 200
        assert (
            client.patch(
                f"/api/projects/{project_id}",
                headers=bob_hdr,
                json={"name": "Hijacked"},
            ).status_code
            == 403
        )
        assert (
            client.post(
                f"/api/projects/{project_id}/members",
                headers=bob_hdr,
                json={"teammate_identity": "eve@example.com", "role": "member"},
            ).status_code
            == 403
        )


def test_full_phase2_crud_and_memory_endpoints() -> None:
    client, scoped_sdk, _ = _build_test_client()
    with client:
        alice = _register_and_auth(client, "alice@example.com", "Alice")
        hdr = {"Authorization": f"Bearer {alice['access_token']}"}

        proj = client.post(
            "/api/projects",
            headers=hdr,
            json={"name": "Oryo", "slug": "oryo-core", "geniffy_space_name": "team_oryo_core"},
        ).json()
        pid = proj["id"]

        # Pagination check
        client.post(
            "/api/projects",
            headers=hdr,
            json={"name": "Second", "slug": "oryo-second", "geniffy_space_name": "team_oryo_2"},
        )
        page = client.get("/api/projects?limit=1&offset=0", headers=hdr).json()
        assert page["total"] == 2
        assert len(page["items"]) == 1

        # Agent registration (starts registered, not connected)
        agent = client.post(
            f"/api/projects/{pid}/agents",
            headers=hdr,
            json={"provider": "CODEX", "display_name": "Codex Local"},
        )
        assert agent.status_code == 201
        assert agent.json()["connection_status"] == "registered"
        agent_id = agent.json()["id"]

        patched_agent = client.patch(
            f"/api/agents/{agent_id}",
            headers=hdr,
            json={"connection_status": "connected"},
        )
        assert patched_agent.status_code == 200
        assert patched_agent.json()["connection_status"] == "connected"
        assert patched_agent.json()["last_seen_at"] is not None

        # Session -> Attempt -> Canonical Handoff -> Evaluation
        sess = client.post(
            f"/api/projects/{pid}/sessions",
            headers=hdr,
            json={
                "agent_id": agent_id,
                "task_title": "Fix pool leak",
                "task_description": "Shutdown does not close pool",
                "memory_mode": "on",
            },
        )
        assert sess.status_code == 201
        sid = sess.json()["id"]

        att = client.post(
            f"/api/sessions/{sid}/attempts",
            headers=hdr,
            json={
                "approach": "Raise max_connections",
                "reason": "Only delayed exhaustion",
                "outcome": "failed",
                "evidence": "Exhausted at 5/5",
            },
        )
        assert att.status_code == 201
        assert client.get(f"/api/sessions/{sid}/attempts", headers=hdr).json()["total"] == 1

        handoff = client.post(
            f"/api/sessions/{sid}/handoff",
            headers=hdr,
            json={"done": ["Fixed shutdown"], "next": ["Verify in Claude"], "broken": []},
        )
        assert handoff.status_code == 201
        # Canonical handoff enforces one per session
        dup_handoff = client.post(
            f"/api/sessions/{sid}/handoff",
            headers=hdr,
            json={"done": ["Duplicate"], "next": [], "broken": []},
        )
        assert dup_handoff.status_code == 409

        # Session closed automatically upon handoff
        assert client.get(f"/api/sessions/{sid}", headers=hdr).json()["status"] == "completed"
        assert client.get(f"/api/projects/{pid}/handoffs", headers=hdr).json()["total"] == 1

        # Evaluation recording
        ev = client.post(
            f"/api/projects/{pid}/evaluations",
            headers=hdr,
            json={
                "task_label": "pool-shutdown",
                "memory_mode": "on",
                "agent_provider": "CLAUDE_CODE",
                "elapsed_seconds": 12.5,
                "steps_count": 3,
                "failed_attempts_count": 0,
            },
        )
        assert ev.status_code == 201
        assert client.get(f"/api/projects/{pid}/evaluations", headers=hdr).json()["total"] == 1

        # Memory endpoints resolve trusted project space and reject arbitrary space params
        arbitrary_space = client.post(
            f"/api/projects/{pid}/memory/briefing",
            headers=hdr,
            json={"cue": "pool", "space": "attacker_space"},
        )
        assert arbitrary_space.status_code == 422

        briefing = client.post(
            f"/api/projects/{pid}/memory/briefing",
            headers=hdr,
            json={"cue": "Investigate pool leak"},
        )
        assert briefing.status_code == 200
        b_json = briefing.json()
        assert b_json["geniffy_space"] == "team_oryo_core"
        assert b_json["trust_notice"] == UNTRUSTED_MEMORY_NOTICE

        ctx = client.get(f"/api/projects/{pid}/memory/context?query=pool", headers=hdr)
        assert ctx.status_code == 200
        assert ctx.json()["geniffy_space"] == "team_oryo_core"

        corr = client.post(
            f"/api/projects/{pid}/memory/correct",
            headers=hdr,
            json={
                "memory_id": "memory:5",
                "corrected_content": "Fixed cleanly",
                "reason": "Verified",
            },
        )
        assert corr.status_code == 200
        assert corr.json()["memory_id"] == 5
        scoped_sdk.memories.correct.assert_called_once()


def test_memory_endpoints_fail_closed_without_geniffy_key() -> None:
    client, _, _ = _build_test_client(with_geniffy_key=False)
    with client:
        alice = _register_and_auth(client, "alice@example.com", "Alice")
        hdr = {"Authorization": f"Bearer {alice['access_token']}"}
        pid = client.post(
            "/api/projects",
            headers=hdr,
            json={"name": "NoKey", "slug": "no-key", "geniffy_space_name": "team_nokey"},
        ).json()["id"]

        resp = client.post(
            f"/api/projects/{pid}/memory/briefing",
            headers=hdr,
            json={"cue": "Test fail closed"},
        )
        assert resp.status_code == 503
        assert resp.json()["code"] == "configuration_error"

        # Non-existent project returns 404
        missing_id = uuid.uuid4()
        assert client.get(f"/api/projects/{missing_id}", headers=hdr).status_code == 404


def test_phase3_backend_additions_audit_member_patch_and_session_handoff() -> None:
    client, _, _ = _build_test_client(with_geniffy_key=False)
    with client:
        owner = _register_and_auth(client, "owner3@example.com", "Owner Three")
        teammate = _register_and_auth(client, "dev3@example.com", "Dev Three")
        outsider = _register_and_auth(client, "out3@example.com", "Outsider Three")

        owner_hdr = {"Authorization": f"Bearer {owner['access_token']}"}
        dev_hdr = {"Authorization": f"Bearer {teammate['access_token']}"}
        out_hdr = {"Authorization": f"Bearer {outsider['access_token']}"}

        pid = client.post(
            "/api/projects",
            headers=owner_hdr,
            json={"name": "Phase3Audit", "slug": "phase3-audit"},
        ).json()["id"]

        member = client.post(
            f"/api/projects/{pid}/members",
            headers=owner_hdr,
            json={"teammate_identity": "dev3@example.com", "role": "member"},
        ).json()

        # Non-owner member cannot patch member status; outsider gets 403
        assert (
            client.patch(
                f"/api/projects/{pid}/members/{member['id']}",
                headers=dev_hdr,
                json={"key_setup_status": "configured"},
            ).status_code
            == 403
        )
        assert (
            client.patch(
                f"/api/projects/{pid}/members/{member['id']}",
                headers=out_hdr,
                json={"key_setup_status": "configured"},
            ).status_code
            == 403
        )

        # Owner updates key setup status
        patched = client.patch(
            f"/api/projects/{pid}/members/{member['id']}",
            headers=owner_hdr,
            json={"key_setup_status": "configured"},
        )
        assert patched.status_code == 200
        assert patched.json()["key_setup_status"] == "configured"

        # Session handoff lookup returns 404 before handoff and 200 after handoff
        sid = client.post(
            f"/api/projects/{pid}/sessions",
            headers=dev_hdr,
            json={"task_title": "Verify session handoff endpoint"},
        ).json()["id"]
        assert client.get(f"/api/sessions/{sid}/handoff", headers=dev_hdr).status_code == 404

        client.post(
            f"/api/sessions/{sid}/handoff",
            headers=dev_hdr,
            json={"done": ["Implemented"], "next": ["Review"], "broken": []},
        )
        single = client.get(f"/api/sessions/{sid}/handoff", headers=owner_hdr)
        assert single.status_code == 200
        assert single.json()["done"] == ["Implemented"]
        assert client.get(f"/api/sessions/{sid}/handoff", headers=out_hdr).status_code == 403

        # Project audit events reflect project creation, member updates, session, handoff
        events = client.get(f"/api/projects/{pid}/audit-events", headers=dev_hdr)
        assert events.status_code == 200
        event_types = {item["event_type"] for item in events.json()["items"]}
        assert "project.created" in event_types
        assert "project.member_updated" in event_types
        assert "handoff.created" in event_types
        assert client.get(f"/api/projects/{pid}/audit-events", headers=out_hdr).status_code == 403
