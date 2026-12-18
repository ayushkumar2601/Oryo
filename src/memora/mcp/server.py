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


DEFAULT_USER_CREDS_FILE = Path.home() / ".config" / "oryo" / "credentials.env"


def _env_file_has_key(env_path: Path, key: str = "GENIFFY_API_KEY") -> bool:
    if not env_path.is_file():
        return False
    try:
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            lhs, rhs = line.split("=", 1)
            if lhs.strip() == key and rhs.strip().strip("\"'`"):
                return True
    except OSError:
        return False
    return False


def resolve_credentials_env_file(*, cwd: Path | None = None) -> Path | None:
    """Resolve `.env` in cwd, then user credentials, unless env sets GENIFFY_API_KEY."""
    if os.environ.get("GENIFFY_API_KEY", "").strip():
        return None
    base_dir = cwd or Path.cwd()
    local_env = base_dir / ".env"
    if _env_file_has_key(local_env):
        return local_env
    override = os.environ.get("ORYO_CREDENTIALS_FILE", "").strip()
    user_env = (
        Path(override).expanduser()
        if override
        else Path.home() / ".config" / "oryo" / "credentials.env"
    )
    if _env_file_has_key(user_env):
        return user_env
    if local_env.is_file():
        return local_env
    return None


def _build_default_workflow() -> tuple[GeniffyClientWrapper, MemoraWorkflow]:
    env_path = resolve_credentials_env_file()
    settings = load_settings(env_file=env_path)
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
        title="Oryo Shared Agent Memory",
        instructions=(
            "Oryo workflow server backed by Geniffy. Call memora_start_session before coding, "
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
        env_path = resolve_credentials_env_file()
        settings = load_settings(env_file=env_path)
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
