from datetime import datetime

from fastapi import APIRouter

from app.core.config import settings
from app.core.database import check_database

router = APIRouter()


@router.get("/", summary="Название проекта", description="Возвращает название Helpdesk API.")
def root() -> dict[str, str]:
    return {"message": settings.app_name}


@router.get("/health", summary="Состояние сервера", description="Проверяет доступность приложения.")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get(
    "/health/db",
    summary="Состояние базы данных",
    description="Проверяет доступность PostgreSQL с помощью SELECT 1.",
    responses={503: {"description": "Database unavailable"}},
)
def database_health() -> dict[str, str]:
    check_database()
    return {"status": "ok"}


@router.get("/info", summary="Информация о проекте", description="Возвращает версию и описание API.")
def info() -> dict[str, str]:
    return {
        "version": settings.version,
        "description": "Система обработки заявок технической поддержки",
    }


@router.get("/time", summary="Время сервера", description="Возвращает локальное время в формате ISO 8601.")
def server_time() -> dict[str, str]:
    return {"time": datetime.now().astimezone().isoformat()}
