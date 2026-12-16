"""FastAPI authentication and project-level authorization dependencies."""

from __future__ import annotations

import uuid
from collections.abc import Generator
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from memora.config.settings import BackendSettings
from memora.core.exceptions import GeniffyAuthError
from memora.db.models import MemberRole, Project, ProjectMember, User
from memora.db.models import Session as SessionModel
from memora.db.session import session_scope

from .tokens import decode_access_token

_BEARER_SCHEME = HTTPBearer(auto_error=False)


def get_backend_settings(request: Request) -> BackendSettings:
    """Return BackendSettings attached to FastAPI app state."""
    return request.app.state.settings


def get_db(request: Request) -> Generator[Session, None, None]:
    """Provide a request-scoped SQLAlchemy database session."""
    yield from session_scope(request.app.state.session_factory)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_BEARER_SCHEME)],
    settings: Annotated[BackendSettings, Depends(get_backend_settings)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Authenticate caller via Bearer JWT and return active User row."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        claims = decode_access_token(
            credentials.credentials,
            secret=settings.require_auth_secret(),
        )
    except GeniffyAuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=exc.message,
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = db.get(User, claims.user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or does not exist.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def resolve_project_membership(
    project: Project,
    user: User,
    db: Session,
) -> str | None:
    """Return user's effective role ('owner' or 'member') in project, or None if unauthorized."""
    if project.owner_id == user.id:
        return MemberRole.OWNER.value
    stmt = select(ProjectMember).where(
        ProjectMember.project_id == project.id,
        (ProjectMember.user_id == user.id)
        | (ProjectMember.teammate_identity == user.email.lower()),
    )
    member = db.scalars(stmt).first()
    if member is None:
        return None
    return member.role


def require_project_access(
    project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> tuple[Project, str]:
    """Ensure project exists and caller is owner or member."""
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    role = resolve_project_membership(project, current_user, db)
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this project.",
        )
    return project, role


def require_project_owner(
    project_access: Annotated[tuple[Project, str], Depends(require_project_access)],
) -> Project:
    """Ensure caller holds the project owner role."""
    project, role = project_access
    if role != MemberRole.OWNER.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Project owner permission required.",
        )
    return project


def require_session_access(
    session_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> tuple[SessionModel, Project, str]:
    """Ensure session exists and caller is authorized for its parent project."""
    sess = db.get(SessionModel, session_id)
    if sess is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
    project = db.get(Project, sess.project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    role = resolve_project_membership(project, current_user, db)
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this session's project.",
        )
    return sess, project, role
