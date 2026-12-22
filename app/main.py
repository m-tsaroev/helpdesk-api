import logging

from fastapi import FastAPI

from app.api.routers import general, system, tickets, users
from app.core.config import settings

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

app = FastAPI(title=settings.app_name, version=settings.version, debug=settings.debug)
app.include_router(general.router)
app.include_router(tickets.router, prefix="/tickets", tags=["tickets"])
app.include_router(system.router, prefix="/system", tags=["system"])
app.include_router(users.router, prefix="/users", tags=["users"])
