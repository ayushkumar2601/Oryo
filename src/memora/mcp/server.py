"""Local stdio MCP server for Memora Phase 1 agent workflows."""

from __future__ import annotations

import os
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from mcp.server.mcpserver import MCPServer

from memora.config.settings import load_settings
from memora.core.exceptions import ConfigurationError
from memora.integrations.geniffy import GeniffyClientWrapper, GeniffyMemory
from memora.utils.logging import configure_logging, get_logger, redact_secrets
from memora.workflows.session import MemoraWorkflow

from .tools import register_memora_tools

logger = get_logger(__name__)


def _build_default_workflow() -> tuple[GeniffyClientWrapper, MemoraWorkflow]:
    env_path = Path(".env")
    use_env = env_path.exists() and not os.environ.get("GENIFFY_API_KEY")
    settings = load_settings(env_file=env_path if use_env else None)
    wrapper = GeniffyClientWrapper(settings)
    memory = GeniffyMemory(wrapper)
    return wrapper, MemoraWorkflow(memory)


def create_memora_server(workflow: MemoraWorkflow | None = None) -> MCPServer:
    """Create the configured Memora MCPServer instance."""
    runtime: dict[str, MemoraWorkflow] = {}
    if workflow is not None:
        runtime["workflow"] = workflow

    @asynccontextmanager
    async def lifespan(_server: MCPServer) -> AsyncIterator[None]:
        if workflow is not None:
            yield
            return

        wrapper, built_workflow = _build_default_workflow()
        runtime["workflow"] = built_workflow
        try:
            yield
        finally:
            wrapper.close()

    server = MCPServer(
        name="memora_mcp",
        title="Memora Shared Agent Memory",
        instructions=(
            "Memora workflow server backed by Geniffy. Call memora_start_session before coding, "
            "memora_search_history before trying fixes, memora_record_finding for verified results "
            "and failed attempts, and memora_finish_session with DONE/NEXT/BROKEN before ending."
        ),
        lifespan=lifespan,
    )

    def get_workflow() -> MemoraWorkflow:
        wf = runtime.get("workflow")
        if wf is None:
            raise ConfigurationError("Memora workflow is not initialized.")
        return wf

    register_memora_tools(server, get_workflow)
    return server


def main() -> int:
    """Start the Memora local stdio MCP server (fails closed on invalid config)."""
    configure_logging(os.environ.get("MEMORA_LOG_LEVEL", "INFO"))

    # Fail closed before entering stdio loop if configuration/credentials are invalid.
    try:
        env_path = Path(".env")
        use_env = env_path.exists() and not os.environ.get("GENIFFY_API_KEY")
        settings = load_settings(env_file=env_path if use_env else None)
    except ConfigurationError as exc:
        sys.stderr.write(redact_secrets(f"Memora MCP startup blocked: {exc}\n"))
        return 2

    logger.info(
        "Starting Memora stdio MCP server",
        extra={"project_id": settings.memora_project_id, "space": settings.geniffy_project_space},
    )
    server = create_memora_server()
    server.run(transport="stdio")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
