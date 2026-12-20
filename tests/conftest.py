"""Test fixtures: isolated storage, a real ffmpeg-generated clip, and a client."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

TMP_STORAGE = Path(tempfile.mkdtemp(prefix="wesam-test-"))
os.environ["WESAM_STORAGE"] = str(TMP_STORAGE)
os.environ["WESAM_DB"] = str(TMP_STORAGE / "test.sqlite3")
os.environ["WESAM_OPEN_BROWSER"] = "false"
os.environ.pop("GEMINI_API_KEY", None)
os.environ.pop("OPENAI_API_KEY", None)
os.environ.pop("ANTHROPIC_API_KEY", None)


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient

    from backend.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def sample_video() -> Path:
    """A real two second MP4 with video and audio, made by ffmpeg."""
    target = Path(tempfile.mkdtemp(prefix="wesam-media-")) / "sample.mp4"
    cmd = [
        "ffmpeg", "-hide_banner", "-nostdin", "-y",
        "-f", "lavfi", "-i", "testsrc=size=320x180:rate=25:duration=2",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-shortest", str(target),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        pytest.skip(f"ffmpeg could not build the sample clip: {proc.stderr[-300:]}")
    return target
