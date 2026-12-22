import json


def test_background_event_and_safe_logs(client, user, ticket_factory, test_logs, auth_secret):
    events_path = test_logs / "ticket_events.log"
    requests_path = test_logs / "requests.log"
    before = len(events_path.read_text().splitlines())
    ticket = ticket_factory(user, title="Журналирование тестовой заявки")
    events = [json.loads(line) for line in events_path.read_text().splitlines()[before:]]
    assert len(events) == 1
    assert events[0]["event"] == "ticket_created" and events[0]["ticket_id"] == ticket["id"]
    assert set(events[0]) == {"time", "event", "ticket_id"}

    marker = "sensitive-search-marker"
    response = client.get("/tickets", headers=user.headers, params={"search": marker})
    assert response.status_code == 200
    records = [json.loads(line) for line in requests_path.read_text().splitlines()]
    assert any(r["route"] == "/tickets" and r["status"] == 201 and r["user_id"] == user.id for r in records)
    token = user.headers["Authorization"].split(" ", 1)[1]
    contents = requests_path.read_text() + events_path.read_text()
    no_secrets = all(
        secret not in contents for secret in (user.password, token, marker, auth_secret.get_secret_value())
    )
    assert no_secrets
