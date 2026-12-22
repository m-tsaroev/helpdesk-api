from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User
from app.schemas.user import UserRead
from app.services.users import list_users

router = APIRouter(responses={503: {"description": "Database unavailable"}})


@router.get("", response_model=list[UserRead], summary="Список пользователей")
def read_users(session: Session = Depends(get_db)) -> list[User]:
    return list_users(session)
