import logging

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException

from app.api.routers import auth, general, system, tickets, users
from app.core.config import settings
from app.core.errors import http_error, validation_error
from app.core.logging import configure_logging, log_request

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
configure_logging(settings.log_dir)

app = FastAPI(title=settings.app_name, version=settings.version, debug=settings.debug)
app.middleware("http")(log_request)
app.add_exception_handler(HTTPException, http_error)
app.add_exception_handler(RequestValidationError, validation_error)
app.include_router(general.router)
app.include_router(tickets.router, tags=["tickets"])
app.include_router(system.router, tags=["system"])
app.include_router(users.router, tags=["users"])
app.include_router(auth.router, tags=["auth"])
