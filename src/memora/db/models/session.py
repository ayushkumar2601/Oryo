"""Session, Attempt, and Handoff ORM models."""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from memora.db.base import Base, utc_now

if TYPE_CHECKING:
    from .agent import Agent
    from .project import Project


class MemoryMode(StrEnum):
    """Whether memory was enabled for the session."""

    ON = "on"
    OFF = "off"


class SessionStatus(StrEnum):
    """Lifecycle status of an agent session."""

    ACTIVE = "active"
    COMPLETED = "completed"
    ABANDONED = "abandoned"
    FAILED = "failed"


class BriefingStatus(StrEnum):
    """Status of Geniffy briefing retrieval for the session."""

    PENDING = "pending"
    RETRIEVED = "retrieved"
    EMPTY = "empty"
    FAILED = "failed"


class AttemptOutcome(StrEnum):
    """Outcome of an engineering attempt."""

    FAILED = "failed"
    SUCCEEDED = "succeeded"
    INCONCLUSIVE = "inconclusive"


_JSON_LIST = JSON().with_variant(JSONB(), "postgresql")


class Session(Base):
    """Metadata record of a coding agent session."""

    __tablename__ = "sessions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    agent_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("agents.id", ondelete="SET NULL"), nullable=True, index=True
    )
    task_title: Mapped[str] = mapped_column(String(240), nullable=False)
    task_description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    memory_mode: Mapped[str] = mapped_column(
        String(16), nullable=False, default=MemoryMode.ON.value
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=SessionStatus.ACTIVE.value
    )
    briefing_requested: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    briefing_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=BriefingStatus.PENDING.value
    )
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped[Project] = relationship(back_populates="sessions")
    agent: Mapped[Agent | None] = relationship(back_populates="sessions")
    attempts: Mapped[list[Attempt]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )
    handoff: Mapped[Handoff | None] = relationship(
        back_populates="session", uselist=False, cascade="all, delete-orphan"
    )


class Attempt(Base):
    """Engineering attempt recorded during a session."""

    __tablename__ = "attempts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    approach: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False)
    evidence: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    session: Mapped[Session] = relationship(back_populates="attempts")


class Handoff(Base):
    """One canonical DONE/NEXT/BROKEN handoff per session."""

    __tablename__ = "handoffs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("sessions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    done: Mapped[list[str]] = mapped_column(_JSON_LIST, nullable=False, default=list)
    next: Mapped[list[str]] = mapped_column(_JSON_LIST, nullable=False, default=list)
    broken: Mapped[list[str]] = mapped_column(_JSON_LIST, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    session: Mapped[Session] = relationship(back_populates="handoff")
