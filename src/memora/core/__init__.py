"""Core domain primitives and exceptions for Memora."""

from .exceptions import (
    ConfigurationError,
    GeniffyAuthError,
    GeniffyConnectionError,
    GeniffyIntegrationError,
    GeniffyNotFoundError,
    GeniffyRateLimitError,
    GeniffyTimeoutError,
    GeniffyUsageLimitError,
    GeniffyValidationError,
    MCPIntegrationError,
    MemoraError,
    SecretContentError,
    SessionConflictError,
    WorkflowValidationError,
)

__all__ = [
    "ConfigurationError",
    "GeniffyAuthError",
    "GeniffyConnectionError",
    "GeniffyIntegrationError",
    "GeniffyNotFoundError",
    "GeniffyRateLimitError",
    "GeniffyTimeoutError",
    "GeniffyUsageLimitError",
    "GeniffyValidationError",
    "MCPIntegrationError",
    "MemoraError",
    "SecretContentError",
    "SessionConflictError",
    "WorkflowValidationError",
]
