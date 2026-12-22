from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.db import get_db
from app.models import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserProfile
from app.services import auth as service

router = APIRouter(prefix="/auth", responses={503: {"description": "Authentication or database unavailable"}})


@router.post(
    "/register",
    status_code=201,
    response_model=UserProfile,
    summary="Регистрация пользователя",
    responses={409: {"description": "Email already registered"}},
)
def register(data: RegisterRequest, request: Request, session: Session = Depends(get_db)) -> User:
    user = service.register(session, data)
    request.state.user_id = user.id
    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Вход по email и паролю",
    responses={401: {"description": "Invalid credentials"}},
)
def login(
    data: LoginRequest, request: Request, response: Response, session: Session = Depends(get_db)
) -> TokenResponse:
    user = service.authenticate(session, data)
    token = TokenResponse(access_token=create_access_token(user.id))
    request.state.user_id = user.id
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return token
