"""FastAPI + WebSocket server for PC Deck."""

from __future__ import annotations

import base64
import io
import os
import socket
import sys
from pathlib import Path
from typing import Any, Callable, Literal

import segno
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config_store import ConfigStore
from executor import execute_action

BASE_DIR = Path(__file__).resolve().parent
BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))
STATIC_DIR = BUNDLE_DIR / "static"


def get_default_config_path() -> Path:
    """Use %APPDATA%\\PC-Deck\\config.json when running as a packaged executable."""
    if getattr(sys, "frozen", False):
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) / "PC-Deck" if appdata else Path.home() / ".pc-deck"
        return base / "config.json"
    return BASE_DIR / "config.json"


class ButtonIn(BaseModel):
    label: str = Field(..., min_length=1, max_length=40)
    icon: str = Field(default="⚡", max_length=8)
    color: str = Field(default="#3B82F6", max_length=20)
    action_type: Literal["hotkey", "media", "open", "command", "app_volume"]
    payload: str = Field(..., min_length=1, max_length=500)


class ButtonPatch(BaseModel):
    label: str | None = Field(default=None, min_length=1, max_length=40)
    icon: str | None = Field(default=None, max_length=8)
    color: str | None = Field(default=None, max_length=20)
    action_type: Literal["hotkey", "media", "open", "command", "app_volume"] | None = None
    payload: str | None = Field(default=None, min_length=1, max_length=500)


class ConnectionManager:
    """Tracks active mobile WebSocket clients and broadcasts button updates."""

    def __init__(self) -> None:
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket) -> None:
        if ws in self.active:
            self.active.remove(ws)

    async def broadcast(self, message: dict[str, Any]) -> None:
        stale: list[WebSocket] = []
        for ws in self.active:
            try:
                await ws.send_json(message)
            except Exception:
                stale.append(ws)
        for ws in stale:
            self.disconnect(ws)


def get_local_ip() -> str:
    """Best-effort LAN IP detection for mobile pairing."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def make_qr_data_uri(text: str) -> str:
    qr = segno.make(text)
    buf = io.BytesIO()
    qr.save(buf, kind="svg", xmldecl=False, scale=5, dark="#ffffff", light=None)
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def create_app(
    store: ConfigStore | None = None,
    action_runner: Callable[[str, str], dict[str, Any]] = execute_action,
) -> FastAPI:
    cfg_store = store or ConfigStore(get_default_config_path())
    manager = ConnectionManager()
    app = FastAPI(title="PC Deck Server", version="0.1.0")

    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/info")
    async def info() -> dict[str, Any]:
        ip = get_local_ip()
        port = cfg_store.get_port()
        ws_url = f"ws://{ip}:{port}/ws"
        return {
            "ip": ip,
            "port": port,
            "ws_url": ws_url,
            "clients_connected": len(manager.active),
            "qr_svg": make_qr_data_uri(ws_url),
        }

    @app.get("/api/buttons")
    async def list_buttons() -> list[dict[str, Any]]:
        return cfg_store.list_buttons()

    @app.post("/api/buttons", status_code=201)
    async def create_button(body: ButtonIn) -> dict[str, Any]:
        created = cfg_store.add_button(body.model_dump())
        await manager.broadcast({"type": "buttons", "buttons": cfg_store.list_buttons()})
        return created

    @app.put("/api/buttons/{button_id}")
    async def update_button(button_id: str, body: ButtonPatch) -> dict[str, Any]:
        updated = cfg_store.update_button(button_id, body.model_dump())
        if not updated:
            raise HTTPException(status_code=404, detail="Button not found.")
        await manager.broadcast({"type": "buttons", "buttons": cfg_store.list_buttons()})
        return updated

    @app.delete("/api/buttons/{button_id}")
    async def delete_button(button_id: str) -> dict[str, bool]:
        if not cfg_store.delete_button(button_id):
            raise HTTPException(status_code=404, detail="Button not found.")
        await manager.broadcast({"type": "buttons", "buttons": cfg_store.list_buttons()})
        return {"deleted": True}

    @app.post("/api/buttons/{button_id}/trigger")
    async def trigger_button(button_id: str) -> dict[str, Any]:
        btn = cfg_store.get_button(button_id)
        if not btn:
            raise HTTPException(status_code=404, detail="Button not found.")
        try:
            return action_runner(btn["action_type"], btn["payload"])
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.websocket("/ws")
    async def websocket_endpoint(ws: WebSocket) -> None:
        await manager.connect(ws)
        try:
            await ws.send_json({"type": "buttons", "buttons": cfg_store.list_buttons()})
            while True:
                msg = await ws.receive_json()
                msg_type = msg.get("type")
                if msg_type == "ping":
                    await ws.send_json({"type": "pong"})
                elif msg_type == "trigger":
                    btn_id = msg.get("id", "")
                    btn = cfg_store.get_button(btn_id)
                    if not btn:
                        await ws.send_json({"type": "ack", "id": btn_id, "ok": False, "error": "Button not found"})
                        continue
                    try:
                        res = action_runner(btn["action_type"], btn["payload"])
                        await ws.send_json({"type": "ack", "id": btn_id, "ok": True, "detail": res.get("detail", "")})
                    except Exception as exc:
                        await ws.send_json({"type": "ack", "id": btn_id, "ok": False, "error": str(exc)})
        except WebSocketDisconnect:
            manager.disconnect(ws)

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    port = ConfigStore(get_default_config_path()).get_port()
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=False)
