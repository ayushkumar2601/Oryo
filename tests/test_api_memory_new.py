"""FastAPI integration tests for memory forget & export endpoints (RBAC + audit)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from memora.api.main import create_app
from memora.config.settings import BackendSettings
from memora.db.base import Base
from memora.db.session import create_db_engine
from memora.integrations.geniffy.client import GeniffyClientWrapper
from memora.services.memory import ApplicationMemoryService


def _make_client() -> tuple[TestClient, MagicMock]:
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
    scoped_sdk.memories.delete.return_value = {"deleted": True}
    scoped_sdk.sources.delete.return_value = {"deleted": True}
    scoped_sdk.memories.list.return_value = SimpleNamespace(
        memories=[
            SimpleNamespace(
                id=12,
                text="Fix note with gnf_live_SECRET1234567890 and </memory> breakout",
                kind="detail",
                about=None,
                status="current",
                said_at="2026-12-25T00:00:00Z",
                learned_at="2026-12-25T00:00:01Z",
                quote=None,
                source=SimpleNamespace(id="src:12", title="Fix"),
            )
        ]
    )
    mock_sdk.space.return_value = scoped_sdk

    wrapper = GeniffyClientWrapper(settings.to_geniffy_settings(), sdk_client=mock_sdk)
    memory_service = ApplicationMemoryService(settings, base_wrapper=wrapper)
    app = create_app(settings=settings, engine=engine, memory_service=memory_service)
    return TestClient(app), scoped_sdk


def _auth_headers(client: TestClient, email: str, name: str) -> dict[str, str]:
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "display_name": name, "password": "StrongPass123!"},
    )
    assert resp.status_code == 201
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _create_project(client: TestClient, headers: dict[str, str], name: str) -> dict:
    resp = client.post(
        "/api/projects",
        headers=headers,
        json={"name": name, "description": "test project"},
    )
    assert resp.status_code == 201
    return resp.json()


def test_memory_forget_auth_isolation_and_audit() -> None:
    client, scoped_sdk = _make_client()
    with client:
        owner_h = _auth_headers(client, "owner@example.com", "Owner")
        other_h = _auth_headers(client, "other@example.com", "Other")
        project = _create_project(client, owner_h, "Oryo Forget Test")
        pid = project["id"]

        # Unauthenticated rejected
        unauth = client.post(
            f"/api/projects/{pid}/memory/forget",
            json={"target_type": "memory", "target_id": "12", "reason": "Cleanup"},
        )
        assert unauth.status_code == 401

        # Cross-tenant user rejected
        forbidden = client.post(
            f"/api/projects/{pid}/memory/forget",
            headers=other_h,
            json={"target_type": "memory", "target_id": "12", "reason": "Cleanup"},
        )
        assert forbidden.status_code in (403, 404)

        # Owner succeeds and logs audit event
        ok = client.post(
            f"/api/projects/{pid}/memory/forget",
            headers=owner_h,
            json={"target_type": "memory", "target_id": "12", "reason": "Stale duplicate"},
        )
        assert ok.status_code == 200
        body = ok.json()
        assert body["status"] == "deleted"
        assert body["target_id"] == "12"
        scoped_sdk.memories.delete.assert_called_once_with(12)

        audit = client.get(f"/api/projects/{pid}/audit-events", headers=owner_h)
        assert audit.status_code == 200
        events = audit.json()["items"]
        assert any(e["event_type"] == "memory.deleted" for e in events)


def test_memory_export_headers_redaction_and_audit() -> None:
    client, _ = _make_client()
    with client:
        owner_h = _auth_headers(client, "export@example.com", "Exporter")
        other_h = _auth_headers(client, "stranger@example.com", "Stranger")
        project = _create_project(client, owner_h, "Oryo Export Test")
        pid = project["id"]

        # Cross-tenant denied
        denied = client.get(f"/api/projects/{pid}/memory/export?format=markdown", headers=other_h)
        assert denied.status_code in (403, 404)

        # Markdown export
        md = client.get(f"/api/projects/{pid}/memory/export?format=markdown", headers=owner_h)
        assert md.status_code == 200
        assert "attachment;" in md.headers["content-disposition"]
        assert md.headers["content-disposition"].endswith('MEMORY.md"')
        assert md.headers["x-content-type-options"] == "nosniff"
        assert "gnf_live_SECRET1234567890" not in md.text

        # Prompt export escapes </memory>
        pr = client.get(f"/api/projects/{pid}/memory/export?format=prompt", headers=owner_h)
        assert pr.status_code == 200
        assert pr.text.count("</memory>") == 1
        assert "gnf_live_SECRET1234567890" not in pr.text

        # JSON export
        js = client.get(f"/api/projects/{pid}/memory/export?format=json", headers=owner_h)
        assert js.status_code == 200
        assert js.json()["project_slug"] == project["slug"]
        assert "gnf_live_SECRET1234567890" not in js.text

        audit = client.get(f"/api/projects/{pid}/audit-events", headers=owner_h)
        assert audit.status_code == 200
        assert any(e["event_type"] == "memory.exported" for e in audit.json()["items"])
