from http import HTTPStatus

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

# Only messages controlled by the application are returned verbatim.
SAFE_MESSAGES = {
    "Invalid credentials or token",
    "Доступ запрещён",
    "Ticket not found",
    "User not found",
    "Недопустимый переход",
    "Email already registered",
    "Database unavailable",
    "Database operation failed",
    "Authentication unavailable",
}


async def http_error(request: Request, error: HTTPException) -> JSONResponse:
    detail = error.detail
    if not isinstance(detail, str) or detail not in SAFE_MESSAGES:
        detail = HTTPStatus(error.status_code).phrase
    return JSONResponse(
        status_code=error.status_code,
        content={"detail": detail},
        headers=error.headers,
    )


async def validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
    details = []
    for item in error.errors():
        location = list(item["loc"])
        if item["type"] == "extra_forbidden":
            location = location[:-1]
        details.append({"type": item["type"], "loc": location, "msg": item["msg"]})
    return JSONResponse(status_code=422, content={"detail": details})
