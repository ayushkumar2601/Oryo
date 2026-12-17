"""Comprehensive API contract, validation, RBAC, pagination, and error-mapping audit."""

from __future__ import annotations

import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from memora.api.main import create_app
from memora.config.settings import BackendSettings
from memora.core.exceptions import (
    GeniffyRateLimitError,
    GeniffyTimeoutError,
)
from memora.db.base import Base
from memora.db.session import create_db_engine
from memora.integrations.geniffy.client import GeniffyClientWrapper
from memora.services.memory import ApplicationMemoryService


def _make_api_client() -> tuple[TestClient, MagicMock]:
    settings = BackendSettings(
        _env_file=None,
        database_url="sqlite:///:memory:",
        memora_env="test",
        memora_auth_secret="comprehensive-api-audit-secret-at-least-32-chars",
        geniffy_api_key="gnf_live_api_audit_key_000111222",
        geniffy_project_space="memora_studio1",
    )
    engine = create_db_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    mock_sdk = MagicMock()
    scoped = MagicMock()
    scoped.briefing_full.return_value = {
        "project": "comp",
        "briefing": "Briefing body",
        "now": [],
        "due": [],
        "lessons": [],
        "episodes": [],
        "attempts": [],
        "memories": [],
    }
    scoped.search_full.return_value = SimpleNamespace(
        memories=[], saved=[], lessons=[], episodes=[], intentions=[]
    )
    scoped.memories.correct.return_value = {"id": 42, "status": "corrected"}
    mock_sdk.space.return_value = scoped

    wrapper = GeniffyClientWrapper(settings.to_geniffy_settings(), sdk_client=mock_sdk)
    mem_svc = ApplicationMemoryService(settings, base_wrapper=wrapper)
    app = create_app(settings=settings, engine=engine, memory_service=mem_svc)
    return TestClient(app), scoped


def _register(client: TestClient, email: str, name: str) -> dict:
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "display_name": name, "password": "StrongPassword123!"},
    )
    assert resp.status_code == 201
    return resp.json()


