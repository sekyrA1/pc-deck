"""Desktop launcher for PC Deck Server (tray icon + auto-open web panel)."""

from __future__ import annotations

import os
import sys
import threading
import webbrowser

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

import pystray
import uvicorn
from PIL import Image, ImageDraw

from app import app, get_default_config_path
from config_store import ConfigStore


def _create_tray_image() -> Image.Image:
    img = Image.new("RGBA", (64, 64), (15, 17, 23, 255))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((6, 6, 58, 58), radius=12, fill=(88, 101, 242, 255))
    for x in (18, 36):
        for y in (18, 36):
            draw.rounded_rectangle((x, y, x + 10, y + 10), radius=3, fill=(255, 255, 255, 255))
    return img


def main() -> None:
    port = ConfigStore(get_default_config_path()).get_port()
    url = f"http://localhost:{port}"

    config = uvicorn.Config(
        app,
        host="0.0.0.0",
        port=port,
        log_config=None,
        access_log=False,
    )
    server = uvicorn.Server(config)

    server_thread = threading.Thread(target=server.run, daemon=True)
    server_thread.start()

    def open_panel() -> None:
        webbrowser.open(url)

    def on_quit(icon: pystray.Icon) -> None:
        server.should_exit = True
        icon.stop()

    threading.Timer(1.2, open_panel).start()

    menu = pystray.Menu(
        pystray.MenuItem("Open Dashboard", lambda icon, item: open_panel(), default=True),
        pystray.MenuItem("Quit", lambda icon, item: on_quit(icon)),
    )
    tray = pystray.Icon("pc-deck", _create_tray_image(), f"PC Deck ({url})", menu)
    tray.run()


if __name__ == "__main__":
    main()
