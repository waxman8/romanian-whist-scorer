from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, tv_url
from app.main import create_app


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def new_game(client: TestClient, **body) -> dict:
    response = client.post("/api/games", json={"players": ["Anna", "Ben", "Cara"], "first_dealer": 0, **body})
    assert response.status_code == 201, response.text
    return response.json()


def send(client: TestClient, save: dict, **command):
    return client.post("/api/games/commands", json={"save": save, "command": command})


def test_play_a_deal_and_undo(client):
    save = new_game(client)["save"]
    for value in (1, 0, 1):
        save = send(client, save, type="bid", value=value).json()["save"]
    scored = send(client, save, type="tricks", values=[0, 1, 0]).json()
    assert [p["score"] for p in scored["state"]["players"]] == [-1, 6, 5]
    following = send(client, scored["save"], type="next").json()
    assert following["state"]["deal"] == 2
    assert send(client, following["save"], type="undo").json() == scored


def test_random_dealer_is_kept_in_the_save(client):
    game = new_game(client, first_dealer=None)
    assert game["save"]["first_dealer"] == game["state"]["dealer"]


def test_error_codes(client):
    save = new_game(client)["save"]
    assert client.post("/api/games", json={"players": ["Anna", "Ben"]}).status_code == 422
    assert send(client, save, type="bid", value=9).status_code == 422
    assert send(client, save, type="dance").status_code == 422
    assert send(client, save, type="next").status_code == 409
    assert send(client, save, type="undo").status_code == 409
    broken = {**save, "events": [{"type": "next"}]}
    assert client.post("/api/games/open", json={"save": broken}).status_code == 400


def test_tv_receives_every_change(client):
    with client.websocket_connect("/ws/table") as tv:
        assert tv.receive_json() == {"type": "state", "state": None}
        save = new_game(client)["save"]
        assert tv.receive_json()["state"]["headline"] == "Ben to bid"
        send(client, save, type="bid", value=1)
        assert tv.receive_json()["state"]["headline"] == "Cara to bid"
    with client.websocket_connect("/ws/table") as late_tv:
        assert late_tv.receive_json()["state"]["headline"] == "Cara to bid"


def test_saved_game_opens_on_a_restarted_server(client):
    save = new_game(client)["save"]
    played = send(client, save, type="bid", value=1).json()
    restarted = TestClient(create_app())
    assert restarted.post("/api/games/open", json={"save": played["save"]}).json() == played
    with restarted.websocket_connect("/ws/table") as tv:
        assert tv.receive_json()["state"] == played["state"]


def test_pages_and_info_are_served(client):
    for path in ("/", "/game/abc", "/tv", "/static/css/styles.css"):
        assert client.get(path).status_code == 200
    assert "tv_url" in client.get("/api/info").json()


def test_tv_url_needs_an_open_host():
    assert tv_url(Settings(host="127.0.0.1", port=8001)) is None
    assert tv_url(Settings(host="192.168.1.5", port=8001)) == "http://192.168.1.5:8001/tv"
