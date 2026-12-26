"""Optional OAuth 2.1 JWKS token verifier for hosted `oryo mcp --http` (Clerk / OAuth)."""

from __future__ import annotations

import asyncio
from typing import Any

import jwt
from jwt import PyJWKClient
from mcp.server.auth.provider import AccessToken, TokenVerifier


class JwksTokenVerifier(TokenVerifier):
    """Verify RS256/ES256 OAuth 2.1 Bearer JWTs against an issuer's JWKS endpoint."""

    def __init__(
        self,
        issuer_url: str,
        *,
        jwks_url: str | None = None,
        audience: str | None = None,
    ) -> None:
        clean_issuer = issuer_url.strip().rstrip("/")
        self._issuer_url = clean_issuer
        self._jwks_url = (jwks_url or f"{clean_issuer}/.well-known/jwks.json").strip()
        self._audience = audience.strip() if audience else None
        self._jwk_client = PyJWKClient(self._jwks_url, cache_keys=True)

    def _verify_sync(self, token: str) -> AccessToken | None:
        try:
            signing_key = self._jwk_client.get_signing_key_from_jwt(token)
            options: dict[str, Any] = {
                "verify_signature": True,
                "verify_exp": True,
                "verify_iss": True,
                "verify_aud": self._audience is not None,
            }
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256", "RS384", "RS512", "ES256", "ES384"],
                issuer=self._issuer_url,
                audience=self._audience,
                options=options,
            )
        except Exception:
            return None

        raw_scopes = claims.get("scope") or ""
        if isinstance(raw_scopes, str):
            scopes = [s for s in raw_scopes.split() if s]
        elif isinstance(raw_scopes, list):
            scopes = [str(s) for s in raw_scopes]
        else:
            scopes = []

        exp = claims.get("exp")
        sub = claims.get("sub")
        client_id = str(claims.get("azp") or claims.get("client_id") or sub or "unknown")
        return AccessToken(
            token=token,
            client_id=client_id,
            scopes=scopes,
            expires_at=int(exp) if isinstance(exp, (int, float)) else None,
            subject=str(sub) if sub else None,
            claims=dict(claims),
        )

    async def verify_token(self, token: str) -> AccessToken | None:
        return await asyncio.to_thread(self._verify_sync, token)
