"""Unit tests for MemoraSettings and secret-safe configuration loading."""

from __future__ import annotations

import logging
from pathlib import Path

import pytest

from memora.config.settings import load_settings
from memora.core.exceptions import ConfigurationError
from memora.utils.logging import SecretRedactingFilter, redact_secrets


def test_load_settings_valid_from_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("GENIFFY_API_KEY", "gnf_live_example_valid_123456")
    monkeypatch.setenv("GENIFFY_PROJECT_SPACE", "memora_studio1")
    monkeypatch.setenv("GENIFFY_REGION", "in")
    monkeypatch.setenv("MEMORA_PROJECT_ID", "memora_studio1")

    settings = load_settings(env_file=tmp_path / "missing.env")
    assert settings.geniffy_project_space == "memora_studio1"
    assert settings.resolved_base_url == "https://api.geniffy.com"
    assert settings.geniffy_mcp_url == "https://api.geniffy.com/mcp"

    summary = settings.redacted_summary()
    assert "123456" not in str(summary)
    assert summary["geniffy_api_key_preview"].startswith("gnf_live_")


def test_load_settings_missing_api_key(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("GENIFFY_API_KEY", raising=False)
    empty_env = tmp_path / ".env"
    empty_env.write_text("GENIFFY_PROJECT_SPACE=memora_studio1\n", encoding="utf-8")

    with pytest.raises(ConfigurationError, match="geniffy_api_key"):
        load_settings(env_file=empty_env)


@pytest.mark.parametrize(
    "bad_key",
    [
        "",
        "   ",
        "gnf_live_...",
        "your_api_key_here",
        "<GENIFFY_API_KEY>",
        "gnf_live_has whitespace",
    ],
)
def test_load_settings_rejects_empty_or_placeholder_api_key(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    bad_key: str,
) -> None:
    monkeypatch.setenv("GENIFFY_API_KEY", bad_key)
    with pytest.raises(ConfigurationError):
        load_settings(env_file=tmp_path / "none.env")


@pytest.mark.parametrize(
    "bad_space",
    [
        "",
        "   ",
        "invalid space with spaces",
        "bad/slash",
        "-leading-dash",
        "a" * 129,
    ],
)
def test_load_settings_rejects_invalid_project_space(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    bad_space: str,
) -> None:
    monkeypatch.setenv("GENIFFY_API_KEY", "gnf_live_valid_key_987654")
    monkeypatch.setenv("GENIFFY_PROJECT_SPACE", bad_space)

    with pytest.raises(ConfigurationError, match="geniffy_project_space"):
        load_settings(env_file=tmp_path / "none.env")


def test_load_settings_rejects_invalid_urls_and_region(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("GENIFFY_API_KEY", "gnf_live_valid_key_987654")
    monkeypatch.setenv("GENIFFY_REGION", "us-east")
    with pytest.raises(ConfigurationError):
        load_settings(env_file=tmp_path / "none.env")

    monkeypatch.setenv("GENIFFY_REGION", "eu")
    monkeypatch.setenv("GENIFFY_BASE_URL", "ftp://invalid.example.com")
    with pytest.raises(ConfigurationError):
        load_settings(env_file=tmp_path / "none.env")


def test_secret_redaction_strips_tokens() -> None:
    raw = "Failed calling with Authorization: Bearer gnf_live_supersecret12345 and token=abcd123456"
    redacted = redact_secrets(raw)
    assert "supersecret12345" not in redacted
    assert "abcd123456" not in redacted

    record = logging.LogRecord(
        name="memora.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Key is gnf_live_abc123xyz999",
        args=(),
        exc_info=None,
    )
    assert SecretRedactingFilter().filter(record) is True
    assert "abc123xyz999" not in record.msg
