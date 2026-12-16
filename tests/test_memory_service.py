"""Unit tests for the centralized Phase 2 ApplicationMemoryService."""

from __future__ import annotations

import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from memora.config.settings import BackendSettings
from memora.core.exceptions import (
    ConfigurationError,
    GeniffyAuthError,
    GeniffyValidationError,
    SecretContentError,
)
from memora.db.models import Project
from memora.integrations.geniffy.briefing import UNTRUSTED_MEMORY_NOTICE
from memora.integrations.geniffy.client import GeniffyClientWrapper
from memora.services.memory import ApplicationMemoryService


def _make_project(slug: str = "alpha", space: str = "team_alpha") -> Project:
    return Project(
        id=uuid.uuid4(),
        owner_id=uuid.uuid4(),
        name=f"Project {slug}",
        slug=slug,
        geniffy_space_name=space,
    )


def _make_settings(*, with_key: bool = True) -> BackendSettings:
    return BackendSettings(
        _env_file=None,
        database_url="sqlite:///:memory:",
        memora_env="test",
        geniffy_api_key="gnf_live_service_key_123456" if with_key else None,
        geniffy_project_space="memora_studio1",
    )


def test_space_for_validates_project_space() -> None:
    proj = _make_project(space="team_memora_1")
    assert ApplicationMemoryService.space_for(proj) == "team_memora_1"

    bad = _make_project(space="   ")
    with pytest.raises(ConfigurationError):
        ApplicationMemoryService.space_for(bad)

    invalid = _make_project(space="bad/space name")
    with pytest.raises(GeniffyValidationError):
        ApplicationMemoryService.space_for(invalid)


def test_memory_service_fails_closed_without_geniffy_key() -> None:
    service = ApplicationMemoryService(_make_settings(with_key=False))
    proj = _make_project()
    with pytest.raises(ConfigurationError, match="GENIFFY_API_KEY"):
        service.recall(proj, "Investigate pool bug")


def test_memory_service_resolves_isolated_project_spaces_without_mutating_base() -> None:
    settings = _make_settings(with_key=True)
    base_sdk = MagicMock()
    alpha_sdk = MagicMock()
    beta_sdk = MagicMock()
    alpha_sdk.briefing_full.return_value = {
        "project": "alpha",
        "briefing": "Alpha memory",
        "now": [],
        "due": [],
        "lessons": [],
        "episodes": [],
        "attempts": [],
        "memories": [],
    }
    beta_sdk.search_full.return_value = {
        "memories": [],
        "saved": [],
        "lessons": [],
        "episodes": [],
        "intentions": [],
    }
    beta_sdk.memories.correct.return_value = {"id": 9, "status": "corrected"}

    def _space_router(space_name: str):
        return alpha_sdk if space_name == "team_alpha" else beta_sdk

    base_sdk.space.side_effect = _space_router
    base_wrapper = GeniffyClientWrapper(
        settings.to_geniffy_settings(), sdk_client=base_sdk
    )
    service = ApplicationMemoryService(settings, base_wrapper=base_wrapper)

    proj_a = _make_project(slug="alpha", space="team_alpha")
    proj_b = _make_project(slug="beta", space="team_beta")

    briefing_a = service.recall(proj_a, "Check alpha state")
    assert briefing_a.briefing_text == "Alpha memory"
    assert briefing_a.trust_notice == UNTRUSTED_MEMORY_NOTICE

    ctx_b = service.context(proj_b, query="pool")
    assert ctx_b["geniffy_space"] == "team_beta"
    assert ctx_b["trust_notice"] == UNTRUSTED_MEMORY_NOTICE

    corr_b = service.correct(proj_b, "memory:9", "Updated beta fact", reason="Verified")
    assert corr_b.memory_id == 9
    assert base_wrapper.settings.geniffy_project_space == "memora_studio1"


def test_memory_service_rejects_secrets_and_maps_geniffy_errors() -> None:
    settings = _make_settings(with_key=True)
    base_sdk = MagicMock()
    scoped_sdk = MagicMock()
    scoped_sdk.memories.add.return_value = SimpleNamespace(
        id="s1", status="reading", title="T", facts=None, external_id=None, labels={}
    )
    from geniffy import AuthenticationError

    scoped_sdk.briefing_full.side_effect = AuthenticationError(
        "Invalid Bearer gnf_live_service_key_123456", status=401
    )
    base_sdk.space.return_value = scoped_sdk

    base_wrapper = GeniffyClientWrapper(
        settings.to_geniffy_settings(), sdk_client=base_sdk
    )
    service = ApplicationMemoryService(settings, base_wrapper=base_wrapper)
    proj = _make_project()

    with pytest.raises(SecretContentError):
        service.remember(proj, "Leaky key gnf_live_other_secret_123456")

    with pytest.raises(GeniffyAuthError) as err:
        service.recall(proj, "Test auth failure")
    assert "123456" not in str(err.value)
