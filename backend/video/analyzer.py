"""Reading real media metadata with ffprobe, and making thumbnails with ffmpeg."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from ..config import SETTINGS


class MediaError(RuntimeError):
    """ffmpeg/ffprobe could not read the file. The message is shown to the user."""


def _binary(configured: str, fallback: str) -> str | None:
    found = shutil.which(configured)
    if found:
        return found
    return shutil.which(fallback)


def ffmpeg_path() -> str | None:
    return _binary(SETTINGS.ffmpeg_path, "ffmpeg")


def ffprobe_path() -> str | None:
    return _binary(SETTINGS.ffprobe_path, "ffprobe")


def tools_status() -> dict[str, Any]:
    ffmpeg = ffmpeg_path()
    ffprobe = ffprobe_path()
    version = ""
    if ffmpeg:
        try:
            out = subprocess.run([ffmpeg, "-version"], capture_output=True, text=True, timeout=20)
            version = (out.stdout or "").splitlines()[0] if out.stdout else ""
        except Exception:
            version = ""
    return {"ffmpeg": bool(ffmpeg), "ffprobe": bool(ffprobe), "ffmpeg_version": version}


def probe(path: Path) -> dict[str, Any]:
    """Return duration, size, codecs and stream info for any media file."""
    ffprobe = ffprobe_path()
    if not ffprobe:
        raise MediaError(
            "ffprobe was not found. Install FFmpeg and add it to PATH, or set Wesam_FFPROBE in .env."
        )
    cmd = [ffprobe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise MediaError(f"ffprobe could not read this file: {(proc.stderr or '').strip()[:400]}")
    data = json.loads(proc.stdout or "{}")
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fmt = data.get("format", {})
    duration = 0.0
    for candidate in (fmt.get("duration"), (video or {}).get("duration"), (audio or {}).get("duration")):
        try:
            duration = float(candidate)
            if duration > 0:
                break
        except (TypeError, ValueError):
            continue
    fps = 0.0
    if video:
        rate = video.get("avg_frame_rate") or video.get("r_frame_rate") or "0/1"
        if "/" in rate:
            num, _, den = rate.partition("/")
            try:
                fps = float(num) / float(den) if float(den or 0) else 0.0
            except (TypeError, ValueError, ZeroDivisionError):
                fps = 0.0
        elif rate:
            try:
                fps = float(rate)
            except ValueError:
                fps = 0.0
    return {
        "duration": round(duration, 3),
        "width": int((video or {}).get("width") or 0),
        "height": int((video or {}).get("height") or 0),
        "fps": round(fps, 3),
        "video_codec": (video or {}).get("codec_name"),
        "audio_codec": (audio or {}).get("codec_name"),
        "has_audio": audio is not None,
        "has_video": video is not None,
        "format": fmt.get("format_name", ""),
        "bitrate": int(float(fmt.get("bit_rate") or 0)),
    }


def make_thumbnail(video: Path, out_path: Path, at_seconds: float = 1.0) -> Path | None:
    """Grab one frame as a JPEG. Returns None when ffmpeg cannot do it."""
    ffmpeg = ffmpeg_path()
    if not ffmpeg:
        return None
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg, "-hide_banner", "-nostdin", "-y",
        "-ss", f"{max(0.0, at_seconds):.2f}",
        "-i", str(video),
        "-frames:v", "1",
        "-vf", "scale=480:-2",
        "-q:v", "4",
        str(out_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0 or not out_path.exists() or out_path.stat().st_size == 0:
        # Retry from the first frame: very short clips have nothing at 1s.
        cmd[cmd.index("-ss") + 1] = "0"
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0 or not out_path.exists():
            return None
    return out_path
