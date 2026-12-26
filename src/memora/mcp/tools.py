"""MCP tool registrations bridging tool calls to MemoraWorkflow."""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, Any, Literal

import anyio
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field, ValidationError

from memora.core.exceptions import MemoraError
from memora.core.models import ConfidenceLevel, FindingCategory
from memora.utils.logging import get_logger, redact_secrets
from memora.workflows.session import MemoraWorkflow

from .schemas import (
    CheckDiffInput,
    CorrectMemoryInput,
    FinishSessionInput,
    ForgetMemoryInput,
    LocalBriefInput,
    RecordFindingInput,
    SearchHistoryInput,
    StartSessionInput,
)

logger = get_logger(__name__)


def _raise_tool_error(exc: Exception) -> None:
    if isinstance(exc, ValidationError):
        details = "; ".join(
            f"{'.'.join(str(p) for p in err.get('loc', ()))}: {err.get('msg')}"
            for err in exc.errors()
        )
        raise ToolError(redact_secrets(f"Invalid tool input: {details}")) from exc
    if isinstance(exc, MemoraError):
        logger.warning(
            "Memora tool call failed",
            extra={
                "error_type": type(exc).__name__,
                "request_id": getattr(exc, "request_id", None),
                "status_code": getattr(exc, "status_code", None),
            },
        )
        raise ToolError(redact_secrets(str(exc))) from exc
    logger.error("Unexpected MCP tool error", extra={"error_type": type(exc).__name__})
    raise ToolError(redact_secrets(f"Unexpected error: {type(exc).__name__}")) from exc


