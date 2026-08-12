from dataclasses import dataclass
from functools import lru_cache

import firebase_admin
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin import auth as firebase_auth
from firebase_admin import credentials

from app.core.config import get_settings

_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class FirebaseIdentity:
    """The identity FastAPI can trust once a Firebase ID token has been verified.

    Never construct this from client-supplied fields (e.g. a body's user_id) —
    it must only ever come out of verify_id_token.
    """

    uid: str
    email: str | None
    display_name: str | None
    email_verified: bool


@lru_cache
def _firebase_app() -> firebase_admin.App:
    settings = get_settings()
    if settings.firebase_credentials_path:
        cred = credentials.Certificate(settings.firebase_credentials_path)
    else:
        # Application Default Credentials — the recommended path. Requires
        # GOOGLE_APPLICATION_CREDENTIALS or workload identity to be configured
        # in the deployment environment; no key file lives in the repo.
        cred = credentials.ApplicationDefault()

    options = {"projectId": settings.firebase_project_id} if settings.firebase_project_id else None
    return firebase_admin.initialize_app(cred, options)


async def get_current_identity(
    credentials_header: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> FirebaseIdentity:
    if credentials_header is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    app = _firebase_app()

    try:
        decoded = firebase_auth.verify_id_token(credentials_header.credentials, app=app)
    except Exception as exc:  # firebase_admin raises several distinct error types
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    return FirebaseIdentity(
        uid=decoded["uid"],
        email=decoded.get("email"),
        display_name=decoded.get("name"),
        email_verified=bool(decoded.get("email_verified", False)),
    )
