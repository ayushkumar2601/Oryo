"""Agent registration ORM model."""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from memora.db.base import Base, utc_now

if TYPE_CHECKING:
    from .project import Project, ProjectMember
    from .session import Session


class AgentProvider(StrEnum):
    """Supported coding agent providers."""

    CODEX = "CODEX"
    CLAUDE_CODE = "CLAUDE_CODE"
    CURSOR = "CURSOR"
    OPENCODE = "OPENCODE"
    OTHER = "OTHER"


class ConnectionStatus(StrEnum):
    """Agent connection status (registration alone does not mean connected)."""

    REGISTERED = "registered"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"


class Agent(Base):
    """Coding agent registered within a Memora project."""

    __tablename__ = "agents"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    member_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("project_members.id", ondelete="SET NULL"), nullable=True, index=True
    )
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    connection_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=ConnectionStatus.REGISTERED.value
    )
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    project: Mapped[Project] = relationship(back_populates="agents")
    member: Mapped[ProjectMember | None] = relationship(back_populates="agents")
    sessions: Mapped[list[Session]] = relationship(back_populates="agent")
