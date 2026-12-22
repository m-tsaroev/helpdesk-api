import getpass
import os
import secrets
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine, URL, make_url
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

ROOT = Path(__file__).resolve().parents[1]


@dataclass
class TestDatabase:
    name: str
    admin_url: URL
    admin_engine: Engine
    app_engine: Engine


@dataclass(repr=True)
class Account:
    id: int
    email: str
    password: str = field(repr=False)
    headers: dict[str, str] = field(repr=False)


def maintenance_url() -> URL:
    value = os.getenv("TEST_DATABASE_ADMIN_URL")
    if value:
        url = make_url(value)
    else:
        socket = ROOT / ".postgres" / "socket"
        url = URL.create(
            "postgresql+psycopg",
            username=getpass.getuser(),
            database="postgres",
            query={"host": str(socket), "port": "55432"},
        )
    if url.drivername not in {"postgresql", "postgresql+psycopg"} or url.database != "postgres":
        pytest.fail("TEST_DATABASE_ADMIN_URL must point to the PostgreSQL maintenance database postgres")
    return url.set(drivername="postgresql+psycopg")


@pytest.fixture(scope="session")
def database():
    """Create a unique disposable PostgreSQL database and apply actual migrations."""
    url = maintenance_url()
    name = "helpdesk_test_" + uuid4().hex
    test_url = url.set(database=name)
    maintenance = create_engine(
        url, isolation_level="AUTOCOMMIT", poolclass=NullPool,
        connect_args={"connect_timeout": 3},
    )
    admin_engine = None
    app_engine = None
    created = False
    try:
        # The identifier is generated here and never taken from the working DATABASE_URL.
        with maintenance.connect() as connection:
            if connection.scalar(text("SELECT current_database()")) != "postgres":
                raise RuntimeError("The test administrator connection must use postgres")
            connection.exec_driver_sql(f'CREATE DATABASE "{name}"')
            created = True

        admin_engine = create_engine(test_url, poolclass=NullPool)
        with admin_engine.connect() as connection:
            if connection.scalar(text("SELECT current_database()")) != name:
                raise RuntimeError("Refusing to migrate a database other than the generated test database")

        env = os.environ.copy()
        env["DATABASE_URL"] = test_url.render_as_string(hide_password=False)
        env["MIGRATION_DATABASE_URL"] = env["DATABASE_URL"]
        env["SECRET_KEY"] = ""
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=ROOT, env=env, check=True,
        )

        with admin_engine.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
            if connection.scalar(text("SELECT current_database()")) != name:
                raise RuntimeError("Refusing to change grants outside the test database")
            connection.exec_driver_sql((ROOT / "sql" / "grants.sql").read_text())

        app_engine = create_engine(
            test_url, poolclass=NullPool, connect_args={"options": "-c timezone=UTC"},
        )

        @event.listens_for(app_engine, "connect")
        def set_application_role(dbapi_connection, _):
            # Connect as the test administrator, then use the same limited role as the API.
            old_autocommit = dbapi_connection.autocommit
            dbapi_connection.autocommit = True
            try:
                with dbapi_connection.cursor() as cursor:
                    cursor.execute("SET ROLE helpdesk_app")
            finally:
                dbapi_connection.autocommit = old_autocommit

        with app_engine.connect() as connection:
            assert connection.execute(text("SELECT current_database(), current_user")).one() == (
                name, "helpdesk_app"
            )
        yield TestDatabase(name, test_url, admin_engine, app_engine)
    finally:
        if app_engine is not None:
            app_engine.dispose()
        if admin_engine is not None:
            admin_engine.dispose()
        try:
            if created:
                with maintenance.connect() as connection:
                    connection.exec_driver_sql(f'DROP DATABASE "{name}"')
        finally:
            maintenance.dispose()


@pytest.fixture(scope="session")
def auth_secret():
    return SecretStr(secrets.token_hex(32))


@pytest.fixture(scope="session")
def test_logs(tmp_path_factory):
    return tmp_path_factory.mktemp("helpdesk-test-logs")


@pytest.fixture(scope="session")
def application(database, auth_secret, test_logs):
    # Import the app only after replacing all working configuration values.
    if "app.main" in sys.modules or "app.core.config" in sys.modules:
        pytest.fail("Import the application through the application or client fixture")

    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("DATABASE_URL", database.admin_url.render_as_string(hide_password=False))
        patch.setenv("SECRET_KEY", auth_secret.get_secret_value())
        patch.setenv("LOG_DIR", str(test_logs))
        patch.setenv("DEBUG", "false")
        from app.main import app
        from app import db
        from app.core.logging import request_logger, event_logger

        # Use the real get_db dependency, but bind it to the isolated, restricted engine.
        initial_engine = db.engine
        assert initial_engine is not None and initial_engine.url.database == database.name
        patch.setattr(db, "engine", database.app_engine)
        patch.setattr(
            db, "SessionLocal", sessionmaker(bind=database.app_engine, expire_on_commit=False)
        )
        try:
            yield app
        finally:
            initial_engine.dispose()
            for logger in (request_logger, event_logger):
                for handler in list(logger.handlers):
                    logger.removeHandler(handler)
                    handler.close()


def clear_test_data(database: TestDatabase) -> None:
    with database.admin_engine.begin() as connection:
        if connection.scalar(text("SELECT current_database()")) != database.name:
            raise RuntimeError("Refusing to clear data outside the generated test database")
        connection.exec_driver_sql("TRUNCATE TABLE comments, tickets, users RESTART IDENTITY")


@pytest.fixture
def client(application, database):
    """Each test gets empty tables and an independent TestClient."""
    clear_test_data(database)
    try:
        with TestClient(application) as test_client:
            yield test_client
    finally:
        clear_test_data(database)


@pytest.fixture
def user_factory(client, database):
    def create_user(*, role="user", email=None):
        email = email or f"student-{uuid4().hex}@example.test"
        password = secrets.token_urlsafe(24)
        response = client.post("/auth/register", json={"email": email, "password": password})
        assert response.status_code == 201
        profile = response.json()
        assert profile["role"] == "user"

        if role == "admin":
            with database.admin_engine.begin() as connection:
                connection.execute(
                    text("UPDATE users SET role='admin' WHERE id=:id"), {"id": profile["id"]}
                )

        response = client.post("/auth/login", json={"email": email, "password": password})
        assert response.status_code == 200
        headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
        return Account(profile["id"], email, password, headers)

    return create_user


@pytest.fixture
def user(user_factory):
    return user_factory()


@pytest.fixture
def admin_user(user_factory):
    return user_factory(role="admin")


@pytest.fixture
def ticket_factory(client):
    def create_ticket(account, *, title="Не работает принтер", description="Требуется проверка подключения."):
        response = client.post(
            "/tickets", headers=account.headers,
            json={"title": title, "description": description},
        )
        assert response.status_code == 201
        ticket = response.json()
        assert ticket["owner_id"] == account.id
        return ticket

    return create_ticket
