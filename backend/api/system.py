"""Health, dashboard stats and recent activity."""

from __future__ import annotations

import shutil
from pathlib import Path

from fastapi import APIRouter

from .. import __version__
from ..config import SETTINGS
from ..video.analyzer import tools_status
from .deps import db

router = APIRouter(tags=["system"])


def _dir_size(path: Path) -> int:
    total = 0
    if not path.exists():
        return 0
    for item in path.rglob("*"):
        if item.is_file():
            try:
                total += item.stat().st_size
            except OSError:
                continue
    return total


@router.get("/health")
def health() -> dict:
    tools = tools_status()
    return {
        "ok": tools["ffmpeg"] and tools["ffprobe"],
        "version": __version__,
        "ffmpeg": tools["ffmpeg"],
        "ffprobe": tools["ffprobe"],
        "ffmpeg_version": tools["ffmpeg_version"],
        "storage": str(SETTINGS.storage_dir),
        "max_upload_mb": SETTINGS.max_upload_mb,
        "max_video_minutes": SETTINGS.max_video_minutes,
    }


@router.get("/stats")
def stats() -> dict:
    data = db().stats()
    disk = shutil.disk_usage(SETTINGS.storage_dir)
    return {
        **data,
        "storage_bytes": _dir_size(SETTINGS.storage_dir),
        "disk_free_bytes": disk.free,
        "disk_total_bytes": disk.total,
        "recent_projects": [
            {**project, "poster_url": f"/api/assets/{project['poster_asset_id']}/thumb" if project.get("poster_asset_id") else None}
            for project in db().list_projects()[:5]
        ],
        "activity": db().recent_activity(12),
        "ai": [
            {
                "provider": row["provider"],
                "purpose": row["purpose"],
                "model": row["model"],
                "last_test_ok": None if row["last_test_ok"] is None else bool(row["last_test_ok"]),
                "last_test_at": row["last_test_at"],
            }
            for row in db().list_providers()
        ],
    }
