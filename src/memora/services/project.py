"""Project and member metadata services."""

from __future__ import annotations

import re
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from memora.config.settings import validate_geniffy_space_name
from memora.db.models import KeySetupStatus, MemberRole, Project, ProjectMember, User
from memora.services.audit import record_audit_event

_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,118}[a-z0-9]$")


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if len(slug) < 3:
        slug = f"proj-{slug or 'memora'}"
    return slug[:120]


def build_scoped_key_instructions(project: Project, teammate_identity: str) -> dict[str, str]:
    """Return explicit manual/API instructions for provisioning a Geniffy space-scoped key."""
    return {
        "geniffy_space": project.geniffy_space_name,
        "dashboard_url": "https://geniffy.com/app/keys",
        "skills_review_url": "https://geniffy.com/app/skills/review",
        "api_example": (
            "curl -sS https://api.geniffy.com/v1/keys "
            '-H "Authorization: Bearer $ADMIN_GENIFFY_API_KEY" '
            '-H "Content-Type: application/json" '
            f'-d \'{{"space": "{project.geniffy_space_name}", "name": "{teammate_identity}"}}\''
        ),
        "note": (
            "Memora never generates or stores plaintext Geniffy teammate keys. "
            "Create a space-scoped key in Geniffy and set GENIFFY_API_KEY in the teammate's env."
        ),
    }


def create_project(
    db: Session,
    *,
    owner: User,
    name: str,
    slug: str | None = None,
    description: str = "",
    repository_url: str | None = None,
    default_branch: str = "main",
    stack: str = "",
    geniffy_space_name: str | None = None,
) -> Project:
    """Create a project mapped 1:1 to a validated Geniffy space."""
    resolved_slug = slug.strip().lower() if slug else _slugify(name)
    if not _SLUG_RE.match(resolved_slug):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="slug must be 3-120 lowercase alphanumeric, '-', or '_' characters.",
        )

    raw_space = (
        geniffy_space_name.strip()
        if geniffy_space_name
        else f"team_{resolved_slug.replace('-', '_')}"
    )
    try:
        validated_space = validate_geniffy_space_name(raw_space)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    project = Project(
        owner_id=owner.id,
        name=name.strip(),
        slug=resolved_slug,
        description=description.strip(),
        repository_url=repository_url.strip() if repository_url else None,
        default_branch=default_branch.strip() or "main",
        stack=stack.strip(),
        geniffy_space_name=validated_space,
    )
    db.add(project)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A project with this slug or Geniffy space already exists.",
        ) from exc

    owner_member = ProjectMember(
        project_id=project.id,
        user_id=owner.id,
        teammate_identity=owner.email.lower(),
        role=MemberRole.OWNER.value,
        key_setup_status=KeySetupStatus.PENDING.value,
    )
    db.add(owner_member)
    record_audit_event(
        db,
        project_id=project.id,
        actor_label=owner.email,
        event_type="project.created",
        metadata={"slug": project.slug, "geniffy_space_name": project.geniffy_space_name},
    )
    db.commit()
    db.refresh(project)
    return project


def list_projects_for_user(
    db: Session,
    *,
    user: User,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Project], int]:
    """List projects owned by or shared with the authenticated user."""
    member_project_ids = select(ProjectMember.project_id).where(
        or_(
            ProjectMember.user_id == user.id,
            ProjectMember.teammate_identity == user.email.lower(),
        )
    )
    access_filter = or_(Project.owner_id == user.id, Project.id.in_(member_project_ids))

    total = db.scalar(select(func.count()).select_from(Project).where(access_filter)) or 0
    rows = list(
        db.scalars(
            select(Project)
            .where(access_filter)
            .order_by(Project.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, int(total)


def update_project(
    db: Session,
    *,
    project: Project,
    actor: User,
    name: str | None = None,
    description: str | None = None,
    repository_url: str | None = None,
    default_branch: str | None = None,
    stack: str | None = None,
) -> Project:
    """Update mutable project metadata (never exposes or replaces secrets)."""
    if name is not None:
        project.name = name.strip()
    if description is not None:
        project.description = description.strip()
    if repository_url is not None:
        project.repository_url = repository_url.strip() or None
    if default_branch is not None:
        project.default_branch = default_branch.strip() or project.default_branch
    if stack is not None:
        project.stack = stack.strip()

    record_audit_event(
        db,
        project_id=project.id,
        actor_label=actor.email,
        event_type="project.updated",
        metadata={"slug": project.slug},
    )
    db.commit()
    db.refresh(project)
    return project


def add_project_member(
    db: Session,
    *,
    project: Project,
    actor: User,
    teammate_identity: str,
    role: MemberRole = MemberRole.MEMBER,
    key_setup_status: KeySetupStatus = KeySetupStatus.PENDING,
    user_id: uuid.UUID | None = None,
) -> ProjectMember:
    """Add or link a project member record without generating fake Geniffy keys."""
    normalized_identity = teammate_identity.strip().lower()
    linked_user_id = user_id
    if linked_user_id is None and "@" in normalized_identity:
        matched_user = db.scalars(select(User).where(User.email == normalized_identity)).first()
        if matched_user is not None:
            linked_user_id = matched_user.id

    member = ProjectMember(
        project_id=project.id,
        user_id=linked_user_id,
        teammate_identity=normalized_identity,
        role=role.value,
        key_setup_status=key_setup_status.value,
    )
    db.add(member)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Member already exists in this project.",
        ) from exc

    record_audit_event(
        db,
        project_id=project.id,
        actor_label=actor.email,
        event_type="project.member_added",
        metadata={"teammate_identity": normalized_identity, "role": role.value},
    )
    db.commit()
    db.refresh(member)
    return member


def list_project_members(
    db: Session,
    *,
    project_id: uuid.UUID,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[ProjectMember], int]:
    """List project members with pagination."""
    total = (
        db.scalar(
            select(func.count())
            .select_from(ProjectMember)
            .where(ProjectMember.project_id == project_id)
        )
        or 0
    )
    rows = list(
        db.scalars(
            select(ProjectMember)
            .where(ProjectMember.project_id == project_id)
            .order_by(ProjectMember.created_at.asc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, int(total)


def update_project_member(
    db: Session,
    *,
    project: Project,
    member: ProjectMember,
    actor: User,
    role: MemberRole | None = None,
    key_setup_status: KeySetupStatus | None = None,
) -> ProjectMember:
    """Update a project member's role or Geniffy key setup status."""
    if role is not None:
        member.role = role.value
    if key_setup_status is not None:
        member.key_setup_status = key_setup_status.value

    record_audit_event(
        db,
        project_id=project.id,
        actor_label=actor.email,
        event_type="project.member_updated",
        metadata={
            "member_id": str(member.id),
            "role": member.role,
            "key_setup_status": member.key_setup_status,
        },
    )
    db.commit()
    db.refresh(member)
    return member
