"""Reproducible synthetic tests for the connection pool shutdown bug."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_APP_DIR = Path(__file__).resolve().parent
if str(_APP_DIR) not in sys.path:
    sys.path.insert(0, str(_APP_DIR))

from pool_service import (  # noqa: E402
    PoolExhaustedError,
    SyntheticAppLifecycle,
    SyntheticConnectionPool,
)


def test_bug_reproduction_exhausts_pool_without_shutdown_close() -> None:
    pool = SyntheticConnectionPool(max_connections=3)
    app = SyntheticAppLifecycle(pool, close_pool_on_shutdown=False)

    for _ in range(3):
        app.startup()
        app.shutdown()

    with pytest.raises(PoolExhaustedError, match="Pool exhausted"):
        app.startup()


def test_dead_end_larger_pool_still_exhausts_on_restarts() -> None:
    pool = SyntheticConnectionPool(max_connections=5, idle_timeout_seconds=5.0)
    app = SyntheticAppLifecycle(pool, close_pool_on_shutdown=False)

    for _ in range(5):
        app.startup()
        app.shutdown()

    with pytest.raises(PoolExhaustedError, match="5/5"):
        app.startup()


def test_fix_closing_pool_during_shutdown_prevents_exhaustion() -> None:
    pool = SyntheticConnectionPool(max_connections=3)
    app = SyntheticAppLifecycle(pool, close_pool_on_shutdown=True)

    for _ in range(10):
        app.startup()
        app.shutdown()
        assert pool.open_connections == 0
        assert pool.closed is True
