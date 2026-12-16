"""Synthetic PostgreSQL pool lifecycle fixture (no real database required)."""

from __future__ import annotations


class PoolExhaustedError(RuntimeError):
    """Raised when the synthetic connection pool runs out of available slots."""


class SyntheticConnectionPool:
    """In-memory connection pool simulator tracking open slots across app restarts."""

    def __init__(self, *, max_connections: int = 3, idle_timeout_seconds: float = 30.0) -> None:
        self.max_connections = max_connections
        self.idle_timeout_seconds = idle_timeout_seconds
        self.open_connections = 0
        self.closed = False

    def acquire_startup_connection(self) -> None:
        if self.open_connections >= self.max_connections:
            raise PoolExhaustedError(
                f"Pool exhausted: {self.open_connections}/{self.max_connections} connections open."
            )
        self.open_connections += 1
        self.closed = False

    def close(self) -> None:
        self.open_connections = 0
        self.closed = True


class SyntheticAppLifecycle:
    """Simulates application startup/shutdown lifecycle for the synthetic pool."""

    def __init__(
        self,
        pool: SyntheticConnectionPool,
        *,
        close_pool_on_shutdown: bool = False,
    ) -> None:
        self.pool = pool
        self.close_pool_on_shutdown = close_pool_on_shutdown
        self.running = False

    def startup(self) -> None:
        self.pool.acquire_startup_connection()
        self.running = True

    def shutdown(self) -> None:
        self.running = False
        if self.close_pool_on_shutdown:
            self.pool.close()
