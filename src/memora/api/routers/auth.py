"""Local MVP authentication endpoints (register, login, current user)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from memora.api.dependencies import get_backend_settings, get_current_user, get_db
from memora.auth.password import hash_password, verify_password
from memora.auth.tokens import create_access_token
from memora.config.settings import BackendSettings
from memora.db.models import User
from memora.schemas.auth import (
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: UserRegisterRequest,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[BackendSettings, Depends(get_backend_settings)],
) -> TokenResponse:
    """Register a new local Memora user and issue a bearer token."""
    normalized_email = str(payload.email).strip().lower()
    user = User(
        email=normalized_email,
        display_name=payload.display_name.strip(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc
    db.refresh(user)

    token = create_access_token(
        user_id=user.id,
        email=user.email,
        secret=settings.require_auth_secret(),
        ttl_minutes=settings.memora_access_token_ttl_minutes,
    )
    return TokenResponse(
        access_token=token,
        expires_in_seconds=settings.memora_access_token_ttl_minutes * 60,
        user=UserResponse.model_validate(user),
    )


@router.post("/login", response_model=TokenResponse)
def login(
    payload: UserLoginRequest,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[BackendSettings, Depends(get_backend_settings)],
) -> TokenResponse:
    """Authenticate with email and password and issue a signed JWT."""
    normalized_email = str(payload.email).strip().lower()
    user = db.scalars(select(User).where(User.email == normalized_email)).first()
    if (
        user is None
        or not user.is_active
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(
        user_id=user.id,
        email=user.email,
        secret=settings.require_auth_secret(),
        ttl_minutes=settings.memora_access_token_ttl_minutes,
    )
    return TokenResponse(
        access_token=token,
        expires_in_seconds=settings.memora_access_token_ttl_minutes * 60,
        user=UserResponse.model_validate(user),
    )


@router.get("/me", response_model=UserResponse)
def me(current_user: Annotated[User, Depends(get_current_user)]) -> UserResponse:
    """Return the authenticated caller's profile."""
    return UserResponse.model_validate(current_user)
