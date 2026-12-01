"""Tests for PC Deck server API and WebSocket command flow."""

from pathlib import Path

from fastapi.testclient import TestClient

from app import create_app
from config_store import ConfigStore


def make_test_client(tmp_path: Path):
    executed: list[tuple[str, str]] = []

    def fake_executor(action_type: str, payload: str) -> dict:
        executed.append((action_type, payload))
        return {"ok": True, "detail": f"ran {action_type}:{payload}"}

    store = ConfigStore(tmp_path / "config.json")
    app = create_app(store=store, action_runner=fake_executor)
    return TestClient(app), executed


def test_crud_and_trigger_buttons(tmp_path: Path) -> None:
    client, executed = make_test_client(tmp_path)

    res = client.get("/api/buttons")
    assert res.status_code == 200
    initial = res.json()
    assert len(initial) >= 1

    created = client.post(
        "/api/buttons",
        json={
            "label": "Abrir OBS",
            "icon": "🎥",
            "color": "#111827",
            "action_type": "open",
            "payload": "obs64.exe",
        },
    )
    assert created.status_code == 201
    btn_id = created.json()["id"]

    updated = client.put(f"/api/buttons/{btn_id}", json={"label": "OBS Studio"})
    assert updated.status_code == 200
    assert updated.json()["label"] == "OBS Studio"

    trig = client.post(f"/api/buttons/{btn_id}/trigger")
    assert trig.status_code == 200
    assert executed == [("open", "obs64.exe")]

    deleted = client.delete(f"/api/buttons/{btn_id}")
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True


def test_websocket_sync_and_trigger(tmp_path: Path) -> None:
    client, executed = make_test_client(tmp_path)

    with client.websocket_connect("/ws") as ws:
        hello = ws.receive_json()
        assert hello["type"] == "buttons"
        first_btn = hello["buttons"][0]

        ws.send_json({"type": "trigger", "id": first_btn["id"]})
        ack = ws.receive_json()
        assert ack["type"] == "ack"
        assert ack["ok"] is True
        assert executed == [(first_btn["action_type"], first_btn["payload"])]

        ws.send_json({"type": "ping"})
        assert ws.receive_json() == {"type": "pong"}


def test_app_volume_button_creation_and_trigger(tmp_path: Path) -> None:
    client, executed = make_test_client(tmp_path)
    res = client.post(
        "/api/buttons",
        json={
            "label": "Music Vol +",
            "icon": "🔊",
            "color": "#ec4899",
            "action_type": "app_volume",
            "payload": "YouTube Music:+10",
        },
    )
    assert res.status_code == 201
    btn_id = res.json()["id"]
    trig = client.post(f"/api/buttons/{btn_id}/trigger")
    assert trig.status_code == 200
    assert executed == [("app_volume", "YouTube Music:+10")]
