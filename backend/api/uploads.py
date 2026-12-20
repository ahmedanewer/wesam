"""Media upload with real validation, metadata extraction and streaming back."""

from __future__ import annotations

import mimetypes
import re
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, StreamingResponse

from ..config import SETTINGS
from ..database import new_id
from ..video.analyzer import MediaError, make_thumbnail, probe
from .deps import db

router = APIRouter(tags=["media"])

KIND_BY_EXT = {
    **{ext: "video" for ext in SETTINGS.allowed_video_ext},
    **{ext: "audio" for ext in SETTINGS.allowed_audio_ext},
    **{ext: "image" for ext in SETTINGS.allowed_image_ext},
}
CHUNK = 1024 * 1024


def _safe_name(name: str) -> str:
    cleaned = re.sub(r"[^\w\-. ()\u0600-\u06FF]", "_", Path(name).name).strip() or "file"
    return cleaned[:120]


def _require_project(project_id: str) -> dict:
    project = db().get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.post("/projects/{project_id}/assets", status_code=201)
async def upload_asset(project_id: str, request: Request, file: UploadFile = File(...)) -> dict:
    _require_project(project_id)
    original_name = _safe_name(file.filename or "upload")
    suffix = Path(original_name).suffix.lower()
    kind = KIND_BY_EXT.get(suffix)
    if not kind:
        allowed = ", ".join(sorted(KIND_BY_EXT))
        raise HTTPException(status_code=400, detail=f"Unsupported file type '{suffix or 'unknown'}'. Allowed: {allowed}")

    limit = SETTINGS.max_upload_mb * 1024 * 1024
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > limit + 1024:
        raise HTTPException(status_code=413, detail=f"File is larger than the {SETTINGS.max_upload_mb} MB limit.")

    asset_id = new_id("ast_")
    project_dir = SETTINGS.uploads_dir / project_id
    project_dir.mkdir(parents=True, exist_ok=True)
    target = project_dir / f"{asset_id}{suffix}"
    temp = target.with_suffix(suffix + ".part")

    size = 0
    try:
        with open(temp, "wb") as handle:
            while True:
                chunk = await file.read(CHUNK)
                if not chunk:
                    break
                size += len(chunk)
                if size > limit:
                    raise HTTPException(
                        status_code=413, detail=f"File is larger than the {SETTINGS.max_upload_mb} MB limit."
                    )
                handle.write(chunk)
        if size == 0:
            raise HTTPException(status_code=400, detail="The uploaded file is empty.")
        temp.replace(target)
    except HTTPException:
        temp.unlink(missing_ok=True)
        raise
    except Exception as exc:
        temp.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Could not save the upload: {exc}") from exc

    try:
        info = probe(target)
    except MediaError as exc:
        target.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if kind == "video" and not info["has_video"]:
        target.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="That file has no video stream.")
    if kind == "audio" and not info["has_audio"]:
        target.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="That file has no audio stream.")
    if kind == "video" and info["duration"] > SETTINGS.max_video_minutes * 60:
        target.unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail=f"Video is longer than the {SETTINGS.max_video_minutes} minute limit.",
        )

    thumbnail_path = None
    if kind == "video":
        thumb = SETTINGS.previews_dir / f"{asset_id}.jpg"
        if make_thumbnail(target, thumb, at_seconds=min(1.0, max(0.0, info["duration"] / 3))):
            thumbnail_path = str(thumb)
    elif kind == "image":
        thumb = SETTINGS.previews_dir / f"{asset_id}.jpg"
        if make_thumbnail(target, thumb, at_seconds=0.0):
            thumbnail_path = str(thumb)

    mime = file.content_type or mimetypes.guess_type(original_name)[0] or "application/octet-stream"
    asset = db().add_asset(
        id=asset_id,
        project_id=project_id,
        kind=kind,
        original_name=original_name,
        stored_name=target.name,
        path=str(target),
        mime_type=mime,
        size_bytes=size,
        duration=info["duration"] if kind != "image" else None,
        width=info["width"] or None,
        height=info["height"] or None,
        fps=info["fps"] or None,
        video_codec=info["video_codec"],
        audio_codec=info["audio_codec"],
        has_audio=1 if info["has_audio"] else 0,
        thumbnail_path=thumbnail_path,
    )
    db().log_activity("asset.upload", f"{kind}: {original_name}", project_id)
    return {
        **asset,
        "has_audio": bool(asset["has_audio"]),
        "file_url": f"/api/assets/{asset_id}/file",
        "thumbnail_url": f"/api/assets/{asset_id}/thumb" if thumbnail_path else None,
    }


def _stream(path: Path, request: Request, media_type: str) -> StreamingResponse:
    file_size = path.stat().st_size
    range_header = request.headers.get("range")
    start, end = 0, file_size - 1
    status = 200
    if range_header:
        match = re.match(r"bytes=(\d*)-(\d*)", range_header.strip())
        if match:
            if match.group(1):
                start = int(match.group(1))
            if match.group(2):
                end = min(int(match.group(2)), file_size - 1)
            if start > end:
                start, end = 0, file_size - 1
            else:
                status = 206

    length = end - start + 1

    def iterator():
        with open(path, "rb") as handle:
            handle.seek(start)
            remaining = length
            while remaining > 0:
                chunk = handle.read(min(CHUNK, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
                yield chunk

    headers = {
        "Content-Length": str(length),
        "Accept-Ranges": "bytes",
        "Cache-Control": "no-store",
    }
    if status == 206:
        headers["Content-Range"] = f"bytes {start}-{end}/{file_size}"
    return StreamingResponse(iterator(), status_code=status, media_type=media_type, headers=headers)


@router.get("/assets/{asset_id}/file")
def asset_file(asset_id: str, request: Request):
    asset = db().get_asset(asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    path = Path(asset["path"])
    if not path.exists():
        raise HTTPException(status_code=410, detail="The stored file is missing from disk")
    return _stream(path, request, asset["mime_type"] or "application/octet-stream")


@router.get("/assets/{asset_id}/thumb")
def asset_thumb(asset_id: str):
    asset = db().get_asset(asset_id)
    if not asset or not asset.get("thumbnail_path"):
        raise HTTPException(status_code=404, detail="No thumbnail for this asset")
    path = Path(asset["thumbnail_path"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="Thumbnail file is missing")
    return FileResponse(path, media_type="image/jpeg")


@router.delete("/assets/{asset_id}")
def delete_asset(asset_id: str) -> dict:
    asset = db().delete_asset(asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    for key in ("path", "thumbnail_path"):
        target = asset.get(key)
        if target and Path(target).exists():
            Path(target).unlink()
    db().log_activity("asset.delete", asset["original_name"], asset["project_id"])
    return {"deleted": True, "id": asset_id}
