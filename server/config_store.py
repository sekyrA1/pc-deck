"""Persistent configuration store for PC Deck buttons and settings."""

from __future__ import annotations

import json
import threading
import uuid
from pathlib import Path
from typing import Any

DEFAULT_BUTTONS: list[dict[str, Any]] = [
    {
        "id": "discord-mute",
        "label": "Mute Discord",
        "icon": "🎙️",
        "color": "#5865F2",
        "action_type": "hotkey",
        "payload": "ctrl+shift+m",
    },
    {
        "id": "ts-mute",
        "label": "Mute TeamSpeak",
        "icon": "🎧",
        "color": "#2580C3",
        "action_type": "hotkey",
        "payload": "ctrl+shift+t",
    },
    {
        "id": "media-play",
        "label": "Play / Pause",
        "icon": "⏯️",
        "color": "#1DB954",
        "action_type": "media",
        "payload": "play_pause",
    },
    {
        "id": "vol-down",
        "label": "Volume -",
        "icon": "🔉",
        "color": "#374151",
        "action_type": "media",
        "payload": "volume_down",
    },
    {
        "id": "vol-up",
        "label": "Volume +",
        "icon": "🔊",
        "color": "#374151",
        "action_type": "media",
        "payload": "volume_up",
    },
    {
        "id": "vol-mute",
        "label": "Mute Audio",
        "icon": "🔇",
        "color": "#EF4444",
        "action_type": "media",
        "payload": "volume_mute",
    },
    {
        "id": "open-calc",
        "label": "Calculator",
        "icon": "🧮",
        "color": "#F59E0B",
        "action_type": "open",
        "payload": "calc.exe",
    },
]


class ConfigStore:
    """Thread-safe JSON config store for buttons and server settings."""

    def __init__(self, config_path: Path) -> None:
        self.config_path = config_path
        self._lock = threading.Lock()
        self._ensure_exists()

    def _ensure_exists(self) -> None:
        if not self.config_path.exists():
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            self._write({"port": 8765, "buttons": DEFAULT_BUTTONS})

    def _read(self) -> dict[str, Any]:
        with self.config_path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def _write(self, data: dict[str, Any]) -> None:
        with self.config_path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def get_port(self) -> int:
        with self._lock:
            return int(self._read().get("port", 8765))

    def list_buttons(self) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._read().get("buttons", []))

    def get_button(self, button_id: str) -> dict[str, Any] | None:
        with self._lock:
            for btn in self._read().get("buttons", []):
                if btn.get("id") == button_id:
                    return btn
            return None

    def add_button(self, button: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            data = self._read()
            new_btn = {
                "id": button.get("id") or uuid.uuid4().hex[:8],
                "label": button["label"],
                "icon": button.get("icon", "⚡"),
                "color": button.get("color", "#3B82F6"),
                "action_type": button["action_type"],
                "payload": button["payload"],
            }
            data.setdefault("buttons", []).append(new_btn)
            self._write(data)
            return new_btn

    def update_button(self, button_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        with self._lock:
            data = self._read()
            buttons = data.get("buttons", [])
            for idx, btn in enumerate(buttons):
                if btn.get("id") == button_id:
                    updated = {**btn, **{k: v for k, v in updates.items() if v is not None}, "id": button_id}
                    buttons[idx] = updated
                    self._write(data)
                    return updated
            return None

    def delete_button(self, button_id: str) -> bool:
        with self._lock:
            data = self._read()
            buttons = data.get("buttons", [])
            filtered = [b for b in buttons if b.get("id") != button_id]
            if len(filtered) == len(buttons):
                return False
            data["buttons"] = filtered
            self._write(data)
            return True
