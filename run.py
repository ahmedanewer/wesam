"""Start Wesam on this machine.

    python run.py

It serves the app on http://127.0.0.1:8000 and opens your browser.
"""

from __future__ import annotations

import threading
import webbrowser

import uvicorn

from backend.config import SETTINGS
from backend.video.analyzer import tools_status


def main() -> None:
    tools = tools_status()
    print("Wesam")
    print(f"  storage : {SETTINGS.storage_dir}")
    print(f"  ffmpeg  : {tools['ffmpeg_version'] or 'NOT FOUND - install FFmpeg and add it to PATH'}")
    url = f"http://{SETTINGS.host}:{SETTINGS.port}"
    print(f"  open    : {url}")
    if SETTINGS.open_browser:
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    uvicorn.run("backend.main:app", host=SETTINGS.host, port=SETTINGS.port, log_level=SETTINGS.log_level.lower())


if __name__ == "__main__":
    main()
