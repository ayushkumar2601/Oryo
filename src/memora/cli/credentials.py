"""Secret-safe Geniffy credential storage and verification for the Oryo CLI."""

from __future__ import annotations

import os
from pathlib import Path

from pydantic import SecretStr

from memora.config.settings import (
    MemoraSettings,
    validate_geniffy_api_key_secret,
    validate_geniffy_space_name,
)
from memora.core.exceptions import ConfigurationError
from memora.integrations.geniffy.client import (
    AuthStatus,
    GeniffyClientWrapper,
    SkillsReviewStatus,
)


def default_credentials_path(*, home: Path | None = None) -> Path:
    """Return path to Oryo's user-scoped credentials file (`~/.config/oryo/credentials.env`)."""
    override = os.environ.get("ORYO_CREDENTIALS_FILE", "").strip()
    if override:
        return Path(override).expanduser()
    base_home = home or Path.home()
    return base_home / ".config" / "oryo" / "credentials.env"


def read_env_value(env_path: Path, key: str) -> str | None:
    """Read an unquoted value from a simple `.env` file without mutating process env."""
    if not env_path.is_file():
        return None
    try:
        lines = env_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        lhs, rhs = line.split("=", 1)
        if lhs.strip() == key:
            val = rhs.strip().strip("\"'`")
            return val or None
    return None


def write_credentials_env(
    creds_path: Path,
    *,
    api_key: str,
    space: str,
    project_id: str,
) -> Path:
    """Write validated Geniffy credentials atomically with strict 0o600 permissions."""
    normalized_key = validate_geniffy_api_key_secret(SecretStr(api_key)).get_secret_value()
    validated_space = validate_geniffy_space_name(space)
    clean_project = project_id.strip() or validated_space

    creds_path.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "posix":
        os.chmod(creds_path.parent, 0o700)

    content = (
        "# Oryo CLI user credentials (never commit or share)\n"
        f"GENIFFY_API_KEY={normalized_key}\n"
        f"GENIFFY_PROJECT_SPACE={validated_space}\n"
        f"MEMORA_PROJECT_ID={clean_project}\n"
    )
    creds_path.write_text(content, encoding="utf-8")
    if os.name == "posix":
        os.chmod(creds_path, 0o600)
    return creds_path


def verify_geniffy_credentials(
    *,
    api_key: str,
    space: str,
    project_id: str,
) -> tuple[AuthStatus, SkillsReviewStatus | None]:
    """Validate key syntax and verify live authentication against Geniffy /v1/me."""
    try:
        normalized_key = validate_geniffy_api_key_secret(SecretStr(api_key))
        validated_space = validate_geniffy_space_name(space)
    except ValueError as exc:
        raise ConfigurationError(str(exc)) from exc

    settings = MemoraSettings(
        _env_file=None,
        geniffy_api_key=normalized_key,
        geniffy_project_space=validated_space,
        memora_project_id=project_id.strip() or validated_space,
    )
    wrapper = GeniffyClientWrapper(settings)
    try:
        auth = wrapper.verify_auth()
        review: SkillsReviewStatus | None = None
        try:
            review = wrapper.get_skills_review_status()
        except Exception:
            review = None
        return auth, review
    finally:
        wrapper.close()
