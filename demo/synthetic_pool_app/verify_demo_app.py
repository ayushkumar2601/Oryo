#!/usr/bin/env python3
"""Deterministic CLI runner demonstrating buggy, dead-end, and fixed pool modes."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_APP_DIR = Path(__file__).resolve().parent
if str(_APP_DIR) not in sys.path:
    sys.path.insert(0, str(_APP_DIR))

from pool_service import (  # noqa: E402
    PoolExhaustedError,
    SyntheticAppLifecycle,
    SyntheticConnectionPool,
)


def run_buggy_mode() -> bool:
    pool = SyntheticConnectionPool(max_connections=3)
    app = SyntheticAppLifecycle(pool, close_pool_on_shutdown=False)
    try:
        for cycle in range(1, 6):
            app.startup()
            app.shutdown()
            _ = cycle
    except PoolExhaustedError as exc:
        print(f"[BUGGY] Reproduced expected failure: {exc}")
        return False
    return True


def run_larger_pool_dead_end() -> bool:
    pool = SyntheticConnectionPool(max_connections=5, idle_timeout_seconds=5.0)
    app = SyntheticAppLifecycle(pool, close_pool_on_shutdown=False)
    try:
        for _cycle in range(1, 8):
            app.startup()
            app.shutdown()
    except PoolExhaustedError as exc:
        print(f"[DEAD-END] Larger max_connections=5 still exhausted: {exc}")
        return False
    return True


def run_fixed_mode() -> bool:
    pool = SyntheticConnectionPool(max_connections=3)
    app = SyntheticAppLifecycle(pool, close_pool_on_shutdown=True)
    for _cycle in range(1, 11):
        app.startup()
        app.shutdown()
        assert pool.open_connections == 0
        assert pool.closed is True
    print("[FIXED] 10 startup/shutdown cycles passed with open_connections=0 after shutdown.")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify synthetic connection pool modes.")
    parser.add_argument(
        "--mode",
        choices=["buggy", "larger-pool-dead-end", "fixed", "all"],
        default="all",
    )
    args = parser.parse_args()

    if args.mode == "buggy":
        return 0 if run_buggy_mode() else 1
    if args.mode == "larger-pool-dead-end":
        return 0 if run_larger_pool_dead_end() else 1
    if args.mode == "fixed":
        return 0 if run_fixed_mode() else 1

    buggy_ok = run_buggy_mode()
    dead_end_ok = run_larger_pool_dead_end()
    fixed_ok = run_fixed_mode()
    return 0 if (not buggy_ok and not dead_end_ok and fixed_ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())
