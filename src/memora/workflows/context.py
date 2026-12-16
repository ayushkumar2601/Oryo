"""Classify Geniffy briefings, memories, and saved passages into Memora context."""

from __future__ import annotations

from typing import Any

from memora.core.models import CategorizedContext, CategorizedMemoryItem, FindingCategory
from memora.integrations.geniffy.briefing import BriefingResult
from memora.integrations.geniffy.operations import SearchResult


def _infer_category(text: str, labels: dict[str, str] | None = None) -> str:
    if labels and labels.get("category"):
        return str(labels["category"])
    upper = text.upper()
    if "[FAILED_ATTEMPT]" in upper or "STATUS: FAILED" in upper or "FAILED APPROACH" in upper:
        return FindingCategory.FAILED_ATTEMPT.value
    if "[SUCCESSFUL_FIX]" in upper or "VERIFIED FIX" in upper:
        return FindingCategory.SUCCESSFUL_FIX.value
    if "[ARCHITECTURE_DECISION]" in upper or "ARCHITECTURE DECISION" in upper:
        return FindingCategory.ARCHITECTURE_DECISION.value
    if "[BUG_DISCOVERY]" in upper:
        return FindingCategory.BUG_DISCOVERY.value
    if "[TECHNICAL_CONSTRAINT]" in upper:
        return FindingCategory.TECHNICAL_CONSTRAINT.value
    if "[HANDOFF]" in upper:
        return "handoff"
    return "general"


def _add_unique(
    bucket: list[CategorizedMemoryItem],
    seen: set[str],
    item: CategorizedMemoryItem,
) -> None:
    dedup_key = f"{item.id}:{item.content[:80]}"
    if dedup_key in seen:
        return
    seen.add(dedup_key)
    bucket.append(item)


def _route_item(
    ctx: CategorizedContext,
    seen: set[str],
    item: CategorizedMemoryItem,
    *,
    is_unverified: bool = False,
) -> None:
    cat = item.category
    if cat == FindingCategory.FAILED_ATTEMPT.value:
        _add_unique(ctx.failed_attempts, seen, item)
    elif cat == FindingCategory.SUCCESSFUL_FIX.value:
        _add_unique(ctx.successful_fixes, seen, item)
    elif cat == FindingCategory.ARCHITECTURE_DECISION.value:
        _add_unique(ctx.architecture_decisions, seen, item)
    elif cat == "handoff":
        _add_unique(ctx.outstanding_work, seen, item)
    elif is_unverified:
        _add_unique(ctx.unverified_notes, seen, item)
    else:
        _add_unique(ctx.verified_facts, seen, item)


def _from_raw_dict(
    entry: dict[str, Any],
    *,
    default_category: str,
    prefix: str,
) -> CategorizedMemoryItem:
    source = entry.get("source") if isinstance(entry.get("source"), dict) else {}
    labels = source.get("labels") if isinstance(source.get("labels"), dict) else {}
    text = str(
        entry.get("text")
        or entry.get("statement")
        or entry.get("summary")
        or entry.get("what")
        or ""
    ).strip()
    raw_id = entry.get("id") or source.get("id") or f"{prefix}:{abs(hash(text)) % 100000}"
    title = str(entry.get("title") or source.get("title") or "")
    category = (
        default_category
        if default_category != "auto"
        else _infer_category(f"{title}\n{text}", labels)
    )
    return CategorizedMemoryItem(
        id=str(raw_id),
        title=title,
        content=text,
        category=category,
        source_id=str(source.get("id")) if source.get("id") else None,
        said_at=entry.get("said_at") or entry.get("at"),
        status=str(entry.get("status") or "current"),
        provenance=f"geniffy:{prefix}",
    )


