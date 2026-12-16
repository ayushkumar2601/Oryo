"""Geniffy SDK client initialization, health verification, and error mapping."""

from __future__ import annotations

from typing import Any

import httpx
from geniffy import (
    APIConnectionError,
    AuthenticationError,
    BadRequestError,
    Geniffy,
    GeniffyError,
    NotFoundError,
    RateLimitError,
    UsageLimitError,
)
from pydantic import BaseModel, Field

from memora.config.settings import MemoraSettings
from memora.core.exceptions import (
    GeniffyAuthError,
    GeniffyConnectionError,
    GeniffyIntegrationError,
    GeniffyNotFoundError,
    GeniffyRateLimitError,
    GeniffyTimeoutError,
    GeniffyUsageLimitError,
    GeniffyValidationError,
)
from memora.utils.logging import get_logger, redact_secrets

logger = get_logger(__name__)


class AuthStatus(BaseModel):
    """Result of verifying Geniffy credentials via GET /v1/me."""

    authenticated: bool
    space: str | None = None
    limited: bool = False
    account_name: str | None = None
    key_name: str | None = None
    raw: dict[str, Any] = Field(default_factory=dict)


class SkillsReviewStatus(BaseModel):
    """Verification snapshot of Geniffy Skills Review (GET /v1/review & /v1/findings)."""

    review_first: bool = False
    waiting_lessons: int = 0
    draft_lessons: int = 0
    open_findings: int = 0
    project: str | None = None


def map_geniffy_error(exc: Exception) -> GeniffyIntegrationError:
    """Translate Geniffy SDK or httpx exceptions into secret-safe Memora exceptions."""
    if isinstance(exc, GeniffyIntegrationError):
        return exc

    if isinstance(exc, httpx.TimeoutException):
        return GeniffyTimeoutError(redact_secrets(f"Geniffy request timed out: {exc}"))

    if isinstance(exc, httpx.HTTPError):
        return GeniffyConnectionError(redact_secrets(f"Geniffy transport error: {exc}"))

    if isinstance(exc, GeniffyError):
        msg = redact_secrets(str(exc.message or str(exc)))
        kwargs = {
            "status_code": exc.status,
            "code": exc.code,
            "request_id": exc.request_id,
        }
        if isinstance(exc, AuthenticationError):
            return GeniffyAuthError(msg, **kwargs)
        if isinstance(exc, NotFoundError):
            return GeniffyNotFoundError(msg, **kwargs)
        if isinstance(exc, BadRequestError):
            return GeniffyValidationError(msg, **kwargs)
        if isinstance(exc, RateLimitError):
            return GeniffyRateLimitError(msg, **kwargs)
        if isinstance(exc, UsageLimitError):
            return GeniffyUsageLimitError(msg, **kwargs)
        if isinstance(exc, APIConnectionError):
            if "timed out" in msg.lower() or "timeout" in msg.lower():
                return GeniffyTimeoutError(msg, **kwargs)
            return GeniffyConnectionError(msg, **kwargs)
        return GeniffyIntegrationError(msg, **kwargs)

    return GeniffyIntegrationError(redact_secrets(f"Unexpected Geniffy error: {exc}"))


