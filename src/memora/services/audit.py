"""Audit event persistence (safe, redacted metadata only)."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.orm import Session

from memora.db.models import AuditEvent
from memora.utils.logging import redact_secrets


def _sanitize_metadata(raw: dict[str, Any] | None) -> dict[str, Any]:
    if not raw:
        return {}
    cleaned: dict[str, Any] = {}
    for key, val in raw.items():
        lower_key = str(key).lower()
        if any(tok in lower_key for tok in ("key", "token", "secret", "password")):
            cleaned[key] = "[REDACTED]"
        elif isinstance(val, str):
            cleaned[key] = redact_secrets(val)
        else:
            cleaned[key] = val
    return cleaned


def record_audit_event(
    db: Session,
    *,
    project_id: uuid.UUID,
    actor_label: str,
    event_type: str,
    metadata: dict[str, Any] | None = None,
) -> AuditEvent:
    """Append a safe audit event row to the current database transaction."""
    event = AuditEvent(
        project_id=project_id,
        actor_label=actor_label[:160],
        event_type=event_type[:80],
        event_metadata=_sanitize_metadata(metadata),
    )
    db.add(event)
    return event
