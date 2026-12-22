from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, undefer

from app.core.security import create_access_token, credentials_error, hash_password, verify_password
from app.models import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse


def register(session: Session, data: RegisterRequest) -> User:
    if session.scalar(select(User.id).where(User.email == data.email)) is not None:
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        email=data.email,
        display_name=data.display_name or data.email.split("@", 1)[0][:120],
        password_hash=hash_password(data.password.get_secret_value()),
    )
    session.add(user)
    try:
        session.flush()
        session.refresh(user)
        session.commit()
    except IntegrityError as error:
        session.rollback()
        # The unique constraint also handles concurrent registrations.
        if getattr(error.orig, "sqlstate", None) == "23505":
            raise HTTPException(status_code=409, detail="Email already registered") from None
        raise
    return user


def login(session: Session, data: LoginRequest) -> TokenResponse:
    user = session.scalar(
        select(User).where(User.email == data.email).options(undefer(User.password_hash))
    )
    stored_hash = user.password_hash if user is not None else None
    valid = verify_password(data.password.get_secret_value(), stored_hash)
    if not valid or user is None or not user.is_active:
        raise credentials_error()
    return TokenResponse(access_token=create_access_token(user.id))
