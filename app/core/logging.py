import json
import logging
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path

from fastapi import Request
from fastapi.responses import JSONResponse

request_logger = logging.getLogger("helpdesk.requests")
event_logger = logging.getLogger("helpdesk.ticket_events")


def configure_logging(log_dir: str) -> None:
    directory = Path(log_dir)
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    for logger, filename in [
        (request_logger, "requests.log"),
        (event_logger, "ticket_events.log"),
    ]:
        logger.setLevel(logging.INFO)
        logger.propagate = False
        if not logger.handlers:
            handler = RotatingFileHandler(
                directory / filename, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
            )
            handler.setFormatter(logging.Formatter("%(message)s"))
            logger.addHandler(handler)
    # Uvicorn's ordinary access log includes the raw query string.
    logging.getLogger("uvicorn.access").disabled = True


def write_record(logger: logging.Logger, **fields) -> None:
    record = {"time": datetime.now(timezone.utc).isoformat(), **fields}
    logger.info(json.dumps(record, ensure_ascii=False))


async def log_request(request: Request, call_next):
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    except Exception:
        # Keep unexpected exception text and request contents out of logs and responses.
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})
    finally:
        route = request.scope.get("route")
        path = getattr(route, "path", None)
        if path is None:
            # Built-in documentation routes do not set an APIRoute in the scope.
            path = request.scope["path"] if request.scope["path"] in {
                "/docs", "/openapi.json", "/redoc", "/docs/oauth2-redirect"
            } else "<unmatched>"
        methods = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}
        write_record(
            request_logger,
            method=request.method if request.method in methods else "<other>",
            route=path,
            status=status,
            user_id=getattr(request.state, "user_id", None),
        )


def log_ticket_created(ticket_id: int) -> None:
    write_record(event_logger, event="ticket_created", ticket_id=ticket_id)
