"""Environment and project settings for Memora Phase 0."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Literal

from pydantic import Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from memora.core.exceptions import ConfigurationError

_SPACE_PATTERN = re.compile(r"^[A-Za-z0-9+][A-Za-z0-9._@+-]{0,127}$")
_PLACEHOLDER_PATTERN = re.compile(
    r"^(?:gnf_live_)?(?:\.{2,}|\u2026|x{3,}|\*{3,}|<[^>]*>|\{[^}]*\}|\[[^\]]*\]|"
    r"(?:your|my)?[_-]?(?:geniffy)?[_-]?(?:api)?[_-]?(?:key|token|secret)(?:[_-]?here)?)$",
    re.IGNORECASE,
)

GENIFFY_REGION_URLS: dict[str, str] = {
    "in": "https://api.geniffy.com",
    "eu": "https://eu.api.geniffy.com",
}


class MemoraSettings(BaseSettings):
    """Validated runtime settings for Memora's Geniffy foundation."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    geniffy_api_key: SecretStr = Field(
        ...,
        description="Geniffy API key (prefer a space-scoped teammate key).",
    )
    geniffy_project_space: str = Field(
        default="memora_studio1",
        description="Shared Geniffy space identifier for the project.",
    )
    geniffy_region: Literal["in", "eu"] = Field(
        default="in",
        description="Geniffy account region ('in' or 'eu').",
    )
    geniffy_base_url: str | None = Field(
        default=None,
        description="Optional override for Geniffy REST API base URL.",
    )
    geniffy_mcp_url: str = Field(
        default="https://api.geniffy.com/mcp",
        description="Official Geniffy Streamable HTTP MCP endpoint.",
    )
    geniffy_timeout_seconds: float = Field(
        default=60.0,
        gt=0.0,
        le=300.0,
        description="HTTP timeout in seconds for Geniffy API/MCP requests.",
    )
    geniffy_max_retries: int = Field(
        default=2,
        ge=0,
        le=5,
        description="Maximum automatic retries performed by the Geniffy SDK.",
    )
    memora_project_id: str = Field(
        default="memora_studio1",
        min_length=1,
        max_length=128,
        description="Logical Memora project label attached to memories and briefings.",
    )
    memora_env: Literal["development", "staging", "production", "test"] = Field(
        default="development",
    )
    memora_log_level: str = Field(default="INFO")

    @field_validator("geniffy_api_key")
    @classmethod
    def validate_api_key(cls, value: SecretStr) -> SecretStr:
        raw = value.get_secret_value().strip().strip("\"'`")
        if not raw:
            raise ValueError("GENIFFY_API_KEY cannot be empty.")
        if _PLACEHOLDER_PATTERN.match(raw):
            raise ValueError("GENIFFY_API_KEY contains a placeholder value, not a real key.")
        if any(ch.isspace() for ch in raw):
            raise ValueError("GENIFFY_API_KEY must not contain whitespace.")
        return SecretStr(raw)

    @field_validator("geniffy_project_space")
    @classmethod
    def validate_project_space(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError(
                "GENIFFY_PROJECT_SPACE cannot be blank; "
                "shared project memory requires an explicit space."
            )
        if not _SPACE_PATTERN.match(cleaned):
            raise ValueError(
                "GENIFFY_PROJECT_SPACE must be 1-128 ASCII chars ([A-Za-z0-9._@+-]), "
                "starting with a letter, digit, or '+'."
            )
        return cleaned

    @field_validator("geniffy_base_url", mode="before")
    @classmethod
    def normalize_base_url(cls, value: Any) -> str | None:
        if value is None:
            return None
        cleaned = str(value).strip().rstrip("/")
        if not cleaned:
            return None
        if not cleaned.startswith(("https://", "http://")):
            raise ValueError("GENIFFY_BASE_URL must start with https:// or http://.")
        return cleaned

    @field_validator("geniffy_mcp_url")
    @classmethod
    def validate_mcp_url(cls, value: str) -> str:
        cleaned = value.strip().rstrip("/")
        if not cleaned.startswith(("https://", "http://")):
            raise ValueError("GENIFFY_MCP_URL must start with https:// or http://.")
        return cleaned

    @field_validator("memora_project_id")
    @classmethod
    def validate_project_id(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("MEMORA_PROJECT_ID cannot be blank.")
        return cleaned

    @property
    def resolved_base_url(self) -> str:
        """Return explicit GENIFFY_BASE_URL or region default."""
        return self.geniffy_base_url or GENIFFY_REGION_URLS[self.geniffy_region]

    def redacted_summary(self) -> dict[str, Any]:
        """Return non-sensitive settings metadata safe for logs and diagnostics."""
        raw_key = self.geniffy_api_key.get_secret_value()
        key_prefix = f"{raw_key[:9]}..." if len(raw_key) > 9 else "[set]"
        return {
            "geniffy_api_key_preview": key_prefix,
            "geniffy_project_space": self.geniffy_project_space,
            "geniffy_region": self.geniffy_region,
            "resolved_base_url": self.resolved_base_url,
            "geniffy_mcp_url": self.geniffy_mcp_url,
            "geniffy_timeout_seconds": self.geniffy_timeout_seconds,
            "geniffy_max_retries": self.geniffy_max_retries,
            "memora_project_id": self.memora_project_id,
            "memora_env": self.memora_env,
        }


def load_settings(
    env_file: str | Path | None = None,
    *,
    overrides: dict[str, Any] | None = None,
) -> MemoraSettings:
    """Load and validate MemoraSettings, translating errors into ConfigurationError."""
    init_kwargs: dict[str, Any] = dict(overrides or {})
    if env_file is not None:
        init_kwargs["_env_file"] = str(env_file)
    elif not os.environ.get("GENIFFY_API_KEY") and not Path(".env").exists():
        # Allow Pydantic to report missing GENIFFY_API_KEY cleanly without reading missing file.
        init_kwargs["_env_file"] = None

    try:
        return MemoraSettings(**init_kwargs)
    except ValidationError as exc:
        # Never embed raw field values in case a secret failed validation.
        missing_or_invalid = []
        for err in exc.errors():
            loc = ".".join(str(part) for part in err.get("loc", ()))
            msg = err.get("msg", "invalid value")
            missing_or_invalid.append(f"{loc}: {msg}")
        raise ConfigurationError(
            "Invalid Memora configuration: " + "; ".join(missing_or_invalid)
        ) from exc
