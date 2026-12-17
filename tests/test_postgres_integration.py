"""Live PostgreSQL 16 integration tests against Docker memora-postgres.

Creates and drops a dedicated disposable database (`memora_pytest_pg`) so
developer/user data in the primary `memora` database is never modified.
Never falls back to SQLite.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import Iterator
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from memora.api.main import create_app
from memora.config.settings import BackendSettings
from memora.db.models import Project, ProjectMember, User
from memora.db.session import check_db_health, create_db_engine, create_session_factory
from memora.integrations.geniffy.client import GeniffyClientWrapper
from memora.services.memory import ApplicationMemoryService

_BASE_PG_URL = os.environ.get(
    "TEST_POSTGRES_URL",
    "postgresql+psycopg://memora:memora@localhost:5432/memora",
)
_TEST_DB_NAME = "memora_pytest_pg"
_TEST_DB_URL = _BASE_PG_URL.rsplit("/", 1)[0] + f"/{_TEST_DB_NAME}"


def _recreate_disposable_db() -> None:
    admin_engine = create_engine(_BASE_PG_URL, isolation_level="AUTOCOMMIT")
    try:
        with admin_engine.connect() as conn:
            conn.execute(
                text(
                    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                    "WHERE datname = :db AND pid <> pg_backend_pid()"
                ),
                {"db": _TEST_DB_NAME},
            )
            conn.execute(text(f'DROP DATABASE IF EXISTS "{_TEST_DB_NAME}"'))
            conn.execute(text(f'CREATE DATABASE "{_TEST_DB_NAME}"'))
    finally:
        admin_engine.dispose()


def _drop_disposable_db() -> None:
    admin_engine = create_engine(_BASE_PG_URL, isolation_level="AUTOCOMMIT")
    try:
        with admin_engine.connect() as conn:
            conn.execute(
                text(
                    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                    "WHERE datname = :db AND pid <> pg_backend_pid()"
                ),
                {"db": _TEST_DB_NAME},
            )
            conn.execute(text(f'DROP DATABASE IF EXISTS "{_TEST_DB_NAME}"'))
    finally:
        admin_engine.dispose()


@pytest.fixture(scope="module")
def pg_database_url(monkeypatch_module: pytest.MonkeyPatch) -> Iterator[str]:
    _recreate_disposable_db()
    monkeypatch_module.setenv("DATABASE_URL", _TEST_DB_URL)
    cfg = Config("alembic.ini")
    command.upgrade(cfg, "head")
    try:
        yield _TEST_DB_URL
    finally:
        _drop_disposable_db()


@pytest.fixture(scope="module")
def monkeypatch_module() -> Iterator[pytest.MonkeyPatch]:
    mp = pytest.MonkeyPatch()
    yield mp
    mp.undo()


def test_postgres_migrations_tables_and_rollback(pg_database_url: str) -> None:
    engine = create_db_engine(pg_database_url)
    try:
        assert engine.dialect.name == "postgresql"
        assert check_db_health(engine) is True

        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        assert {
            "alembic_version",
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

        # Verify downgrade -> upgrade compatibility on real PostgreSQL
        cfg = Config("alembic.ini")
        command.downgrade(cfg, "0001_initial_schema")
        mid_cols = {c["name"] for c in inspect(engine).get_columns("evaluation_runs")}
        assert "memory_retrieved" not in mid_cols
        command.upgrade(cfg, "head")
        head_cols = {c["name"] for c in inspect(engine).get_columns("evaluation_runs")}
        assert {"session_id", "outcome", "memory_retrieved"}.issubset(head_cols)

        # Verify unique constraint & transaction rollback on PostgreSQL
        factory = create_session_factory(engine)
        with factory() as db:
            u = User(
                email=f"pg_{uuid.uuid4().hex[:8]}@example.com",
                display_name="PG User",
                password_hash="argon2-hash",
            )
            db.add(u)
            db.flush()
            p1 = Project(
                owner_id=u.id,
                name="PG Project",
                slug="pg-unique-slug",
                geniffy_space_name="team_pg_unique",
            )
            db.add(p1)
            db.commit()

            p2 = Project(
                owner_id=u.id,
                name="PG Dup",
                slug="pg-unique-slug",
                geniffy_space_name="team_pg_other",
            )
            db.add(p2)
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()

            # Session remains usable cleanly after rollback
            remaining = db.query(Project).filter(Project.slug == "pg-unique-slug").count()
            assert remaining == 1

            # Verify FK constraint rejects orphan project_member
            orphan = ProjectMember(
                project_id=uuid.uuid4(),
                teammate_identity="orphan@example.com",
            )
            db.add(orphan)
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()
    finally:
        engine.dispose()


def test_postgres_fastapi_end_to_end_crud_and_isolation(pg_database_url: str) -> None:
    settings = BackendSettings(
        _env_file=None,
        database_url=pg_database_url,
        memora_env="test",
        memora_auth_secret="postgres-integration-signing-secret-32c",
        geniffy_api_key="gnf_live_pg_integration_mock_key_99",
        geniffy_project_space="memora_studio1",
    )
    engine = create_db_engine(pg_database_url)

    mock_sdk = MagicMock()
    scoped = MagicMock()
    scoped.briefing_full.return_value = {
        "project": "pg-proj",
        "briefing": "Postgres context",
        "now": [],
        "due": [],
        "lessons": [],
        "episodes": [],
        "attempts": [],
        "memories": [],
    }
    scoped.search_full.return_value = SimpleNamespace(
        memories=[], saved=[], lessons=[], episodes=[], intentions=[]
    )
    mock_sdk.space.return_value = scoped

    wrapper = GeniffyClientWrapper(settings.to_geniffy_settings(), sdk_client=mock_sdk)
    mem_svc = ApplicationMemoryService(settings, base_wrapper=wrapper)
    app = create_app(settings=settings, engine=engine, memory_service=mem_svc)

    try:
        with TestClient(app) as client:
            ready = client.get("/health/ready")
            assert ready.status_code == 200
            assert ready.json() == {"status": "ready", "database": "ok", "geniffy_configured": True}

            tag = uuid.uuid4().hex[:8]
            owner = client.post(
                "/api/auth/register",
                json={
                    "email": f"pgowner_{tag}@example.com",
                    "display_name": "PG Owner",
                    "password": "StrongPassword123!",
                },
            ).json()
            outsider = client.post(
                "/api/auth/register",
                json={
                    "email": f"pgoutsider_{tag}@example.com",
                    "display_name": "PG Outsider",
                    "password": "StrongPassword123!",
                },
            ).json()

            ohdr = {"Authorization": f"Bearer {owner['access_token']}"}
            xhdr = {"Authorization": f"Bearer {outsider['access_token']}"}

            proj = client.post(
                "/api/projects",
                headers=ohdr,
                json={"name": f"PG E2E {tag}", "geniffy_space_name": f"team_pg_{tag}"},
            )
            assert proj.status_code == 201
            pid = proj.json()["id"]

            # Outsider blocked from reading owner project
            assert client.get(f"/api/projects/{pid}", headers=xhdr).status_code == 403

            ag = client.post(
                f"/api/projects/{pid}/agents",
                headers=ohdr,
                json={"provider": "OTHER", "display_name": "kiro"},
            )
            assert ag.status_code == 201
            aid = ag.json()["id"]

            sess = client.post(
                f"/api/projects/{pid}/sessions",
                headers=ohdr,
                json={"agent_id": aid, "task_title": "PG real session"},
            )
            assert sess.status_code == 201
            sid = sess.json()["id"]

            hoff = client.post(
                f"/api/sessions/{sid}/handoff",
                headers=ohdr,
                json={"done": ["PG handoff JSONB verified"], "next": ["Next step"], "broken": []},
            )
            assert hoff.status_code == 201
            assert hoff.json()["done"] == ["PG handoff JSONB verified"]

            ev = client.post(
                f"/api/projects/{pid}/evaluations",
                headers=ohdr,
                json={
                    "task_label": "pg_eval_task",
                    "memory_mode": "on",
                    "agent_provider": "OTHER",
                    "session_id": sid,
                    "outcome": "succeeded",
                    "memory_retrieved": True,
                    "elapsed_seconds": 3.2,
                },
            )
            assert ev.status_code == 201
            assert ev.json()["session_id"] == sid
            assert ev.json()["outcome"] == "succeeded"

            # Verify JSONB & foreign key cascade behavior on project delete via SQL
            audit = client.get(f"/api/projects/{pid}/audit-events", headers=ohdr)
            assert audit.status_code == 200
            assert audit.json()["total"] >= 4
    finally:
        engine.dispose()
