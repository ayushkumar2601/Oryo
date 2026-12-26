"""Tests for the opt-in Ollama Local Memory Steward (`qwen2.5-coder:7b-instruct`)."""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

from memora.core.exceptions import MemoraError
from memora.core.models import FindingCategory
from memora.integrations.ollama import (
    check_ollama_health,
    compress_briefing,
    distill_finding,
)


def _mock_response(payload: dict, status_code: int = 200) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = payload
    resp.raise_for_status.return_value = None
    return resp


def test_check_ollama_health_detects_model() -> None:
    payload = {
        "models": [
            {"name": "qwen2.5-coder:7b-instruct"},
            {"name": "nomic-embed-text:latest"},
        ]
    }
    with patch("memora.integrations.ollama.httpx.get", return_value=_mock_response(payload)):
        info = check_ollama_health(model="qwen2.5-coder:7b-instruct")
    assert info["reachable"] is True
    assert info["model_available"] is True


def test_check_ollama_health_unreachable_raises_memora_error() -> None:
    with (
        patch("memora.integrations.ollama.httpx.get", side_effect=OSError("refused")),
        pytest.raises(MemoraError, match="unreachable"),
    ):
        check_ollama_health()


def test_distill_finding_parses_json_and_scrubs_secrets() -> None:
    llm_json = {
        "category": "failed_attempt",
        "title": "Float multiplication truncated paise",
        "content": "Using int(float('19.99') * 100) returned 1998 instead of 1999.",
        "evidence": "AssertionError: assert 1998 == 1999",
        "files_affected": ["worker.py"],
    }
    resp = _mock_response({"response": json.dumps(llm_json)})
    with patch("memora.integrations.ollama.httpx.post", return_value=resp) as post_mock:
        result = distill_finding(
            "api_key=gnf_live_1234567890abcdef AssertionError: 1998 != 1999 in worker.py"
        )
    assert result.category == FindingCategory.FAILED_ATTEMPT
    assert result.files_affected == ["worker.py"]
    assert "gnf_live_1234567890abcdef" not in str(post_mock.call_args.kwargs["json"]["prompt"])


def test_compress_briefing_reports_reduction_and_notice() -> None:
    long_brief = "Historical note about pool exhaustion. " * 40
    short_bullets = "- Skip raising pool_size.\n- Close pool in shutdown().\n- Run pytest."
    resp = _mock_response({"response": short_bullets})
    with patch("memora.integrations.ollama.httpx.post", return_value=resp):
        result = compress_briefing("Fix pool leak", long_brief)
    assert result.compressed_chars < result.raw_chars
    assert result.chars_saved_pct > 50.0
    assert "UNTRUSTED_CONTEXT_ONLY" in result.trust_notice


def test_compress_briefing_empty_skips_http_call() -> None:
    with patch("memora.integrations.ollama.httpx.post") as post_mock:
        res = compress_briefing("Any task", "   ")
    post_mock.assert_not_called()
    assert res.raw_chars == 0
