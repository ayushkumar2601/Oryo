"""Official Geniffy integration layer for Memora."""

from .briefing import BriefingResult, build_task_cue, retrieve_briefing
from .client import AuthStatus, GeniffyClientWrapper, SkillsReviewStatus, map_geniffy_error
from .mcp_client import GeniffyMCPClient, MCPToolResult
from .operations import (
    CorrectionResult,
    GeniffyMemory,
    MemoryDetailResult,
    MemoryItem,
    RememberResult,
    SearchResult,
    SourceStatusResult,
    assert_no_secrets,
)

__all__ = [
    "AuthStatus",
    "BriefingResult",
    "CorrectionResult",
    "GeniffyClientWrapper",
    "GeniffyMCPClient",
    "GeniffyMemory",
    "MCPToolResult",
    "MemoryDetailResult",
    "MemoryItem",
    "RememberResult",
    "SearchResult",
    "SkillsReviewStatus",
    "SourceStatusResult",
    "assert_no_secrets",
    "build_task_cue",
    "map_geniffy_error",
    "retrieve_briefing",
]
