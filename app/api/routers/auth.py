from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserProfile
from app.services import auth as service

router = APIRouter(responses={503: {"description": "Authentication or database unavailable"}})


@router.post(
    "/register",
    status_code=201,
    response_model=UserProfile,
    summary="Регистрация пользователя",
    responses={409: {"description": "Email already registered"}},
)
def register(data: RegisterRequest, session: Session = Depends(get_db)) -> User:
    return service.register(session, data)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Вход по email и паролю",
    responses={401: {"description": "Invalid credentials"}},
)
def login(
    data: LoginRequest, response: Response, session: Session = Depends(get_db)
) -> TokenResponse:
    token = service.login(session, data)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return token
