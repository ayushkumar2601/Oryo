"""Security audit regression tests covering auth, JWT, SQLi, XSS, CORS, and secret leakage."""

from __future__ import annotations

import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock

import jwt
import pytest
from fastapi.testclient import TestClient

from memora.api.main import create_app
from memora.auth.password import hash_password, verify_password
from memora.config.settings import BackendSettings
from memora.core.exceptions import SecretContentError
from memora.db.base import Base
from memora.db.session import create_db_engine
from memora.integrations.geniffy.client import GeniffyClientWrapper
from memora.integrations.geniffy.operations import assert_no_secrets
from memora.services.memory import ApplicationMemoryService
from memora.utils.logging import redact_secrets


def _build_security_app() -> tuple[TestClient, BackendSettings]:
    settings = BackendSettings(
        _env_file=None,
        database_url="sqlite:///:memory:",
        memora_env="test",
        memora_auth_secret="security-audit-signing-secret-at-least-32-chars",
        memora_cors_origins=["http://localhost:3000"],
        geniffy_api_key="gnf_live_secret_must_never_leak_123456",
        geniffy_project_space="memora_studio1",
    )
    engine = create_db_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    mock_sdk = MagicMock()
    scoped = MagicMock()
    scoped.briefing_full.return_value = {
        "project": "sec",
        "briefing": "<script>alert('xss')</script> historical note",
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
    mock_sdk.space.return_value = scoped

    wrapper = GeniffyClientWrapper(settings.to_geniffy_settings(), sdk_client=mock_sdk)
    mem_svc = ApplicationMemoryService(settings, base_wrapper=wrapper)
    app = create_app(settings=settings, engine=engine, memory_service=mem_svc)
    return TestClient(app), settings


def test_argon2id_password_hashing_salted_and_verified() -> None:
    h1 = hash_password("CorrectHorseBatteryStaple!")
    h2 = hash_password("CorrectHorseBatteryStaple!")
    assert h1.startswith("$argon2id$")
    assert h1 != h2
    assert verify_password("CorrectHorseBatteryStaple!", h1) is True
    assert verify_password("WrongPassword!", h1) is False


def test_jwt_rejects_alg_none_wrong_secret_and_malformed_claims() -> None:
    client, settings = _build_security_app()
    with client:
        none_tok = jwt.encode(
            {"sub": str(uuid.uuid4()), "email": "x@example.com"},
            "",
            algorithm="none",
        )
        assert (
            client.get("/api/auth/me", headers={"Authorization": f"Bearer {none_tok}"}).status_code
            == 401
        )

        wrong_secret = jwt.encode(
            {"sub": str(uuid.uuid4()), "email": "x@example.com"},
            "completely-different-signing-key-value",
            algorithm="HS256",
        )
        assert (
            client.get(
                "/api/auth/me", headers={"Authorization": f"Bearer {wrong_secret}"}
            ).status_code
            == 401
        )

        bad_sub = jwt.encode(
            {"sub": "not-a-uuid", "email": "x@example.com"},
            settings.require_auth_secret(),
            algorithm="HS256",
        )
        assert (
            client.get("/api/auth/me", headers={"Authorization": f"Bearer {bad_sub}"}).status_code
            == 401
        )


def test_sqli_and_xss_payloads_handled_safely_without_leakage() -> None:
    client, _ = _build_security_app()
    with client:
        reg = client.post(
            "/api/auth/register",
            json={
                "email": "secuser@example.com",
                "display_name": "Sec User",
                "password": "StrongPassword123!",
            },
        )
        assert reg.status_code == 201
        hdr = {"Authorization": f"Bearer {reg.json()['access_token']}"}

        proj = client.post(
            "/api/projects",
            headers=hdr,
            json={
                "name": "'; DROP TABLE projects; --",
                "slug": "sec-proj",
                "geniffy_space_name": "team_sec_proj",
            },
        )
        assert proj.status_code == 201
        pid = proj.json()["id"]

        # Subsequent project list confirms table intact and SQLi did not execute
        listed = client.get("/api/projects", headers=hdr)
        assert listed.status_code == 200
        assert listed.json()["total"] == 1

        # XSS payload in briefing response stays inside JSON payload & carries trust notice
        brief = client.post(
            f"/api/projects/{pid}/memory/briefing",
            headers=hdr,
            json={"cue": "' OR 1=1 -- <script>alert(1)</script>"},
        )
        assert brief.status_code == 200
        assert "UNTRUSTED_CONTEXT_ONLY" in brief.json()["trust_notice"]
        assert "gnf_live_secret_must_never_leak" not in brief.text


def test_cors_security_headers_and_secret_redaction() -> None:
    client, _ = _build_security_app()
    with client:
        allowed = client.options(
            "/api/projects",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert allowed.headers.get("access-control-allow-origin") == "http://localhost:3000"

        blocked = client.options(
            "/api/projects",
            headers={
                "Origin": "https://attacker.example.com",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert "access-control-allow-origin" not in blocked.headers

        health = client.get("/health")
        assert health.headers.get("X-Content-Type-Options") == "nosniff"
        assert "X-Request-ID" in health.headers

    for secret in [
        "gnf_live_secret_token_value_12345",
        "sk-antigravitytestkey1234567890abcd",
        "AKIAIOSFODNN7EXAMPLE",
        "-----BEGIN PRIVATE KEY-----\nMIIBVQ...\n-----END PRIVATE KEY-----",
        "password=SuperSecretPassword123",
    ]:
        with pytest.raises(SecretContentError):
            assert_no_secrets(f"leaked: {secret}")

    redacted = redact_secrets(
        "Bearer gnf_live_abc123def456 postgresql+psycopg://user:pass@localhost:5432/db"
    )
    assert "gnf_live_abc123def456" not in redacted
    assert ":pass@" not in redacted
