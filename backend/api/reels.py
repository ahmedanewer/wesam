"""Auto Reels: turn a long video into a vertical short, from real measurements.

The reel is a new project, so the original stays untouched. Cut selection comes
from the same FFmpeg analysis the smart cuts use (scenes, loudness), the frame is
reframed by cropping to fill, and captions can be generated on top.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..ai.operations import OperationError, apply_operations, parse_operations
from ..config import SETTINGS
from ..database import new_id
from ..video import analysis as media
from ..video.editmodel import EditState, ExportSettings, Segment
from ..video.engine import Asset
from .deps import db
from .editing import _assets, _project, _view

router = APIRouter(tags=["reels"])


class ReelRequest(BaseModel):
    target_duration: float = Field(default=30.0, gt=3.0, le=180.0)
    aspect: Literal["9:16", "1:1", "16:9"] = "9:16"
    resolution: Literal["720p", "1080p"] = "1080p"
    captions: bool = False
    name: str | None = Field(default=None, max_length=120)


@router.post("/projects/{project_id}/reels", status_code=201)
def create_reel(project_id: str, payload: ReelRequest) -> dict:
    source = _project(project_id)
    assets = _assets(source)
    if not assets:
        raise HTTPException(status_code=400, detail="Upload a long video first: there is nothing to cut a reel from.")

    rows = [a for a in source.get("assets", []) if a["kind"] == "video"]
    row = next((a for a in rows if a["has_audio"]), rows[0] if rows else None)
    if row is None:
        raise HTTPException(status_code=400, detail="This project has no video to cut from.")

    reel = db().create_project(
        name=payload.name or f"{source['name']} - ريلز",
        project_type="social",
        aspect=payload.aspect,
        language=source["language"],
    )

    target_dir = SETTINGS.uploads_dir / reel["id"]
    target_dir.mkdir(parents=True, exist_ok=True)
    original = Path(row["path"])
    if not original.exists():
        raise HTTPException(status_code=400, detail="The source file is missing from disk.")
    new_path = target_dir / original.name
    shutil.copy2(original, new_path)

    thumbnail = None
    if row.get("thumbnail_path") and Path(row["thumbnail_path"]).exists():
        candidate = SETTINGS.previews_dir / f"{new_id('ast_')}.jpg"
        shutil.copy2(row["thumbnail_path"], candidate)
        thumbnail = str(candidate)

    asset_row = db().add_asset(
        project_id=reel["id"],
        kind="video",
        original_name=row["original_name"],
        stored_name=row["stored_name"],
        path=str(new_path),
        mime_type=row["mime_type"],
        size_bytes=row["size_bytes"],
        duration=row["duration"],
        width=row["width"],
        height=row["height"],
        fps=row["fps"],
        video_codec=row["video_codec"],
        audio_codec=row["audio_codec"],
        has_audio=row["has_audio"],
        thumbnail_path=thumbnail,
    )

    asset = Asset(
        id=asset_row["id"],
        path=new_path,
        duration=float(asset_row["duration"] or 0.0),
        has_audio=bool(asset_row["has_audio"]),
        width=int(asset_row["width"] or 0),
        height=int(asset_row["height"] or 0),
    )
    try:
        analysis = {asset.id: media.get_analysis(asset.id, asset.path)}
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Could not measure the video for the reel: {exc}") from exc

    state = EditState(segments=[Segment(asset_id=asset.id, start=0.0, end=asset.duration)])
    try:
        operations = parse_operations([{"type": "keep_highlights", "target_duration": payload.target_duration}])
        reel_state, steps = apply_operations(state, operations, {asset.id: asset}, analysis)
    except OperationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    reel_state.export = ExportSettings(
        format="mp4",
        resolution=payload.resolution,
        aspect=payload.aspect,
        fps=30,
        quality="high",
        fit="crop",
        burn_captions=payload.captions,
    )
    db().push_edit_state(reel["id"], reel_state.model_dump_json(), "auto reel")
    db().log_activity("reels.create", f"{payload.target_duration:.0f}s {payload.aspect}", reel["id"])

    project = _project(reel["id"])
    view = _view(project, reel_state)
    return {
        "reel": {
            "project_id": reel["id"],
            "name": reel["name"],
            "aspect": payload.aspect,
            "resolution": payload.resolution,
            "duration": view["total_duration"],
            "segments": len(view["segments"]),
            "captions": payload.captions,
            "source_project_id": project_id,
        },
        "steps": steps,
        "edit": view,
        "analysis": {
            "silences": len(analysis[asset.id].get("silences") or []),
            "scenes": len(analysis[asset.id].get("scenes") or []),
        },
    }
