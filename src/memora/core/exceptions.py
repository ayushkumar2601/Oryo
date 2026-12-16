"""Explicit, secret-safe exception hierarchy for Memora."""

from __future__ import annotations


class MemoraError(Exception):
    """Base exception for all Memora application errors."""


class ConfigurationError(MemoraError):
    """Raised when required environment variables or settings are missing or invalid."""


class SecretContentError(MemoraError):
    """Raised when content appears to contain secrets and must not be persisted."""


class WorkflowValidationError(MemoraError):
    """Raised when session, finding, or handoff workflow input is invalid."""


class SessionConflictError(MemoraError):
    """Raised when a session ID is unknown, already closed, or conflicts with active state."""


class GeniffyIntegrationError(MemoraError):
    """Base exception for errors originating from Geniffy API or MCP calls."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        code: str | None = None,
        request_id: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.request_id = request_id

    def __str__(self) -> str:
        parts = [self.message]
        if self.status_code is not None:
            parts.append(f"status={self.status_code}")
        if self.code:
            parts.append(f"code={self.code}")
        if self.request_id:
            parts.append(f"request_id={self.request_id}")
        return " | ".join(parts)


class GeniffyAuthError(GeniffyIntegrationError):
    """Authentication or authorization error (401/403 or out_of_scope)."""


class GeniffyNotFoundError(GeniffyIntegrationError):
    """Requested memory, source, or space resource was not found (404)."""


class GeniffyValidationError(GeniffyIntegrationError):
    """Invalid input or request rejected by Geniffy (400/422)."""


class GeniffyRateLimitError(GeniffyIntegrationError):
    """Rate limit exceeded (429)."""


class GeniffyUsageLimitError(GeniffyIntegrationError):
    """Geniffy monthly allowance exceeded (402)."""


class GeniffyConnectionError(GeniffyIntegrationError):
    """Network or transport failure communicating with Geniffy."""


class GeniffyTimeoutError(GeniffyConnectionError):
    """Timeout waiting for Geniffy response or source learning completion."""


class MCPIntegrationError(GeniffyIntegrationError):
    """Protocol, transport, or tool error from the Geniffy MCP endpoint."""
