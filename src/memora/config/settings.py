"""Environment and project settings for Memora Phase 0, 1, and 2."""

from __future__ import annotations

import os
import re
import secrets
from pathlib import Path
from typing import Any, Literal

from pydantic import Field, SecretStr, ValidationError, field_validator, model_validator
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


def validate_geniffy_api_key_secret(value: SecretStr) -> SecretStr:
    """Validate and normalize a Geniffy API key SecretStr."""
    raw = value.get_secret_value().strip().strip("\"'`")
    if not raw:
        raise ValueError("GENIFFY_API_KEY cannot be empty.")
    if _PLACEHOLDER_PATTERN.match(raw):
        raise ValueError("GENIFFY_API_KEY contains a placeholder value, not a real key.")
    if any(ch.isspace() for ch in raw):
        raise ValueError("GENIFFY_API_KEY must not contain whitespace.")
    return SecretStr(raw)


def validate_geniffy_space_name(value: str) -> str:
    """Validate a Geniffy space identifier against official API constraints."""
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


class MemoraSettings(BaseSettings):
    """Validated runtime settings for Memora's Geniffy foundation and MCP server."""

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
        return validate_geniffy_api_key_secret(value)

    @field_validator("geniffy_project_space")
    @classmethod
    def validate_project_space(cls, value: str) -> str:
        return validate_geniffy_space_name(value)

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


class BackendSettings(BaseSettings):
    """Phase 2 FastAPI backend, PostgreSQL, and authentication settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    database_url: str = Field(
        default="postgresql+psycopg://memora:memora@localhost:5432/memora",
        min_length=1,
    )
    db_pool_size: int = Field(default=5, ge=1, le=50)
    db_max_overflow: int = Field(default=10, ge=0, le=100)
    db_echo: bool = Field(default=False)

    memora_env: Literal["development", "staging", "production", "test"] = Field(
        default="development",
    )
    memora_log_level: str = Field(default="INFO")
    memora_auth_secret: SecretStr | None = Field(default=None)
    memora_access_token_ttl_minutes: int = Field(default=120, ge=5, le=1440)
    memora_cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )

    geniffy_api_key: SecretStr | None = Field(default=None)
    geniffy_project_space: str = Field(default="memora_studio1")
    geniffy_region: Literal["in", "eu"] = Field(default="in")
    geniffy_base_url: str | None = Field(default=None)
    geniffy_mcp_url: str = Field(default="https://api.geniffy.com/mcp")
    geniffy_timeout_seconds: float = Field(default=60.0, gt=0.0, le=300.0)
    geniffy_max_retries: int = Field(default=2, ge=0, le=5)

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned or "://" not in cleaned:
            raise ValueError("DATABASE_URL must be a valid SQLAlchemy database URL.")
        return cleaned

    @field_validator("geniffy_api_key", mode="before")
    @classmethod
    def normalize_optional_api_key(cls, value: Any) -> SecretStr | None:
        if value is None:
            return None
        raw = str(value).strip()
        if not raw:
            return None
        return validate_geniffy_api_key_secret(SecretStr(raw))

    @field_validator("geniffy_project_space")
    @classmethod
    def validate_project_space(cls, value: str) -> str:
        return validate_geniffy_space_name(value)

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

    @model_validator(mode="after")
    def ensure_auth_secret(self) -> BackendSettings:
        raw_secret = (
            self.memora_auth_secret.get_secret_value().strip()
            if self.memora_auth_secret is not None
            else ""
        )
        if self.memora_env in ("production", "staging"):
            if len(raw_secret) < 32:
                raise ValueError(
                    "MEMORA_AUTH_SECRET must be set to at least 32 characters in "
                    f"{self.memora_env} mode."
                )
            self.memora_auth_secret = SecretStr(raw_secret)
            return self

        if not raw_secret:
            # Generate an ephemeral random secret in development/test rather than hardcoding one.
            self.memora_auth_secret = SecretStr(secrets.token_urlsafe(32))
        else:
            if len(raw_secret) < 16:
                raise ValueError("MEMORA_AUTH_SECRET must be at least 16 characters.")
            self.memora_auth_secret = SecretStr(raw_secret)
        return self

    def require_auth_secret(self) -> str:
        """Return signing secret string."""
        assert self.memora_auth_secret is not None
        return self.memora_auth_secret.get_secret_value()

    def to_geniffy_settings(
        self,
        *,
        space_name: str | None = None,
        project_id: str | None = None,
    ) -> MemoraSettings:
        """Build space-scoped MemoraSettings; fails closed if GENIFFY_API_KEY is unset."""
        if self.geniffy_api_key is None:
            raise ConfigurationError(
                "GENIFFY_API_KEY is not configured on the backend server."
            )
        return MemoraSettings(
            _env_file=None,
            geniffy_api_key=self.geniffy_api_key,
            geniffy_project_space=space_name or self.geniffy_project_space,
            geniffy_region=self.geniffy_region,
            geniffy_base_url=self.geniffy_base_url,
            geniffy_mcp_url=self.geniffy_mcp_url,
            geniffy_timeout_seconds=self.geniffy_timeout_seconds,
            geniffy_max_retries=self.geniffy_max_retries,
            memora_project_id=project_id or self.geniffy_project_space,
            memora_env=self.memora_env,
            memora_log_level=self.memora_log_level,
        )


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
        init_kwargs["_env_file"] = None

    try:
        return MemoraSettings(**init_kwargs)
    except ValidationError as exc:
        missing_or_invalid = []
        for err in exc.errors():
            loc = ".".join(str(part) for part in err.get("loc", ()))
            msg = err.get("msg", "invalid value")
            missing_or_invalid.append(f"{loc}: {msg}")
        raise ConfigurationError(
            "Invalid Memora configuration: " + "; ".join(missing_or_invalid)
        ) from exc


def load_backend_settings(
    env_file: str | Path | None = None,
    *,
    overrides: dict[str, Any] | None = None,
) -> BackendSettings:
    """Load and validate Phase 2 BackendSettings."""
    init_kwargs: dict[str, Any] = dict(overrides or {})
    if env_file is not None:
        init_kwargs["_env_file"] = str(env_file)
    elif not Path(".env").exists():
        init_kwargs["_env_file"] = None

    try:
        return BackendSettings(**init_kwargs)
    except ValidationError as exc:
        missing_or_invalid = []
        for err in exc.errors():
            loc = ".".join(str(part) for part in err.get("loc", ()))
            msg = err.get("msg", "invalid value")
            missing_or_invalid.append(f"{loc}: {msg}")
        raise ConfigurationError(
            "Invalid Memora backend configuration: " + "; ".join(missing_or_invalid)
        ) from exc