class GeniffyClientWrapper:
    """Manages an authenticated, project-space-scoped Geniffy SDK client."""

    def __init__(
        self,
        settings: MemoraSettings,
        *,
        sdk_client: Geniffy | None = None,
        http_client: httpx.Client | None = None,
        owns_http: bool | None = None,
    ) -> None:
        self.settings = settings
        self._owns_http = (http_client is None) if owns_http is None else owns_http
        self._http = http_client or httpx.Client(timeout=settings.geniffy_timeout_seconds)

        if sdk_client is not None:
            self._client = sdk_client
        else:
            try:
                self._client = Geniffy(
                    api_key=settings.geniffy_api_key.get_secret_value(),
                    base_url=settings.geniffy_base_url,
                    region=settings.geniffy_region if not settings.geniffy_base_url else None,
                    timeout=settings.geniffy_timeout_seconds,
                    max_retries=settings.geniffy_max_retries,
                    space=settings.geniffy_project_space,
                    integration="memora/0.1.0",
                    http_client=self._http,
                )
            except Exception as exc:
                raise map_geniffy_error(exc) from exc

        logger.info(
            "Initialized GeniffyClientWrapper",
            extra={
                "space": settings.geniffy_project_space,
                "base_url": settings.resolved_base_url,
            },
        )

    def for_space(self, space_name: str, *, project_id: str | None = None) -> GeniffyClientWrapper:
        """Return a non-mutating space-bound wrapper sharing the underlying HTTP pool."""
        updated = self.settings.model_copy(
            update={
                "geniffy_project_space": space_name,
                "memora_project_id": project_id or self.settings.memora_project_id,
            }
        )
        # Re-validate space name via MemoraSettings validator
        validated = MemoraSettings.model_validate(
            {
                **updated.model_dump(),
                "geniffy_api_key": updated.geniffy_api_key.get_secret_value(),
            }
        )
        try:
            scoped_sdk = self._client.space(validated.geniffy_project_space)
        except Exception as exc:
            raise map_geniffy_error(exc) from exc
        return GeniffyClientWrapper(
            validated,
            sdk_client=scoped_sdk,
            http_client=self._http,
            owns_http=False,
        )

    @property
    def client(self) -> Geniffy:
        """Return the underlying space-scoped Geniffy SDK client."""
        return self._client

    def close(self) -> None:
        """Close owned HTTP resources."""
        if self._owns_http:
            self._http.close()

    def __enter__(self) -> GeniffyClientWrapper:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def verify_auth(self) -> AuthStatus:
        """Verify credentials and space access against GET /v1/me."""
        try:
            me = self._client.me()
        except Exception as exc:
            mapped = map_geniffy_error(exc)
            logger.warning(
                "Geniffy authentication verification failed",
                extra={
                    "status_code": mapped.status_code,
                    "code": mapped.code,
                    "request_id": mapped.request_id,
                },
            )
            raise mapped from exc

        space_value = me.get("space") or self.settings.geniffy_project_space
        return AuthStatus(
            authenticated=True,
            space=str(space_value) if space_value is not None else None,
            limited=bool(me.get("limited", False)),
            account_name=me.get("name"),
            key_name=me.get("key_name"),
            raw={
                k: v
                for k, v in me.items()
                if k not in {"key", "api_key", "token", "secret"}
            },
        )

    def get_skills_review_status(
        self,
        *,
        project: str | None = None,
        days: int = 30,
    ) -> SkillsReviewStatus:
        """Inspect Skills Review (`review_first` and pending findings) via REST API."""
        target_project = project or self.settings.memora_project_id
        headers = {
            "Authorization": f"Bearer {self.settings.geniffy_api_key.get_secret_value()}",
            "X-Geniffy-Space": self.settings.geniffy_project_space,
            "Accept": "application/json",
            "User-Agent": "memora/0.1.0",
        }
        base_url = self.settings.resolved_base_url

        try:
            review_resp = self._http.get(
                f"{base_url}/v1/review",
                headers=headers,
                params={"project": target_project, "days": days},
            )
            self._raise_for_status(review_resp)
            review_data = review_resp.json()

            findings_resp = self._http.get(
                f"{base_url}/v1/findings",
                headers=headers,
                params={"project": target_project, "status": "open"},
            )
            self._raise_for_status(findings_resp)
            findings_data = findings_resp.json()
        except Exception as exc:
            raise map_geniffy_error(exc) from exc

        open_findings = findings_data.get(
            "waiting", len(findings_data.get("findings") or [])
        )
        return SkillsReviewStatus(
            review_first=bool(review_data.get("review_first", False)),
            waiting_lessons=int(review_data.get("waiting", 0)),
            draft_lessons=int(review_data.get("drafts", 0)),
            open_findings=int(open_findings),
            project=target_project,
        )

    @staticmethod
    def _raise_for_status(response: httpx.Response) -> None:
        if response.status_code < 400:
            return
        request_id = response.headers.get("x-request-id")
        try:
            body = response.json()
        except ValueError:
            body = {"detail": response.text[:300]}
        err = body.get("error") if isinstance(body.get("error"), dict) else {}
        message = redact_secrets(
            str(err.get("message") or body.get("detail") or f"Geniffy HTTP {response.status_code}")
        )
        code = err.get("code")
        if response.status_code in (401, 403):
            raise GeniffyAuthError(
                message, status_code=response.status_code, code=code, request_id=request_id
            )
        if response.status_code == 404:
            raise GeniffyNotFoundError(
                message, status_code=response.status_code, code=code, request_id=request_id
            )
        if response.status_code == 402:
            raise GeniffyUsageLimitError(
                message, status_code=response.status_code, code=code, request_id=request_id
            )
        if response.status_code == 429:
            raise GeniffyRateLimitError(
                message, status_code=response.status_code, code=code, request_id=request_id
            )
        if response.status_code in (400, 409, 413, 422):
            raise GeniffyValidationError(
                message, status_code=response.status_code, code=code, request_id=request_id
            )
        raise GeniffyIntegrationError(
            message, status_code=response.status_code, code=code, request_id=request_id
        )
