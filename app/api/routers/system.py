from fastapi import APIRouter

from app.core.config import settings

router = APIRouter(prefix="/system")


@router.get("/version", summary="Версия API", description="Возвращает текущую версию приложения.")
def get_version() -> dict[str, str]:
    return {"version": settings.version}