def register_memora_tools(
    server: MCPServer,
    get_workflow: Callable[[], MemoraWorkflow],
) -> None:
    """Register the five Phase 1 Memora workflow tools on an MCPServer."""

    @server.tool(
        name="memora_start_session",
        description=(
            "Start a Memora shared-memory session for a coding task. Retrieves a task-specific "
            "Geniffy briefing, prior engineering attempts, and outstanding handoffs."
        ),
        annotations=ToolAnnotations(
            title="Start Memora Session",
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=False,
            openWorldHint=False,
        ),
    )
    async def memora_start_session(
        task: Annotated[str, Field(description="Current coding or debugging task", min_length=3)],
        agent_name: Annotated[
            str, Field(description="Calling agent name, e.g. 'codex' or 'claude-code'")
        ],
        project_id: Annotated[
            str, Field(description="Trusted project identifier, e.g. 'memora_studio1'")
        ],
        developer_id: Annotated[
            str | None, Field(description="Optional teammate identifier")
        ] = None,
    ) -> dict[str, Any]:
        try:
            validated = StartSessionInput(
                task=task,
                agent_name=agent_name,
                project_id=project_id,
                developer_id=developer_id,
            )
            wf = get_workflow()
            result = await anyio.to_thread.run_sync(
                lambda: wf.start_session(
                    task=validated.task,
                    agent_name=validated.agent_name,
                    project_id=validated.project_id,
                    developer_id=validated.developer_id,
                )
            )
            return result.model_dump(mode="json")
        except Exception as exc:
            _raise_tool_error(exc)
            raise  # unreachable

    @server.tool(
        name="memora_search_history",
        description=(
            "Search shared project memory for prior failed attempts, verified fixes, "
            "decisions, and constraints before proposing or applying code changes."
        ),
        annotations=ToolAnnotations(
            title="Search Memora History",
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
    )
    async def memora_search_history(
        query: Annotated[str, Field(description="Search query in plain language", min_length=2)],
        session_id: Annotated[
            str, Field(description="Active session_id from memora_start_session")
        ],
        category: Annotated[
            FindingCategory | None,
            Field(description="Optional category filter"),
        ] = None,
        limit: Annotated[int, Field(description="Maximum results (1-50)", ge=1, le=50)] = 10,
    ) -> dict[str, Any]:
        try:
            validated = SearchHistoryInput(
                query=query,
                session_id=session_id,
                category=category,
                limit=limit,
            )
            wf = get_workflow()
            result = await anyio.to_thread.run_sync(
                lambda: wf.search_history(
                    query=validated.query,
                    session_id=validated.session_id,
                    category=validated.category,
                    limit=validated.limit,
                )
            )
            return result.model_dump(mode="json")
        except Exception as exc:
            _raise_tool_error(exc)
            raise

    @server.tool(
        name="memora_record_finding",
        description=(
            "Persist verified engineering knowledge (successful fix, failed attempt, "
            "architecture decision, bug discovery, constraint, or learning) to Geniffy."
        ),
        annotations=ToolAnnotations(
            title="Record Memora Finding",
            readOnlyHint=False,
            destructiveHint=False,
            idempotentHint=False,
            openWorldHint=False,
        ),
    )
    async def memora_record_finding(
        session_id: Annotated[
            str, Field(description="Active session_id from memora_start_session")
        ],
        category: Annotated[
            FindingCategory,
            Field(
                description=(
                    "One of: successful_fix, failed_attempt, architecture_decision, "
                    "bug_discovery, technical_constraint, learning"
                )
            ),
        ],
        title: Annotated[str, Field(description="Short searchable title", min_length=4)],
        content: Annotated[str, Field(description="Verified engineering finding", min_length=10)],
        evidence: Annotated[
            str,
            Field(description="Test output, error reason, or reproducible observation"),
        ] = "",
        files_affected: Annotated[
            list[str] | None,
            Field(description="Relative file paths affected by this finding"),
        ] = None,
        confidence: Annotated[
            ConfidenceLevel,
            Field(description="Verification confidence: verified, high, medium, or low"),
        ] = ConfidenceLevel.VERIFIED,
        verification_command: Annotated[
            str | None,
            Field(description="Optional command proving a successful_fix (e.g. 'pytest -q')"),
        ] = None,
        exit_code: Annotated[
            int | None,
            Field(description="Integer exit code (must be 0 for proof-gated successful_fix)"),
        ] = None,
        commit_sha: Annotated[
            str | None,
            Field(description="Optional git commit SHA anchoring the verified fix"),
        ] = None,
    ) -> dict[str, Any]:
        try:
            validated = RecordFindingInput(
                session_id=session_id,
                category=category,
                title=title,
                content=content,
                evidence=evidence,
                files_affected=files_affected or [],
                confidence=confidence,
                verification_command=verification_command,
                exit_code=exit_code,
                commit_sha=commit_sha,
            )
            wf = get_workflow()
            result = await anyio.to_thread.run_sync(
                lambda: wf.record_finding(
                    session_id=validated.session_id,
                    category=validated.category,
                    title=validated.title,
                    content=validated.content,
                    evidence=validated.evidence,
                    files_affected=validated.files_affected,
                    confidence=validated.confidence,
                    verification_command=validated.verification_command,
                    exit_code=validated.exit_code,
                    commit_sha=validated.commit_sha,
                )
            )
            return result.model_dump(mode="json")
        except Exception as exc:
            _raise_tool_error(exc)
            raise

    @server.tool(
        name="memora_correct_memory",
        description=(
            "Correct an outdated or inaccurate Geniffy memory while preserving audit history."
        ),
        annotations=ToolAnnotations(
            title="Correct Memora Memory",
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=False,
        ),
    )
    async def memora_correct_memory(
        memory_id: Annotated[str, Field(description="Geniffy memory ID (integer or 'memory:<n>')")],
        corrected_content: Annotated[str, Field(description="Accurate replacement statement")],
        reason: Annotated[str, Field(description="Why the previous memory was wrong or outdated")],
    ) -> dict[str, Any]:
        try:
            validated = CorrectMemoryInput(
                memory_id=memory_id,
                corrected_content=corrected_content,
                reason=reason,
            )
            wf = get_workflow()
            result = await anyio.to_thread.run_sync(
                lambda: wf.correct_memory(
                    memory_id=validated.memory_id,
                    corrected_content=validated.corrected_content,
                    reason=validated.reason,
                )
            )
            return result.model_dump(mode="json")
        except Exception as exc:
            _raise_tool_error(exc)
            raise

    @server.tool(
        name="memora_finish_session",
        description=(
            "Finish an active Memora session and persist a structured DONE / NEXT / BROKEN "
            "handoff to Geniffy for the next coding agent."
        ),
        annotations=ToolAnnotations(
            title="Finish Memora Session",
            readOnlyHint=False,
            destructiveHint=False,
            idempotentHint=False,
            openWorldHint=False,
        ),
    )
    async def memora_finish_session(
        session_id: Annotated[
            str, Field(description="Active session_id from memora_start_session")
        ],
        done: Annotated[
            list[str], Field(description="Completed & verified items (use [] if none)")
        ],
        next: Annotated[list[str], Field(description="Recommended next steps (use [] if none)")],
        broken: Annotated[
            list[str], Field(description="Failures, dead ends, blockers (use [] if none)")
        ],
        summary: Annotated[
            str | None, Field(description="Optional concise session summary")
        ] = None,
        files_changed: Annotated[
            list[str] | None, Field(description="Changed file paths")
        ] = None,
        tests_run: Annotated[
            list[str] | None, Field(description="Executed test commands/results")
        ] = None,
    ) -> dict[str, Any]:
        try:
            validated = FinishSessionInput(
                session_id=session_id,
                done=done,
                next=next,
                broken=broken,
                summary=summary,
                files_changed=files_changed or [],
                tests_run=tests_run or [],
            )
            wf = get_workflow()
            result = await anyio.to_thread.run_sync(
                lambda: wf.finish_session(
                    session_id=validated.session_id,
                    done=validated.done,
                    next_items=validated.next,
                    broken=validated.broken,
                    summary=validated.summary,
                    files_changed=validated.files_changed,
                    tests_run=validated.tests_run,
                )
            )
            return result.model_dump(mode="json")
        except Exception as exc:
            _raise_tool_error(exc)
            raise

    @server.tool(
        name="memora_forget",
        description=(
            "Permanently delete a learned Geniffy memory fact or an ingested source with a "
            "required audit reason."
        ),
        annotations=ToolAnnotations(
            title="Forget Memora Memory",
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=False,
        ),
    )
    async def memora_forget(
        target_type: Annotated[
            Literal["memory", "source"],
            Field(description="Whether to delete a learned 'memory' fact or raw 'source'"),
        ],
        target_id: Annotated[
            str,
            Field(description="Memory ID (integer / 'memory:<n>') or Geniffy source_id"),
        ],
        reason: Annotated[
            str,
            Field(description="Why this memory or source is being forgotten (min 4 chars)"),
        ],
    ) -> dict[str, Any]:
        try:
            validated = ForgetMemoryInput(
                target_type=target_type,
                target_id=target_id,
                reason=reason,
            )
            wf = get_workflow()
            result = await anyio.to_thread.run_sync(
                lambda: wf.forget_memory(
                    target_type=validated.target_type,
                    target_id=validated.target_id,
                    reason=validated.reason,
                )
            )
            return result.model_dump(mode="json")
        except Exception as exc:
            _raise_tool_error(exc)
            raise

    @server.tool(
        name="memora_check_diff",
        description=(
            "Check a unified git diff against recorded failed_attempt and STALE memories "
            "before committing or merging to catch reintroduced dead ends."
        ),
        annotations=ToolAnnotations(
            title="Check Diff Against Memory",
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
    )
    async def memora_check_diff(
        session_id: Annotated[
            str, Field(description="Active session_id from memora_start_session")
        ],
        diff_text: Annotated[
            str, Field(description="Unified git diff text (max 64 KB)")
        ],
        limit: Annotated[
            int, Field(description="Maximum negative/stale memories to scan (1-100)", ge=1, le=100)
        ] = 50,
    ) -> dict[str, Any]:
        try:
            validated = CheckDiffInput(
                session_id=session_id,
                diff_text=diff_text,
                limit=limit,
            )
            wf = get_workflow()
            result = await anyio.to_thread.run_sync(
                lambda: wf.check_diff(
                    session_id=validated.session_id,
                    diff_text=validated.diff_text,
                    limit=validated.limit,
                )
            )
            return result.model_dump(mode="json")
        except Exception as exc:
            _raise_tool_error(exc)
            raise

    @server.tool(
        name="memora_local_brief",
        description=(
            "Fetch a Geniffy briefing and compress it locally via Ollama (qwen2.5-coder) "
            "into at most 5 bullets to save cloud tokens while keeping raw context on-device."
        ),
        annotations=ToolAnnotations(
            title="Local Ollama Compressed Brief",
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
    )
    async def memora_local_brief(
        task: Annotated[str, Field(description="Task or bug to recall and compress", min_length=3)],
        model: Annotated[
            str | None,
            Field(description="Ollama model override (default: qwen2.5-coder:7b-instruct)"),
        ] = None,
    ) -> dict[str, Any]:
        try:
            from memora.integrations.ollama import compress_briefing

            validated = LocalBriefInput(task=task, model=model)
            wf = get_workflow()

            def _run() -> dict[str, Any]:
                briefing = wf._memory.briefing(validated.task, project=wf.trusted_project_id)
                compressed = compress_briefing(
                    validated.task,
                    briefing.briefing_text,
                    model=validated.model,
                )
                return compressed.model_dump(mode="json")

            return await anyio.to_thread.run_sync(_run)
        except Exception as exc:
            _raise_tool_error(exc)
            raise
