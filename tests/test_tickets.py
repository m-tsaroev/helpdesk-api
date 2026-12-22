import pytest


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_database(client):
    response = client.get("/health/db")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_and_read_ticket(client, user, ticket_factory):
    ticket = ticket_factory(user)
    assert ticket["status"] == "new"
    assert ticket["priority"] == "normal"
    response = client.get(f"/tickets/{ticket['id']}", headers=user.headers)
    assert response.status_code == 200
    assert response.json() == ticket


def test_short_title(client, user):
    response = client.post(
        "/tickets", headers=user.headers,
        json={"title": "x", "description": "Достаточно длинное описание."},
    )
    assert response.status_code == 422
    assert any(error["loc"] == ["body", "title"] for error in response.json()["detail"])
    assert client.get("/tickets/count", headers=user.headers).json() == {"count": 0}


def test_title_with_nul_is_rejected(client, user):
    response = client.post(
        "/tickets", headers=user.headers,
        json={"title": "Принтер\x00", "description": "Достаточно длинное описание."},
    )
    assert response.status_code == 422
    assert client.get("/tickets/count", headers=user.headers).json() == {"count": 0}


def test_missing_ticket(client, user):
    response = client.get("/tickets/999999", headers=user.headers)
    assert response.status_code == 404
    assert response.json() == {"detail": "Ticket not found"}


def test_invalid_status_transition(client, admin_user, ticket_factory):
    ticket = ticket_factory(admin_user)
    path = f"/tickets/{ticket['id']}"
    response = client.patch(path, headers=admin_user.headers, json={"status": "closed"})
    assert response.status_code == 409
    assert client.get(path, headers=admin_user.headers).json()["status"] == "new"


def test_update_and_delete_ticket(client, user, ticket_factory):
    ticket = ticket_factory(user)
    path = f"/tickets/{ticket['id']}"
    response = client.patch(path, headers=user.headers, json={"status": "in_progress"})
    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"
    response = client.delete(path, headers=user.headers)
    assert response.status_code == 204
    assert response.content == b""
    assert client.get(path, headers=user.headers).status_code == 404


def test_filter_and_pagination(client, user, ticket_factory):
    first = ticket_factory(user, title="Принтер первый")
    second = ticket_factory(user, title="Принтер второй")
    ticket_factory(user, title="Монитор")
    query = {"search": "принтер", "limit": 1}
    page1 = client.get("/tickets", headers=user.headers, params=query)
    page2 = client.get("/tickets", headers=user.headers, params={**query, "offset": 1})
    assert page1.status_code == page2.status_code == 200
    assert page1.json()["total"] == page2.json()["total"] == 2
    assert [page1.json()["items"][0]["id"], page2.json()["items"][0]["id"]] == [
        second["id"], first["id"]
    ]


@pytest.mark.parametrize("params", [{"limit": 101}, {"offset": -1}, {"sort": "password_hash"}])
def test_bad_list_parameters(client, user, params):
    assert client.get("/tickets", headers=user.headers, params=params).status_code == 422


@pytest.mark.parametrize("field,value", [
    ("title", "Название\x00"),
    ("description", "Достаточно длинное\x00 описание."),
])
def test_patch_rejects_nul(client, user, ticket_factory, field, value):
    ticket = ticket_factory(user)
    path = f"/tickets/{ticket['id']}"
    response = client.patch(path, headers=user.headers, json={field: value})
    assert response.status_code == 422
    assert client.get(path, headers=user.headers).json() == ticket


def test_search_rejects_nul(client, user):
    response = client.get("/tickets", headers=user.headers, params={"search": "принтер\x00"})
    assert response.status_code == 422


def test_description_with_newline(client, user, ticket_factory):
    ticket = ticket_factory(user, description="Первая строка.\nВторая строка.")
    assert ticket["description"] == "Первая строка.\nВторая строка."


def test_create_and_list_comment(client, user, ticket_factory):
    ticket = ticket_factory(user)
    path = f"/tickets/{ticket['id']}/comments"
    response = client.post(path, headers=user.headers, json={"text": "  Проверено.  "})
    assert response.status_code == 201
    comment = response.json()
    assert comment["author_id"] == user.id
    assert comment["text"] == "Проверено."
    response = client.get(path, headers=user.headers)
    assert response.status_code == 200
    assert response.json()[0]["author"]["id"] == user.id


@pytest.mark.parametrize("value", ["", "  \t ", "x" * 2001, "Текст\x00"])
def test_invalid_comment(client, user, ticket_factory, value):
    ticket = ticket_factory(user)
    path = f"/tickets/{ticket['id']}/comments"
    response = client.post(path, headers=user.headers, json={"text": value})
    assert response.status_code == 422
    assert client.get(path, headers=user.headers).json() == []


def test_database_unavailable(client, monkeypatch):
    from app import db

    # Simulate unavailable configuration only in this test process.
    monkeypatch.setattr(db, "engine", None)
    response = client.get("/health/db")
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}
    assert client.get("/health").json() == {"status": "ok"}
