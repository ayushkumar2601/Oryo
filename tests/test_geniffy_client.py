"""Unit tests for GeniffyClientWrapper, error mapping, and GeniffyMCPClient."""

from __future__ import annotations

import json
from unittest.mock import MagicMock

import httpx
import pytest
from geniffy import (
    APIConnectionError,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    RateLimitError,
    UsageLimitError,
)

from memora.config.settings import MemoraSettings
from memora.core.exceptions import (
    GeniffyAuthError,
    GeniffyConnectionError,
    GeniffyNotFoundError,
    GeniffyRateLimitError,
    GeniffyTimeoutError,
    GeniffyUsageLimitError,
    GeniffyValidationError,
    MCPIntegrationError,
)
from memora.integrations.geniffy.client import GeniffyClientWrapper, map_geniffy_error
from memora.integrations.geniffy.mcp_client import GeniffyMCPClient


def _make_settings() -> MemoraSettings:
    return MemoraSettings(
        _env_file=None,
        geniffy_api_key="gnf_live_test_key_000111222",
        geniffy_project_space="memora_studio1",
        memora_project_id="memora_studio1",
    )


def test_client_wrapper_verifies_auth() -> None:
    settings = _make_settings()
    mock_sdk = MagicMock()
    mock_sdk.me.return_value = {
        "limited": True,
        "space": "memora_studio1",
        "key_name": "codex-agent",
        "token": "should-be-filtered",
    }

    with GeniffyClientWrapper(settings, sdk_client=mock_sdk) as wrapper:
        auth = wrapper.verify_auth()

    assert auth.authenticated is True
    assert auth.limited is True
    assert auth.space == "memora_studio1"
    assert "token" not in auth.raw


def test_client_wrapper_maps_auth_error_without_leaking_key() -> None:
    settings = _make_settings()
    mock_sdk = MagicMock()
    mock_sdk.me.side_effect = AuthenticationError(
        "Invalid Bearer gnf_live_test_key_000111222",
        status=401,
        code="unauthorized",
        request_id="req_123",
    )

    with GeniffyClientWrapper(settings, sdk_client=mock_sdk) as wrapper, pytest.raises(
        GeniffyAuthError
    ) as exc_info:
        wrapper.verify_auth()

    assert exc_info.value.status_code == 401
    assert exc_info.value.request_id == "req_123"
    assert "000111222" not in str(exc_info.value)


def test_client_wrapper_for_space_shares_pool_without_mutating_parent() -> None:
    settings = _make_settings()
    mock_sdk = MagicMock()
    child_sdk = MagicMock()
    mock_sdk.space.return_value = child_sdk
    http_client = httpx.Client()

    try:
        parent = GeniffyClientWrapper(settings, sdk_client=mock_sdk, http_client=http_client)
        derived = parent.for_space("team_alpha", project_id="proj-alpha")

        assert parent.settings.geniffy_project_space == "memora_studio1"
        assert derived.settings.geniffy_project_space == "team_alpha"
        assert derived.settings.memora_project_id == "proj-alpha"
        assert derived.client is child_sdk
        mock_sdk.space.assert_called_once_with("team_alpha")

        # Closing derived wrapper must not close shared http_client.
        derived.close()
        assert http_client.is_closed is False
    finally:
        http_client.close()


@pytest.mark.parametrize(
    ("sdk_exc", "expected_cls"),
    [
        (NotFoundError("not found", status=404), GeniffyNotFoundError),
        (BadRequestError("bad space", status=400, code="bad_space"), GeniffyValidationError),
        (RateLimitError("slow down", status=429), GeniffyRateLimitError),
        (UsageLimitError("quota reached", status=402), GeniffyUsageLimitError),
        (APIConnectionError("connection failed"), GeniffyConnectionError),
        (APIConnectionError("Request timed out"), GeniffyTimeoutError),
        (httpx.ReadTimeout("read timeout"), GeniffyTimeoutError),
    ],
)
def test_error_mapping(sdk_exc: Exception, expected_cls: type[Exception]) -> None:
    mapped = map_geniffy_error(sdk_exc)
    assert isinstance(mapped, expected_cls)


def test_skills_review_status_fetches_review_and_findings() -> None:
    settings = _make_settings()

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["X-Geniffy-Space"] == "memora_studio1"
        if request.url.path == "/v1/review":
            return httpx.Response(
                200,
                json={"review_first": True, "waiting": 2, "drafts": 1},
            )
        if request.url.path == "/v1/findings":
            return httpx.Response(
                200,
                json={"waiting": 3, "findings": [{"id": 1}, {"id": 2}, {"id": 3}]},
            )
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    http_client = httpx.Client(transport=transport)
    mock_sdk = MagicMock()

    with GeniffyClientWrapper(settings, sdk_client=mock_sdk, http_client=http_client) as wrapper:
        review = wrapper.get_skills_review_status()

    assert review.review_first is True
    assert review.waiting_lessons == 2
    assert review.draft_lessons == 1
    assert review.open_findings == 3


def test_mcp_client_initialize_list_and_call() -> None:
    settings = _make_settings()

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        method = body["method"]
        if method == "initialize":
            return httpx.Response(
                200,
                headers={"Mcp-Session-Id": "sess-1"},
                json={
                    "jsonrpc": "2.0",
                    "id": body["id"],
                    "result": {"serverInfo": {"name": "geniffy"}},
                },
            )
        if method == "tools/list":
            return httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": body["id"],
                    "result": {
                        "tools": [{"name": "briefing"}, {"name": "search"}, {"name": "remember"}]
                    },
                },
            )
        if method == "tools/call":
            return httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": body["id"],
                    "result": {
                        "isError": False,
                        "structuredContent": {"results": []},
                        "content": [{"type": "text", "text": '{"results": []}'}],
                    },
                },
            )
        return httpx.Response(400)

    http_client = httpx.Client(transport=httpx.MockTransport(handler))
    with GeniffyMCPClient(settings, http_client=http_client) as mcp:
        init_res = mcp.initialize()
        tools = mcp.list_tools()
        call_res = mcp.call_tool("search", {"query": "pool"})

    assert init_res["serverInfo"]["name"] == "geniffy"
    assert [t["name"] for t in tools] == ["briefing", "search", "remember"]
    assert call_res.is_error is False
    assert call_res.structured_content == {"results": []}


def test_mcp_client_handles_auth_and_rpc_errors() -> None:
    settings = _make_settings()

    auth_http = httpx.Client(
        transport=httpx.MockTransport(lambda req: httpx.Response(401, text="Unauthorized"))
    )
    with GeniffyMCPClient(settings, http_client=auth_http) as mcp, pytest.raises(GeniffyAuthError):
        mcp.initialize()

    rpc_err_http = httpx.Client(
        transport=httpx.MockTransport(
            lambda req: httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "error": {"code": -32602, "message": "Invalid params"},
                },
            )
        )
    )
    with GeniffyMCPClient(settings, http_client=rpc_err_http) as mcp, pytest.raises(
        MCPIntegrationError
    ):
        mcp.list_tools()