def build_categorized_context(
    briefing: BriefingResult,
    search_res: SearchResult | None = None,
) -> CategorizedContext:
    """Organize Geniffy briefing and search data without inventing facts."""
    ctx = CategorizedContext()
    seen: set[str] = set()

    for attempt in briefing.attempts:
        line = str(
            attempt.get("line")
            or attempt.get("statement")
            or attempt.get("what")
            or attempt
        ).strip()
        if line:
            _add_unique(
                ctx.failed_attempts,
                seen,
                CategorizedMemoryItem(
                    id=f"attempt:{attempt.get('id', abs(hash(line)) % 100000)}",
                    title="Previous failed attempt",
                    content=line,
                    category=FindingCategory.FAILED_ATTEMPT.value,
                    provenance="geniffy:briefing.attempts",
                ),
            )

    for lesson in briefing.lessons:
        item = _from_raw_dict(lesson, default_category="auto", prefix="lesson")
        if item.content:
            _route_item(ctx, seen, item)

    for state in briefing.now:
        item = _from_raw_dict(state, default_category="handoff", prefix="now")
        if item.content:
            _add_unique(ctx.outstanding_work, seen, item)

    for due in briefing.due:
        item = _from_raw_dict(due, default_category="handoff", prefix="due")
        if item.content:
            _add_unique(ctx.outstanding_work, seen, item)

    for raw_mem in briefing.memories:
        item = _from_raw_dict(raw_mem, default_category="auto", prefix="memory")
        if item.content:
            _route_item(ctx, seen, item)

    if search_res is not None:
        for mem in search_res.memories:
            category = _infer_category(f"{mem.source_title or ''}\n{mem.text}")
            item = CategorizedMemoryItem(
                id=f"memory:{mem.id}",
                title=mem.source_title or "",
                content=mem.text,
                category=category,
                source_id=mem.source_id,
                said_at=mem.said_at,
                status=mem.status,
                provenance="geniffy:search.memories",
            )
            _route_item(ctx, seen, item)

        for saved in search_res.saved:
            item = _from_raw_dict(saved, default_category="auto", prefix="saved")
            if item.content:
                _route_item(ctx, seen, item, is_unverified=True)

        for lesson in search_res.lessons:
            item = _from_raw_dict(lesson, default_category="auto", prefix="search_lesson")
            if item.content:
                _route_item(ctx, seen, item)

        for intention in search_res.intentions:
            item = _from_raw_dict(intention, default_category="handoff", prefix="intention")
            if item.content:
                _add_unique(ctx.outstanding_work, seen, item)

    return ctx


def extract_outstanding_handoffs(search_res: SearchResult | None) -> list[CategorizedMemoryItem]:
    """Extract handoff entries from search results when present."""
    if search_res is None:
        return []
    handoffs: list[CategorizedMemoryItem] = []
    seen: set[str] = set()
    for mem in search_res.memories:
        if "HANDOFF" in mem.text.upper() or "HANDOFF" in (mem.source_title or "").upper():
            _add_unique(
                handoffs,
                seen,
                CategorizedMemoryItem(
                    id=f"memory:{mem.id}",
                    title=mem.source_title or "Session handoff",
                    content=mem.text,
                    category="handoff",
                    source_id=mem.source_id,
                    said_at=mem.said_at,
                    status=mem.status,
                    provenance="geniffy:search.memories",
                ),
            )
    for saved in search_res.saved:
        text = str(saved.get("text") or "")
        source = saved.get("source") if isinstance(saved.get("source"), dict) else {}
        title = str(source.get("title") or "")
        if "HANDOFF" in text.upper() or "HANDOFF" in title.upper():
            _add_unique(
                handoffs,
                seen,
                CategorizedMemoryItem(
                    id=str(source.get("id") or f"saved:{abs(hash(text)) % 100000}"),
                    title=title or "Session handoff",
                    content=text,
                    category="handoff",
                    source_id=str(source.get("id")) if source.get("id") else None,
                    status="saved",
                    provenance="geniffy:search.saved",
                ),
            )
    return handoffs
