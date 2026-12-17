"""Database model, constraint, and Alembic migration tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import event, inspect
from sqlalchemy.exc import IntegrityError

from memora.db.base import Base
from memora.db.models import (
    Agent,
    AgentProvider,
    Attempt,
    AttemptOutcome,
    AuditEvent,
    EvaluationRun,
    Handoff,
    MemoryMode,
    Project,
    ProjectMember,
    User,
)
from memora.db.models import Session as SessionModel
from memora.db.session import create_db_engine, create_session_factory


def _sqlite_engine_with_fk(db_url: str):
    engine = create_db_engine(db_url)

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_conn, _record) -> None:
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine


def test_alembic_upgrade_and_downgrade(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_file = tmp_path / "alembic_test.db"
    db_url = f"sqlite:///{db_file}"
    monkeypatch.setenv("DATABASE_URL", db_url)

    cfg = Config("alembic.ini")
    command.upgrade(cfg, "head")

    engine = create_db_engine(db_url)
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    assert {
        "users",
        "projects",
        "project_members",
        "agents",
        "sessions",
        "attempts",
        "handoffs",
        "evaluation_runs",
        "audit_events",
    }.issubset(tables)
    eval_cols = {col["name"] for col in inspector.get_columns("evaluation_runs")}
    assert {"session_id", "outcome", "memory_retrieved"}.issubset(eval_cols)
    engine.dispose()

    command.downgrade(cfg, "0001_initial_schema")
    engine_mid = create_db_engine(db_url)
    mid_cols = {col["name"] for col in inspect(engine_mid).get_columns("evaluation_runs")}
    assert "memory_retrieved" not in mid_cols
    engine_mid.dispose()

    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    engine2 = create_db_engine(db_url)
    assert "projects" not in inspect(engine2).get_table_names()
    engine2.dispose()


def test_models_relationships_and_constraints() -> None:
    engine = _sqlite_engine_with_fk("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)

    with factory() as db:
        owner = User(
            email="owner@example.com",
            display_name="Owner",
            password_hash="argon2-hash",
        )
        db.add(owner)
        db.flush()

        project = Project(
            owner_id=owner.id,
            name="Memora Studio",
            slug="memora-studio",
            description="Shared memory",
            geniffy_space_name="team_memora_studio",
        )
        db.add(project)
        db.flush()

        member = ProjectMember(
            project_id=project.id,
            user_id=owner.id,
            teammate_identity="owner@example.com",
            role="owner",
        )
        agent = Agent(
            project_id=project.id,
            provider=AgentProvider.CODEX.value,
            display_name="Codex CLI",
        )
        db.add_all([member, agent])
        db.flush()

        sess = SessionModel(
            project_id=project.id,
            agent_id=agent.id,
            task_title="Fix pool leak",
            memory_mode=MemoryMode.ON.value,
        )
        db.add(sess)
        db.flush()

        attempt = Attempt(
            session_id=sess.id,
            approach="Increase pool size",
            reason="Exhaustion still happened",
            outcome=AttemptOutcome.FAILED.value,
            evidence="5/5 connections open",
        )
        handoff = Handoff(
            session_id=sess.id,
            done=["Closed pool on shutdown"],
            next=["Verify in Claude Code"],
            broken=[],
        )
        eval_run = EvaluationRun(
            project_id=project.id,
            task_label="pool-leak",
            memory_mode=MemoryMode.ON.value,
            agent_provider=AgentProvider.CODEX.value,
            elapsed_seconds=14.2,
            steps_count=4,
            failed_attempts_count=0,
        )
        audit = AuditEvent(
            project_id=project.id,
            actor_label="owner@example.com",
            event_type="project.created",
            event_metadata={"slug": "memora-studio"},
        )
        db.add_all([attempt, handoff, eval_run, audit])
        db.commit()

        # Unique slug constraint
        dup_slug = Project(
            owner_id=owner.id,
            name="Dup",
            slug="memora-studio",
            geniffy_space_name="team_other",
        )
        db.add(dup_slug)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        # Canonical handoff uniqueness per session
        dup_handoff = Handoff(
            session_id=sess.id,
            done=["Second"],
            next=[],
            broken=[],
        )
        db.add(dup_handoff)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

    engine.dispose()
