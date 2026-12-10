"""Bearer-token authentication for mutating endpoints.

Tokens are issued per caller (CI pipeline, ChatOps bot, team) and only
their SHA-256 digests are configured, so the deployed config never holds
usable secrets. The resolved principal is recorded on every deployment.
"""

import hashlib
import hmac
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import Settings

_bearer = HTTPBearer(auto_error=False)

ANONYMOUS = "anonymous"


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _settings(request: Request) -> Settings:
    return request.app.state.settings


def require_principal(
    settings: Annotated[Settings, Depends(_settings)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> str:
    """Return the authenticated caller name, or raise 401."""
    if not settings.auth_enabled:
        return ANONYMOUS

    if credentials is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "missing bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    digest = hash_token(credentials.credentials)
    for principal, expected in settings.api_token_hashes.items():
        if hmac.compare_digest(digest, expected):
            return principal

    raise HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        "invalid bearer token",
        headers={"WWW-Authenticate": "Bearer"},
    )


Principal = Annotated[str, Depends(require_principal)]
