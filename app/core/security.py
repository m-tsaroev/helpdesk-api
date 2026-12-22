from datetime import datetime, timedelta, timezone
from secrets import token_urlsafe

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from pwdlib.exceptions import HashVerificationError, UnknownHashError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db import get_db
from app.models import User

ALGORITHM = "HS256"
ISSUER = "helpdesk-api"
ACCESS_TOKEN_MINUTES = 15

password_hasher = PasswordHash.recommended()
dummy_password_hash = password_hasher.hash(token_urlsafe(32))
bearer = HTTPBearer(bearerFormat="JWT", auto_error=False)


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, stored_hash: str | None) -> bool:
    # Do comparable hashing work even when no stored credential exists.
    try:
        valid = password_hasher.verify(password, stored_hash or dummy_password_hash)
    except (HashVerificationError, UnknownHashError):
        return False
    return stored_hash is not None and valid


def get_secret_key() -> str:
    if not settings.secret_key or len(settings.secret_key.encode()) < 32:
        raise HTTPException(status_code=503, detail="Authentication unavailable")
    return settings.secret_key


def credentials_error() -> HTTPException:
    return HTTPException(
        status_code=401,
        detail="Invalid credentials or token",
        headers={"WWW-Authenticate": "Bearer"},
    )


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    claims = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_MINUTES),
        "iss": ISSUER,
    }
    return jwt.encode(claims, get_secret_key(), algorithm=ALGORITHM)


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    session: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise credentials_error()
    secret_key = get_secret_key()
    try:
        claims = jwt.decode(
            credentials.credentials,
            secret_key,
            algorithms=[ALGORITHM],
            issuer=ISSUER,
            options={"require": ["sub", "iat", "exp", "iss"]},
        )
        subject = claims["sub"]
        if not subject.isascii() or not subject.isdecimal() or len(subject) > 10:
            raise ValueError("Invalid subject")
        user_id = int(subject)
        if not 1 <= user_id <= 2147483647:
            raise ValueError("Invalid subject")
    except (jwt.InvalidTokenError, ValueError, TypeError, AttributeError, OverflowError):
        raise credentials_error() from None

    user = session.get(User, user_id)
    if user is None or not user.is_active:
        raise credentials_error()
    request.state.user_id = user.id
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    return user
