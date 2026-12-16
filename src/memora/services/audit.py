"""Audit event persistence (safe, redacted metadata only)."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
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


def list_project_audit_events(
    db: Session,
    *,
    project_id: uuid.UUID,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[AuditEvent], int]:
    """List recent sanitized audit events for a project."""
    total = (
        db.scalar(
            select(func.count())
            .select_from(AuditEvent)
            .where(AuditEvent.project_id == project_id)
        )
        or 0
    )
    rows = list(
        db.scalars(
            select(AuditEvent)
            .where(AuditEvent.project_id == project_id)
            .order_by(AuditEvent.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, int(total)