def test_api_30_operations_validation_conflicts_404s_and_member_rbac() -> None:
    client, scoped = _make_api_client()
    with client:
        # Invalid registration / login inputs
        bad_reg = client.post(
            "/api/auth/register", json={"email": "bad", "password": "short"}
        )
        assert bad_reg.status_code == 422
        bad_login = client.post(
            "/api/auth/login",
            json={"email": "nobody@example.com", "password": "StrongPassword123!"},
        )
        assert bad_login.status_code == 401

        owner = _register(client, "owner@example.com", "Owner")
        member = _register(client, "member@example.com", "Member")
        outsider = _register(client, "outsider@example.com", "Outsider")
        # Duplicate email conflict
        assert (
            client.post(
                "/api/auth/register",
                json={
                    "email": "owner@example.com",
                    "display_name": "Dup",
                    "password": "StrongPassword123!",
                },
            ).status_code
            == 409
        )

        ohdr = {"Authorization": f"Bearer {owner['access_token']}"}
        mhdr = {"Authorization": f"Bearer {member['access_token']}"}
        xhdr = {"Authorization": f"Bearer {outsider['access_token']}"}

        # Create project & validate invalid project inputs
        assert (
            client.post(
                "/api/projects",
                headers=ohdr,
                json={"name": "A", "geniffy_space_name": "bad space name"},
            ).status_code
            == 422
        )
        p1 = client.post(
            "/api/projects",
            headers=ohdr,
            json={"name": "Alpha", "slug": "alpha-proj", "geniffy_space_name": "team_alpha"},
        )
        assert p1.status_code == 201
        pid = p1.json()["id"]

        p2 = client.post(
            "/api/projects",
            headers=ohdr,
            json={"name": "Beta", "slug": "beta-proj", "geniffy_space_name": "team_beta"},
        )
        assert p2.status_code == 201
        # Duplicate geniffy_space_name rejected cleanly
        assert (
            client.post(
                "/api/projects",
                headers=ohdr,
                json={"name": "Gamma", "slug": "gamma-proj", "geniffy_space_name": "team_alpha"},
            ).status_code
            == 409
        )

        # Pagination checks on GET /api/projects
        page1 = client.get("/api/projects?limit=1&offset=0", headers=ohdr)
        assert page1.status_code == 200
        assert page1.json()["total"] == 2
        assert len(page1.json()["items"]) == 1

        # Add member and test owner-only enforcement
        add_mem = client.post(
            f"/api/projects/{pid}/members",
            headers=ohdr,
            json={
                "teammate_identity": "member@example.com",
                "role": "member",
                "user_id": member["user"]["id"],
            },
        )
        assert add_mem.status_code == 201
        mem_id = add_mem.json()["id"]
        assert (
            client.post(
                f"/api/projects/{pid}/members",
                headers=ohdr,
                json={
                    "teammate_identity": "member@example.com",
                    "role": "member",
                    "user_id": member["user"]["id"],
                },
            ).status_code
            == 409
        )

        # Member can read project but CANNOT patch project or manage members
        assert client.get(f"/api/projects/{pid}", headers=mhdr).status_code == 200
        patch_resp = client.patch(
            f"/api/projects/{pid}", headers=mhdr, json={"name": "Hijacked"}
        )
        assert patch_resp.status_code == 403
        assert (
            client.post(
                f"/api/projects/{pid}/members",
                headers=mhdr,
                json={"teammate_identity": "x@example.com"},
            ).status_code
            == 403
        )
        assert (
            client.patch(
                f"/api/projects/{pid}/members/{mem_id}",
                headers=mhdr,
                json={"key_setup_status": "configured"},
            ).status_code
            == 403
        )

        # Missing resources return 404 (not 500) & invalid enum rejected (422)
        missing_uuid = str(uuid.uuid4())
        assert (
            client.patch(
                f"/api/projects/{pid}/members/{missing_uuid}",
                headers=ohdr,
                json={"key_setup_status": "invalid_status"},
            ).status_code
            == 422
        )
        assert client.get(f"/api/projects/{missing_uuid}", headers=ohdr).status_code == 404
        assert (
            client.patch(
                f"/api/projects/{pid}/members/{missing_uuid}",
                headers=ohdr,
                json={"key_setup_status": "configured"},
            ).status_code
            == 404
        )
        assert (
            client.patch(
                f"/api/agents/{missing_uuid}",
                headers=ohdr,
                json={"connection_status": "connected"},
            ).status_code
            == 404
        )
        assert client.get(f"/api/sessions/{missing_uuid}", headers=ohdr).status_code == 404
        assert client.get(f"/api/sessions/{missing_uuid}/handoff", headers=ohdr).status_code == 404

        # Malformed UUID returns 422
        assert client.get("/api/projects/not-a-uuid", headers=ohdr).status_code == 422

        # Agents, Sessions, Attempts, Handoffs & Duplicate Handoff Conflict
        ag = client.post(
            f"/api/projects/{pid}/agents",
            headers=mhdr,
            json={"provider": "OTHER", "display_name": "kiro"},
        )
        assert ag.status_code == 201
        aid = ag.json()["id"]
        assert (
            client.patch(
                f"/api/agents/{aid}",
                headers=xhdr,
                json={"connection_status": "connected"},
            ).status_code
            == 403
        )

        sess = client.post(
            f"/api/projects/{pid}/sessions",
            headers=mhdr,
            json={"agent_id": aid, "task_title": "Verify handoff conflict & errors"},
        )
        assert sess.status_code == 201
        sid = sess.json()["id"]

        # Empty handoff rejected cleanly
        assert (
            client.post(
                f"/api/sessions/{sid}/handoff",
                headers=mhdr,
                json={"done": [], "next": [], "broken": []},
            ).status_code
            == 422
        )
        assert client.get(f"/api/sessions/{sid}/handoff", headers=mhdr).status_code == 404
        assert (
            client.post(
                f"/api/sessions/{sid}/handoff",
                headers=mhdr,
                json={"done": ["Verified step"], "next": [], "broken": []},
            ).status_code
            == 201
        )
        # Second handoff on same session returns 409
        assert (
            client.post(
                f"/api/sessions/{sid}/handoff",
                headers=mhdr,
                json={"done": ["Duplicate"], "next": [], "broken": []},
            ).status_code
            == 409
        )

        # Memory correct validation, secret block, and happy path
        assert (
            client.post(
                f"/api/projects/{pid}/memory/correct",
                headers=mhdr,
                json={
                    "memory_id": "42",
                    "corrected_content": "Use gnf_live_exposed_secret_123456",
                },
            ).status_code
            == 422
        )
        corr_ok = client.post(
            f"/api/projects/{pid}/memory/correct",
            headers=mhdr,
            json={
                "memory_id": "42",
                "corrected_content": "Verified correction text",
                "reason": "Confirmed",
            },
        )
        assert corr_ok.status_code == 200
        assert corr_ok.json()["memory_id"] == 42

        # Geniffy timeout -> 504 and rate-limit -> 429 error envelopes
        scoped.briefing_full.side_effect = GeniffyTimeoutError("Geniffy request timed out")
        timeout_resp = client.post(
            f"/api/projects/{pid}/memory/briefing",
            headers=mhdr,
            json={"cue": "Test timeout"},
        )
        assert timeout_resp.status_code == 504
        assert timeout_resp.json()["code"]

        scoped.briefing_full.side_effect = GeniffyRateLimitError(
            "Too many requests", status_code=429
        )
        rate_resp = client.post(
            f"/api/projects/{pid}/memory/briefing",
            headers=mhdr,
            json={"cue": "Test rate limit"},
        )
        assert rate_resp.status_code == 429
