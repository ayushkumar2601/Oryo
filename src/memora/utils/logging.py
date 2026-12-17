"""Structured logging with automatic secret redaction."""

from __future__ import annotations

import json
import logging
import re
from datetime import UTC, datetime
from typing import Any

_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bgnf_(?:live|test|at|rt)_[A-Za-z0-9._-]+\b"),
    re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._~+/=-]{8,}"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{12,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"(?i)(api[_-]?key|token|secret|password)\s*[:=]\s*['\"]?([^\s'\"]{6,})"),
    re.compile(r"(://[^:\s/@]+:)([^@\s]+)(@)"),
)


def redact_secrets(text: str) -> str:
    """Mask known API key, bearer token, and credential patterns in text."""
    sanitized = text
    sanitized = _SECRET_PATTERNS[0].sub("[REDACTED_GENIFFY_KEY]", sanitized)
    sanitized = _SECRET_PATTERNS[1].sub(r"\1[REDACTED_TOKEN]", sanitized)
    sanitized = _SECRET_PATTERNS[2].sub("[REDACTED_KEY]", sanitized)
    sanitized = _SECRET_PATTERNS[3].sub("[REDACTED_AWS_KEY]", sanitized)
    sanitized = _SECRET_PATTERNS[4].sub(r"\1=[REDACTED]", sanitized)
    sanitized = _SECRET_PATTERNS[5].sub(r"\1[REDACTED]\3", sanitized)
    return sanitized


class SecretRedactingFilter(logging.Filter):
    """Logging filter that strips sensitive tokens before records leave the process."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_secrets(record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = {
                    k: redact_secrets(v) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    redact_secrets(a) if isinstance(a, str) else a for a in record.args
                )
        return True


class StructuredFormatter(logging.Formatter):
    """Compact JSON-structured log formatter for Memora."""

    _RESERVED = {
        "args",
        "asctime",
        "created",
        "exc_info",
        "exc_text",
        "filename",
        "funcName",
        "levelname",
        "levelno",
        "lineno",
        "module",
        "msecs",
        "message",
        "msg",
        "name",
        "pathname",
        "process",
        "processName",
        "relativeCreated",
        "stack_info",
        "thread",
        "threadName",
        "taskName",
    }

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_secrets(record.getMessage()),
        }
        for key, value in record.__dict__.items():
            if key not in self._RESERVED and not key.startswith("_"):
                payload[key] = redact_secrets(value) if isinstance(value, str) else value
        if record.exc_info:
            payload["exception"] = redact_secrets(self.formatException(record.exc_info))
        return json.dumps(payload, default=str)


def configure_logging(level: str = "INFO") -> None:
    """Configure root logging to stderr with structured JSON formatting and secret redaction."""
    import sys

    numeric_level = getattr(logging, level.upper(), logging.INFO)
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(StructuredFormatter())
    handler.addFilter(SecretRedactingFilter())

    root = logging.getLogger("memora")
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(numeric_level)
    root.propagate = False


def get_logger(name: str) -> logging.Logger:
    """Return a namespaced Memora logger with secret filtering attached."""
    logger = logging.getLogger(name)
    if not any(isinstance(f, SecretRedactingFilter) for f in logger.filters):
        logger.addFilter(SecretRedactingFilter())
    return logger
