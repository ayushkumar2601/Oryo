"""Streamable HTTP client for verifying the official Geniffy MCP endpoint."""

from __future__ import annotations

import json
from typing import Any

import httpx
from pydantic import BaseModel, Field

from memora.config.settings import MemoraSettings
from memora.core.exceptions import (
    GeniffyAuthError,
    GeniffyConnectionError,
    GeniffyTimeoutError,
    MCPIntegrationError,
)
from memora.utils.logging import get_logger, redact_secrets

logger = get_logger(__name__)

MCP_PROTOCOL_VERSION = "2025-11-25"


class MCPToolResult(BaseModel):
    """Normalized response from an MCP tools/call request."""

    tool_name: str
    is_error: bool = False
    structured_content: dict[str, Any] = Field(default_factory=dict)
    text: str = ""


class GeniffyMCPClient:
    """Minimal Streamable HTTP JSON-RPC 2.0 client for https://api.geniffy.com/mcp."""

    def __init__(
        self,
        settings: MemoraSettings,
        *,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._settings = settings
        self._owns_http = http_client is None
        self._http = http_client or httpx.Client(timeout=settings.geniffy_timeout_seconds)
        self._req_id = 0
        self._session_id: str | None = None

    def close(self) -> None:
        if self._owns_http:
            self._http.close()

    def __enter__(self) -> GeniffyMCPClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def _headers(self) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self._settings.geniffy_api_key.get_secret_value()}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": MCP_PROTOCOL_VERSION,
        }
        if self._session_id:
            headers["Mcp-Session-Id"] = self._session_id
        return headers

    def _rpc(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self._req_id += 1
        payload: dict[str, Any] = {
            "jsonrpc": "2.0",
            "id": self._req_id,
            "method": method,
        }
        if params is not None:
            payload["params"] = params

        try:
            resp = self._http.post(
                self._settings.geniffy_mcp_url,
                headers=self._headers(),
                json=payload,
            )
        except httpx.TimeoutException as exc:
            raise GeniffyTimeoutError(redact_secrets(f"MCP request timed out: {exc}")) from exc
        except httpx.HTTPError as exc:
            raise GeniffyConnectionError(redact_secrets(f"MCP transport error: {exc}")) from exc

        if "mcp-session-id" in resp.headers:
            self._session_id = resp.headers["mcp-session-id"]

        if resp.status_code in (401, 403):
            raise GeniffyAuthError(
                redact_secrets(f"MCP authentication failed ({resp.status_code})."),
                status_code=resp.status_code,
                request_id=resp.headers.get("x-request-id"),
            )
        if resp.status_code >= 400:
            raise MCPIntegrationError(
                redact_secrets(f"MCP HTTP {resp.status_code}: {resp.text[:300]}"),
                status_code=resp.status_code,
                request_id=resp.headers.get("x-request-id"),
            )

        data = self._parse_rpc_body(resp)
        if "error" in data:
            err = data["error"]
            raise MCPIntegrationError(
                redact_secrets(f"MCP JSON-RPC error {err.get('code')}: {err.get('message')}"),
                code=str(err.get("code")) if err.get("code") is not None else None,
                request_id=resp.headers.get("x-request-id"),
            )
        return dict(data.get("result") or {})

    @staticmethod
    def _parse_rpc_body(resp: httpx.Response) -> dict[str, Any]:
        content_type = resp.headers.get("content-type", "")
        if "text/event-stream" in content_type:
            for line in resp.text.splitlines():
                if line.startswith("data:"):
                    raw_json = line.removeprefix("data:").strip()
                    if raw_json:
                        return json.loads(raw_json)
            raise MCPIntegrationError("Empty SSE response from MCP server.")
        try:
            return resp.json()
        except ValueError as exc:
            raise MCPIntegrationError(
                redact_secrets(f"Invalid JSON from MCP server: {resp.text[:200]}")
            ) from exc

    def initialize(self) -> dict[str, Any]:
        """Perform MCP initialize handshake against https://api.geniffy.com/mcp."""
        return self._rpc(
            "initialize",
            {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "memora-phase0-verifier", "version": "0.1.0"},
            },
        )

    def list_tools(self) -> list[dict[str, Any]]:
        """List MCP tools exposed to the authenticated key."""
        result = self._rpc("tools/list", {})
        return list(result.get("tools") or [])

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> MCPToolResult:
        """Invoke a Geniffy MCP tool and return structured + text output."""
        result = self._rpc(
            "tools/call",
            {"name": name, "arguments": arguments or {}},
        )
        content_blocks = result.get("content") or []
        text_parts = [
            str(block.get("text", ""))
            for block in content_blocks
            if isinstance(block, dict) and block.get("type") == "text"
        ]
        return MCPToolResult(
            tool_name=name,
            is_error=bool(result.get("isError", False)),
            structured_content=dict(result.get("structuredContent") or {}),
            text="\n".join(text_parts),
        )
