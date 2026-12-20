"""Configuration and paths.

Everything is read from the environment (optionally from a local .env file)
so the app runs the same on Windows, macOS and Linux with no build step.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """Minimal .env reader: KEY=value lines, # comments, no interpolation."""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv(ROOT / ".env")


def _env(name: str, default: str) -> str:
    value = os.environ.get(name)
    return value.strip() if value and value.strip() else default


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ[name])
    except (KeyError, ValueError):
        return default


def _env_bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if not value:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    storage_dir: Path
    database_path: Path
    max_upload_mb: int
    max_video_minutes: int
    ffmpeg_path: str
    ffprobe_path: str
    host: str
    port: int
    open_browser: bool
    secret_key: str | None
    whisper_model: str
    log_level: str
    allowed_video_ext: tuple[str, ...] = field(
        default=(".mp4", ".mov", ".avi", ".webm", ".mkv", ".m4v")
    )
    allowed_audio_ext: tuple[str, ...] = field(default=(".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"))
    allowed_image_ext: tuple[str, ...] = field(default=(".png", ".jpg", ".jpeg", ".webp"))

    @property
    def uploads_dir(self) -> Path:
        return self.storage_dir / "uploads"

    @property
    def previews_dir(self) -> Path:
        return self.storage_dir / "previews"

    @property
    def exports_dir(self) -> Path:
        return self.storage_dir / "exports"

    @property
    def temp_dir(self) -> Path:
        return self.storage_dir / "temp"

    @property
    def secrets_dir(self) -> Path:
        return self.storage_dir / "secrets"

    def ensure_dirs(self) -> None:
        for path in (
            self.storage_dir,
            self.uploads_dir,
            self.previews_dir,
            self.exports_dir,
            self.temp_dir,
            self.secrets_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)

    @classmethod
    def from_env(cls) -> "Settings":
        storage = Path(_env("WESAM_STORAGE", str(ROOT / "storage"))).expanduser()
        if not storage.is_absolute():
            storage = (ROOT / storage).resolve()
        settings = cls(
            storage_dir=storage,
            database_path=Path(_env("WESAM_DB", str(storage / "wesam.sqlite3"))).expanduser(),
            max_upload_mb=_env_int("WESAM_MAX_UPLOAD_MB", 4096),
            max_video_minutes=_env_int("WESAM_MAX_VIDEO_MINUTES", 240),
            ffmpeg_path=_env("WESAM_FFMPEG", "ffmpeg"),
            ffprobe_path=_env("WESAM_FFPROBE", "ffprobe"),
            host=_env("WESAM_HOST", "127.0.0.1"),
            port=_env_int("WESAM_PORT", 8000),
            open_browser=_env_bool("WESAM_OPEN_BROWSER", True),
            secret_key=os.environ.get("WESAM_SECRET_KEY") or None,
            whisper_model=_env("WESAM_WHISPER_MODEL", "base"),
            log_level=_env("WESAM_LOG_LEVEL", "INFO"),
        )
        settings.ensure_dirs()
        return settings


SETTINGS = Settings.from_env()

IS_WINDOWS = sys.platform.startswith("win")
