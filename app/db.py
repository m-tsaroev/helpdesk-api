import logging
from collections.abc import Iterator

from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import (
    ArgumentError,
    DBAPIError,
    DisconnectionError,
    InterfaceError,
    OperationalError,
    SQLAlchemyError,
)
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    pass


def database_url(value: str) -> URL:
    url = make_url(value)
    if url.drivername not in {"postgresql", "postgresql+psycopg"}:
        raise ValueError("A PostgreSQL URL is required")
    return url.set(drivername="postgresql+psycopg")


def make_engine(value: str):
    return create_engine(
        database_url(value),
        poolclass=NullPool,
        connect_args={"connect_timeout": 3, "options": "-c timezone=UTC"},
    )


try:
    engine = make_engine(settings.database_url) if settings.database_url else None
except (ArgumentError, ValueError):
    logger.warning("DATABASE_URL is invalid")
    engine = None

SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    if engine is None:
        logger.warning("Database is not configured")
        raise HTTPException(status_code=503, detail="Database unavailable")

    try:
        with SessionLocal() as session:
            try:
                yield session
            except Exception:
                session.rollback()
                raise
    except (OperationalError, InterfaceError, DisconnectionError):
        logger.warning("Database unavailable")
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    except DBAPIError as error:
        if error.connection_invalidated:
            logger.warning("Database unavailable")
            raise HTTPException(status_code=503, detail="Database unavailable") from None
        logger.error("Database operation failed")
        raise HTTPException(status_code=500, detail="Database operation failed") from None
    except SQLAlchemyError:
        logger.error("Database operation failed")
        raise HTTPException(status_code=500, detail="Database operation failed") from None


def check_database(session: Session) -> None:
    session.execute(select(1))
