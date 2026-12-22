from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_admin
from app.db import get_db
from app.models import User
from app.schemas.user import UserProfile
from app.services.users import list_users

router = APIRouter(prefix="/users", responses={503: {"description": "Database unavailable"}})


@router.get(
    "",
    response_model=list[UserProfile],
    summary="Список пользователей для администратора",
    dependencies=[Depends(require_admin)],
    responses={401: {"description": "Authentication required"}, 403: {"description": "Access denied"}},
)
def read_users(session: Session = Depends(get_db)) -> list[User]:
    return list_users(session)

@router.get(
    "/me",
    response_model=UserProfile,
    summary="Текущий пользователь",
    responses={401: {"description": "Invalid credentials or token"}},
)
def read_me(user: User = Depends(get_current_user)) -> User:
    return user
