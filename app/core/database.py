import logging
from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from fastapi import HTTPException
from psycopg.rows import DictRow, dict_row

from app.core.config import settings

logger = logging.getLogger(__name__)


@contextmanager
def get_connection() -> Iterator[psycopg.Connection[DictRow]]:
    if not settings.database_url:
        logger.warning("DATABASE_URL is not configured")
        raise HTTPException(status_code=503, detail="Database unavailable")

    try:
        connection = psycopg.connect(
            settings.database_url,
            connect_timeout=3,
            row_factory=dict_row,
            options="-c timezone=UTC",
        )
    except psycopg.Error:
        logger.warning("Database unavailable")
        raise HTTPException(status_code=503, detail="Database unavailable") from None

    try:
        with connection:
            yield connection
    except (psycopg.OperationalError, psycopg.InterfaceError):
        logger.warning("Database unavailable")
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    except psycopg.Error:
        logger.error("Database operation failed")
        raise HTTPException(status_code=500, detail="Database operation failed") from None


def check_database() -> None:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
