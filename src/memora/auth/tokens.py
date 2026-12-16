"""Signed JWT access token creation and verification using PyJWT."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import jwt
from pydantic import BaseModel

from memora.core.exceptions import GeniffyAuthError


class TokenClaims(BaseModel):
    """Decoded claims from a verified Memora access token."""

    user_id: uuid.UUID
    email: str
    exp: datetime


def create_access_token(
    *,
    user_id: uuid.UUID,
    email: str,
    secret: str,
    ttl_minutes: int = 120,
) -> str:
    """Create a signed HS256 JWT access token."""
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "email": email,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=ttl_minutes)).timestamp()),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def decode_access_token(token: str, *, secret: str) -> TokenClaims:
    """Decode and validate a signed HS256 JWT access token."""
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"])
        sub = payload.get("sub")
        email = payload.get("email")
        exp_ts = payload.get("exp")
        if not sub or not email or not exp_ts:
            raise GeniffyAuthError("Invalid access token claims.", status_code=401)
        return TokenClaims(
            user_id=uuid.UUID(str(sub)),
            email=str(email),
            exp=datetime.fromtimestamp(int(exp_ts), tz=UTC),
        )
    except jwt.ExpiredSignatureError as exc:
        raise GeniffyAuthError("Access token has expired.", status_code=401) from exc
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise GeniffyAuthError("Invalid access token.", status_code=401) from exc
