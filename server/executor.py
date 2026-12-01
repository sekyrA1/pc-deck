"""Command executor for hotkeys, media keys, opening apps/URLs, and shell commands."""

from __future__ import annotations

import os
import subprocess
from typing import Any

from pynput.keyboard import Controller, Key

_keyboard = Controller()

_SPECIAL_KEYS: dict[str, Key] = {
    "ctrl": Key.ctrl_l,
    "control": Key.ctrl_l,
    "alt": Key.alt_l,
    "shift": Key.shift_l,
    "win": Key.cmd,
    "cmd": Key.cmd,
    "super": Key.cmd,
    "tab": Key.tab,
    "enter": Key.enter,
    "return": Key.enter,
    "esc": Key.esc,
    "escape": Key.esc,
    "space": Key.space,
    "backspace": Key.backspace,
    "delete": Key.delete,
    "up": Key.up,
    "down": Key.down,
    "left": Key.left,
    "right": Key.right,
    **{f"f{i}": getattr(Key, f"f{i}") for i in range(1, 21) if hasattr(Key, f"f{i}")},
}

_MEDIA_KEYS: dict[str, Key] = {
    "play_pause": Key.media_play_pause,
    "next": Key.media_next,
    "prev": Key.media_previous,
    "previous": Key.media_previous,
    "volume_up": Key.media_volume_up,
    "volume_down": Key.media_volume_down,
    "volume_mute": Key.media_volume_mute,
}


def _parse_key(token: str) -> Key | str:
    normalized = token.strip().lower()
    if normalized in _SPECIAL_KEYS:
        return _SPECIAL_KEYS[normalized]
    if len(normalized) == 1:
        return normalized
    raise ValueError(f"Unknown key: {token!r}")


def _set_app_volume(payload: str) -> dict[str, Any]:
    """Adjust volume or mute state for a specific Windows audio session."""
    if ":" not in payload:
        raise ValueError("Use format <app_name>:<+10|-10|50|mute> (e.g. YouTube Music:+10)")
    target, op = payload.rsplit(":", 1)
    target_clean = target.strip().lower()
    op_clean = op.strip().lower()
    if not target_clean or not op_clean:
        raise ValueError("App name and volume operation are required.")

    import comtypes
    from pycaw.pycaw import AudioUtilities, ISimpleAudioVolume

    comtypes.CoInitialize()
    try:
        sessions = AudioUtilities.GetAllSessions()
        matched = 0
        last_level = 0
        target_norm = target_clean.replace("-", "").replace("_", "").replace(" ", "")
        for session in sessions:
            proc = session.Process
            if not proc:
                continue
            proc_name = proc.name().lower()
            proc_norm = proc_name.replace("-", "").replace("_", "").replace(" ", "")
            if target_clean in proc_name or target_norm in proc_norm:
                vol = session._ctl.QueryInterface(ISimpleAudioVolume)
                if op_clean == "mute":
                    current_mute = vol.GetMute()
                    vol.SetMute(0 if current_mute else 1, None)
                elif op_clean.startswith("+") or op_clean.startswith("-"):
                    delta = int(op_clean) / 100.0
                    new_vol = max(0.0, min(1.0, vol.GetMasterVolume() + delta))
                    vol.SetMasterVolume(new_vol, None)
                    last_level = round(new_vol * 100)
                else:
                    level = max(0, min(100, int(op_clean)))
                    vol.SetMasterVolume(level / 100.0, None)
                    last_level = level
                matched += 1
        if matched == 0:
            raise ValueError(f"No active audio session found matching {target.strip()!r}.")
        if op_clean == "mute":
            return {"ok": True, "detail": f"Toggled mute for {target.strip()}"}
        return {"ok": True, "detail": f"{target.strip()} volume: {last_level}%"}
    finally:
        comtypes.CoUninitialize()


def execute_action(action_type: str, payload: str) -> dict[str, Any]:
    """Execute a deck button action on the host PC."""
    action = action_type.strip().lower()

    if action == "hotkey":
        keys = [_parse_key(part) for part in payload.split("+") if part.strip()]
        if not keys:
            raise ValueError("Empty hotkey.")
        pressed: list[Key | str] = []
        try:
            for k in keys:
                _keyboard.press(k)
                pressed.append(k)
        finally:
            for k in reversed(pressed):
                _keyboard.release(k)
        return {"ok": True, "detail": f"Hotkey executed: {payload}"}

    if action == "media":
        key = _MEDIA_KEYS.get(payload.strip().lower())
        if not key:
            raise ValueError(f"Unknown media action: {payload!r}")
        _keyboard.tap(key)
        return {"ok": True, "detail": f"Media key executed: {payload}"}

    if action == "open":
        target = payload.strip()
        if not target:
            raise ValueError("Empty path or URL.")
        if hasattr(os, "startfile"):
            os.startfile(target)  # type: ignore[attr-defined]
        else:
            subprocess.Popen([target])
        return {"ok": True, "detail": f"Opened: {target}"}

    if action == "command":
        cmd = payload.strip()
        if not cmd:
            raise ValueError("Empty command.")
        subprocess.Popen(cmd, shell=True)
        return {"ok": True, "detail": f"Command started: {cmd}"}

    if action == "app_volume":
        return _set_app_volume(payload)

    raise ValueError(f"Unsupported action type: {action_type!r}")
