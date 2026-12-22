import pytest
from sqlalchemy import text


@pytest.mark.parametrize("method,body", [
    ("GET", None),
    ("PATCH", {"title": "Чужое изменение"}),
    ("PUT", {"title": "Чужое изменение", "description": "Достаточно длинное описание.", "status": "new"}),
    ("DELETE", None),
])
def test_foreign_ticket_access_denied(client, user, user_factory, ticket_factory, method, body):
    other = user_factory()
    ticket = ticket_factory(user)
    path = f"/tickets/{ticket['id']}"
    response = client.request(method, path, headers=other.headers, json=body)
    assert response.status_code == 403
    assert response.json() == {"detail": "Доступ запрещён"}
    assert client.get(path, headers=user.headers).json() == ticket


def test_users_see_only_own_tickets(client, user, user_factory, ticket_factory):
    other = user_factory()
    own = ticket_factory(user)
    ticket_factory(other)
    response = client.get("/tickets", headers=user.headers)
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert [ticket["id"] for ticket in response.json()["items"]] == [own["id"]]
    response = client.get("/tickets", headers=user.headers, params={"owner_id": other.id})
    assert response.json()["items"] == []
    assert response.json()["total"] == 0
    assert client.get("/tickets/count", headers=user.headers).json() == {"count": 1}


def test_admin_can_access_and_close_foreign_ticket(client, user, admin_user, ticket_factory):
    ticket = ticket_factory(user)
    path = f"/tickets/{ticket['id']}"
    assert client.get(path, headers=admin_user.headers).status_code == 200
    assert client.patch(path, headers=user.headers, json={"status": "in_progress"}).status_code == 200
    assert client.patch(path, headers=user.headers, json={"status": "resolved"}).status_code == 200
    assert client.patch(path, headers=user.headers, json={"status": "closed"}).status_code == 403
    response = client.patch(path, headers=admin_user.headers, json={"status": "closed"})
    assert response.status_code == 200
    assert response.json()["status"] == "closed"


def test_role_is_reloaded_from_database(client, user, database):
    assert client.get("/users", headers=user.headers).status_code == 403
    with database.admin_engine.begin() as connection:
        connection.execute(text("UPDATE users SET role='admin' WHERE id=:id"), {"id": user.id})
    assert client.get("/users", headers=user.headers).status_code == 200
    with database.admin_engine.begin() as connection:
        connection.execute(text("UPDATE users SET role='user' WHERE id=:id"), {"id": user.id})
    assert client.get("/users", headers=user.headers).status_code == 403


def test_foreign_comments_denied(client, user, user_factory, ticket_factory):
    other = user_factory()
    ticket = ticket_factory(user)
    path = f"/tickets/{ticket['id']}/comments"
    assert client.get(path, headers=other.headers).status_code == 403
    assert client.post(path, headers=other.headers, json={"text": "Попытка"}).status_code == 403


def test_owner_id_spoofing_denied(client, user, user_factory, ticket_factory):
    other = user_factory()
    response = client.post(
        "/tickets", headers=user.headers,
        json={"title": "Проверка владельца", "description": "Достаточно длинное описание.", "owner_id": other.id},
    )
    assert response.status_code == 422
    ticket = ticket_factory(user)
    response = client.patch(f"/tickets/{ticket['id']}", headers=user.headers, json={"owner_id": other.id})
    assert response.status_code == 403
    assert client.get(f"/tickets/{ticket['id']}", headers=user.headers).json()["owner_id"] == user.id
