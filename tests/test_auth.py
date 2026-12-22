from datetime import datetime, timedelta, timezone
from secrets import token_hex

import jwt
import pytest
from pwdlib import PasswordHash
from sqlalchemy import text


def test_register_and_login(client, user, database, auth_secret):
    response = client.get("/users/me", headers=user.headers)
    assert response.status_code == 200
    profile = response.json()
    assert profile["id"] == user.id and profile["email"] == user.email
    assert profile["role"] == "user" and profile["is_active"]
    assert "password_hash" not in profile and "password" not in profile

    with database.admin_engine.connect() as connection:
        stored_hash = connection.scalar(
            text("SELECT password_hash FROM users WHERE id=:id"), {"id": user.id}
        )
    hashed = stored_hash.startswith("$argon2id$") and stored_hash != user.password
    matches = PasswordHash.recommended().verify(user.password, stored_hash)
    assert hashed and matches

    token = user.headers["Authorization"].split(" ", 1)[1]
    claims = jwt.decode(token, auth_secret.get_secret_value(), algorithms=["HS256"], issuer="helpdesk-api")
    assert claims["sub"] == str(user.id)
    assert claims["exp"] - claims["iat"] == 900


def test_duplicate_registration(client, user):
    response = client.post("/auth/register", json={"email": user.email.upper(), "password": user.password})
    assert response.status_code == 409


def test_wrong_password(client, user):
    response = client.post("/auth/login", json={"email": user.email, "password": token_hex(16)})
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize("path", ["/users/me", "/tickets", "/tickets/count"])
def test_missing_token(client, path):
    response = client.get(path)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_invalid_token_signature(client, user):
    now = datetime.now(timezone.utc)
    bad_token = jwt.encode(
        {"sub": str(user.id), "iat": now, "exp": now + timedelta(minutes=15), "iss": "helpdesk-api"},
        token_hex(32), algorithm="HS256",
    )
    response = client.get("/users/me", headers={"Authorization": f"Bearer {bad_token}"})
    assert response.status_code == 401


def test_expired_token(client, user, auth_secret):
    now = datetime.now(timezone.utc)
    expired = jwt.encode(
        {"sub": str(user.id), "iat": now - timedelta(minutes=20),
         "exp": now - timedelta(minutes=5), "iss": "helpdesk-api"},
        auth_secret.get_secret_value(), algorithm="HS256",
    )
    response = client.get("/users/me", headers={"Authorization": f"Bearer {expired}"})
    assert response.status_code == 401


def test_blocked_user_cannot_login_or_use_old_token(client, user, database):
    with database.admin_engine.begin() as connection:
        connection.execute(text("UPDATE users SET is_active=false WHERE id=:id"), {"id": user.id})
    response = client.post("/auth/login", json={"email": user.email, "password": user.password})
    assert response.status_code == 401
    assert client.get("/users/me", headers=user.headers).status_code == 401


def test_cannot_register_as_admin(client):
    password = token_hex(16)
    response = client.post(
        "/auth/register", json={"email": "role@example.test", "password": password, "role": "admin"}
    )
    assert response.status_code == 422
    assert all("input" not in item for item in response.json()["detail"])
    leaked = password in response.text
    assert not leaked


def test_display_name_rejects_nul(client):
    response = client.post(
        "/auth/register",
        json={"email": "nul@example.test", "password": token_hex(16), "display_name": "Имя\x00"},
    )
    assert response.status_code == 422
