from sqlalchemy import text


def test_first_independent_ticket(client, user, ticket_factory):
    assert client.get("/tickets/count", headers=user.headers).json() == {"count": 0}
    ticket = ticket_factory(user, title="Первая независимая заявка")
    # GET uses a new database session and reads the committed row.
    response = client.get(f"/tickets/{ticket['id']}", headers=user.headers)
    assert response.status_code == 200 and response.json() == ticket
    assert client.get("/tickets/count", headers=user.headers).json() == {"count": 1}


def test_second_independent_ticket(client, user, ticket_factory):
    assert client.get("/tickets/count", headers=user.headers).json() == {"count": 0}
    ticket = ticket_factory(user, title="Вторая независимая заявка")
    response = client.get(f"/tickets/{ticket['id']}", headers=user.headers)
    assert response.status_code == 200 and response.json() == ticket
    assert client.get("/tickets/count", headers=user.headers).json() == {"count": 1}


def test_database_uses_isolated_name_and_limited_role(database):
    with database.app_engine.connect() as connection:
        name, role = connection.execute(text("SELECT current_database(), current_user")).one()
        assert name == database.name and name.startswith("helpdesk_test_")
        assert role == "helpdesk_app"
        assert not connection.scalar(text("SELECT has_column_privilege(current_user, 'users', 'role', 'UPDATE')"))
