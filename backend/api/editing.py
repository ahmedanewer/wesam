"""Editing operations and export jobs.

The edit document (segments + export settings) is stored with the project, so
an edit survives a restart. Every operation is a real change to that document;
an export renders it with FFmpeg into storage/exports and never touches the
uploaded file.
"""

from __future__ import annotations

import json
import re
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..config import SETTINGS
from ..database import utcnow
from ..jobs import JobManager
from ..video.editmodel import EditState, ExportSettings, Segment, TextOverlay, new_segment_id
from ..video import captions as caption_tools
from ..video.engine import Asset, run_export
from .deps import db

router = APIRouter(tags=["editing"])

_manager: JobManager | None = None


def job_manager() -> JobManager:
    global _manager
    if _manager is None:
        _manager = JobManager(db(), workers=1)
        _manager.recover()
    return _manager


class SegmentCreate(BaseModel):
    asset_id: str
    start: float = Field(default=0.0, ge=0.0)
    end: float | None = Field(default=None, ge=0.0)


class SegmentPatch(BaseModel):
    start: float | None = Field(default=None, ge=0.0)
    end: float | None = Field(default=None, ge=0.0)
    speed: float | None = Field(default=None, ge=0.25, le=4.0)
    volume: float | None = Field(default=None, ge=0.0, le=2.0)


class SplitRequest(BaseModel):
    at: float = Field(gt=0.0)


class ReorderRequest(BaseModel):
    order: list[str]


def _project(project_id: str) -> dict[str, Any]:
    project = db().get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def _assets(project: dict[str, Any]) -> dict[str, Asset]:
    result: dict[str, Asset] = {}
    for row in project.get("assets", []):
        if row["kind"] != "video":
            continue
        result[row["id"]] = Asset(
            id=row["id"],
            path=Path(row["path"]),
            duration=float(row["duration"] or 0.0),
            has_audio=bool(row["has_audio"]),
            width=int(row["width"] or 0),
            height=int(row["height"] or 0),
        )
    return result


def _durations(assets: dict[str, Asset]) -> dict[str, float]:
    return {asset_id: asset.duration for asset_id, asset in assets.items()}


def _load_state(project_id: str) -> EditState:
    raw = db().get_edit_json(project_id)
    if not raw:
        return EditState()
    try:
        return EditState.model_validate_json(raw)
    except Exception:
        return EditState()


def _save_state(project_id: str, state: EditState, label: str = "edit") -> None:
    """Store the new state as a revision so every edit can be undone."""
    db().push_edit_state(project_id, state.model_dump_json(), label)


def _validate(state: EditState, assets: dict[str, Asset]) -> None:
    for index, segment in enumerate(state.segments, start=1):
        asset = assets.get(segment.asset_id)
        if asset is None:
            raise HTTPException(status_code=400, detail=f"Clip {index} points at a video that is not in this project.")
        end = segment.resolved_end(asset.duration)
        if end - segment.start < 0.05:
            raise HTTPException(
                status_code=400,
                detail=f"Clip {index} is empty: start {segment.start:.2f}s, end {end:.2f}s (source is {asset.duration:.2f}s).",
            )
        if segment.start >= asset.duration:
            raise HTTPException(status_code=400, detail=f"Clip {index} starts after the end of its video.")


def _view(project: dict[str, Any], state: EditState) -> dict[str, Any]:
    assets = _assets(project)
    durations = _durations(assets)
    names = {row["id"]: row["original_name"] for row in project.get("assets", [])}
    offset = 0.0
    segments = []
    for segment in state.segments:
        asset = assets.get(segment.asset_id)
        source_duration = segment.source_duration(asset.duration) if asset else 0.0
        output_duration = segment.output_duration(asset.duration) if asset else 0.0
        segments.append(
            {
                **segment.model_dump(),
                "end": segment.resolved_end(asset.duration) if asset else segment.end,
                "asset_name": names.get(segment.asset_id, "missing file"),
                "source_duration": round(source_duration, 3),
                "output_duration": round(output_duration, 3),
                "offset": round(offset, 3),
                "missing": asset is None,
            }
        )
        offset += output_duration
    first = next((a for a in assets.values()), None)
    width, height = state.target_size(first.width if first else 0, first.height if first else 0)
    return {
        "segments": segments,
        "export": state.export.model_dump(),
        "audio": state.audio.model_dump(),
        "overlays": [overlay.model_dump() for overlay in state.overlays],
        "total_duration": round(offset, 3),
        "target_width": width,
        "target_height": height,
        "estimated_bytes": state.estimated_bytes(durations, first.width if first else 0, first.height if first else 0),
        "videos": [
            {"id": asset.id, "name": names.get(asset.id, ""), "duration": round(asset.duration, 3)}
            for asset in assets.values()
        ],
    }


@router.get("/projects/{project_id}/edit")
def get_edit(project_id: str) -> dict:
    project = _project(project_id)
    state = _load_state(project_id)
    return {
        "edit": _view(project, state),
        "jobs": db().list_jobs(project_id, limit=10),
        "can_undo": db().can_undo(project_id),
        "can_redo": db().can_redo(project_id),
        "history": db().edit_history(project_id, limit=12),
    }


@router.post("/projects/{project_id}/undo")
def undo(project_id: str) -> dict:
    project = _project(project_id)
    if db().undo_edit(project_id) is None:
        raise HTTPException(status_code=409, detail="There is nothing to undo in this project.")
    state = _load_state(project_id)
    db().log_activity("edit.undo", "", project_id)
    return {
        "edit": _view(project, state),
        "can_undo": db().can_undo(project_id),
        "can_redo": db().can_redo(project_id),
        "history": db().edit_history(project_id, limit=12),
    }


@router.post("/projects/{project_id}/redo")
def redo(project_id: str) -> dict:
    project = _project(project_id)
    if db().redo_edit(project_id) is None:
        raise HTTPException(status_code=409, detail="There is nothing to redo in this project.")
    state = _load_state(project_id)
    db().log_activity("edit.redo", "", project_id)
    return {
        "edit": _view(project, state),
        "can_undo": db().can_undo(project_id),
        "can_redo": db().can_redo(project_id),
        "history": db().edit_history(project_id, limit=12),
    }


@router.get("/projects/{project_id}/history")
def history(project_id: str) -> dict:
    _project(project_id)
    return {
        "history": db().edit_history(project_id, limit=40),
        "can_undo": db().can_undo(project_id),
        "can_redo": db().can_redo(project_id),
    }


@router.put("/projects/{project_id}/edit")
def put_edit(project_id: str, state: EditState) -> dict:
    project = _project(project_id)
    _validate(state, _assets(project))
    _save_state(project_id, state, "save edit list")
    db().log_activity("edit.save", f"{len(state.segments)} clip(s)", project_id)
    return {"edit": _view(project, state)}


@router.post("/projects/{project_id}/edit/segments", status_code=201)
def add_segment(project_id: str, payload: SegmentCreate) -> dict:
    project = _project(project_id)
    assets = _assets(project)
    asset = assets.get(payload.asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="That video is not part of this project.")
    end = payload.end if payload.end is not None else asset.duration
    if end - payload.start < 0.05:
        raise HTTPException(status_code=400, detail="The clip would be empty. Choose an end after the start.")
    state = _load_state(project_id)
    state.segments.append(Segment(id=new_segment_id(), asset_id=asset.id, start=payload.start, end=min(end, asset.duration)))
    _validate(state, assets)
    _save_state(project_id, state, f"add clip {payload.start:.1f}-{min(end, asset.duration):.1f}s")
    db().log_activity("edit.add_clip", f"{asset.id} {payload.start:.2f}-{min(end, asset.duration):.2f}", project_id)
    return {"edit": _view(project, state)}


@router.patch("/projects/{project_id}/edit/segments/{segment_id}")
def patch_segment(project_id: str, segment_id: str, payload: SegmentPatch) -> dict:
    project = _project(project_id)
    assets = _assets(project)
    state = _load_state(project_id)
    segment = next((s for s in state.segments if s.id == segment_id), None)
    if segment is None:
        raise HTTPException(status_code=404, detail="Clip not found in the edit list.")
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(segment, key, value)
    _validate(state, assets)
    _save_state(project_id, state, "trim clip")
    db().log_activity("edit.trim" if {"start", "end"} & set(data) else "edit.adjust", segment_id, project_id)
    return {"edit": _view(project, state)}


@router.delete("/projects/{project_id}/edit/segments/{segment_id}")
def delete_segment(project_id: str, segment_id: str) -> dict:
    project = _project(project_id)
    state = _load_state(project_id)
    before = len(state.segments)
    state.segments = [s for s in state.segments if s.id != segment_id]
    if len(state.segments) == before:
        raise HTTPException(status_code=404, detail="Clip not found in the edit list.")
    _save_state(project_id, state, "remove clip")
    db().log_activity("edit.remove_clip", segment_id, project_id)
    return {"edit": _view(project, state)}


@router.post("/projects/{project_id}/edit/segments/{segment_id}/split")
def split_segment(project_id: str, segment_id: str, payload: SplitRequest) -> dict:
    project = _project(project_id)
    assets = _assets(project)
    state = _load_state(project_id)
    index = next((i for i, s in enumerate(state.segments) if s.id == segment_id), None)
    if index is None:
        raise HTTPException(status_code=404, detail="Clip not found in the edit list.")
    segment = state.segments[index]
    asset = assets.get(segment.asset_id)
    end = segment.resolved_end(asset.duration) if asset else segment.end
    if end is None or not (segment.start + 0.05 < payload.at < end - 0.05):
        raise HTTPException(status_code=400, detail="The split point must be inside the clip, not at its edges.")
    first = segment.model_copy(update={"id": new_segment_id(), "end": payload.at})
    second = segment.model_copy(update={"id": new_segment_id(), "start": payload.at})
    state.segments[index : index + 1] = [first, second]
    _validate(state, assets)
    _save_state(project_id, state, f"split at {payload.at:.1f}s")
    db().log_activity("edit.split", f"{segment_id} at {payload.at:.2f}s", project_id)
    return {"edit": _view(project, state)}


@router.post("/projects/{project_id}/edit/reorder")
def reorder(project_id: str, payload: ReorderRequest) -> dict:
    project = _project(project_id)
    state = _load_state(project_id)
    if sorted(payload.order) != sorted(s.id for s in state.segments):
        raise HTTPException(status_code=400, detail="The new order must contain every clip exactly once.")
    by_id = {s.id: s for s in state.segments}
    state.segments = [by_id[segment_id] for segment_id in payload.order]
    _save_state(project_id, state, "reorder clips")
    db().log_activity("edit.reorder", f"{len(payload.order)} clip(s)", project_id)
    return {"edit": _view(project, state)}


class AudioUpdate(BaseModel):
    denoise: bool | None = None
    denoise_strength: int | None = Field(default=None, ge=1, le=40)
    normalize: bool | None = None
    music_asset_id: str | None = None
    music_volume: float | None = Field(default=None, ge=0.0, le=1.5)
    music_ducking: bool | None = None
    music_fade_in: float | None = Field(default=None, ge=0.0, le=10.0)
    music_fade_out: float | None = Field(default=None, ge=0.0, le=10.0)


class OverlayIn(BaseModel):
    id: str | None = None
    text: str = Field(default="", max_length=400)
    start: float = Field(default=0.0, ge=0.0)
    end: float = Field(default=3.0, ge=0.0)
    position: str = Field(default="top", pattern="^(bottom|middle|top)$")
    size: int = Field(default=56, ge=12, le=160)
    color: str = Field(default="#FFFFFF", max_length=9)
    background: bool = True


class OverlaysUpdate(BaseModel):
    overlays: list[OverlayIn] = Field(default_factory=list, max_length=200)


@router.put("/projects/{project_id}/edit/overlays")
def update_overlays(project_id: str, payload: OverlaysUpdate) -> dict:
    project = _project(project_id)
    state = _load_state(project_id)
    overlays = []
    for item in payload.overlays:
        if not item.text.strip():
            continue
        if item.end <= item.start:
            raise HTTPException(status_code=400, detail=f"The text '{item.text[:30]}' ends before it starts.")
        overlays.append(
            TextOverlay(
                id=item.id or f"ovl_{uuid.uuid4().hex[:8]}",
                text=item.text.strip(),
                start=round(item.start, 3),
                end=round(item.end, 3),
                position=item.position,
                size=item.size,
                color=item.color,
                background=item.background,
            )
        )
    state.overlays = overlays
    _save_state(project_id, state, "text overlays")
    db().log_activity("edit.overlays", f"{len(overlays)} overlay(s)", project_id)
    return {"edit": _view(project, state)}


class TransitionIn(BaseModel):
    segment_id: str
    transition: str = Field(default="fade", pattern="^(none|fade)$")
    duration: float = Field(default=0.5, ge=0.0, le=3.0)


@router.put("/projects/{project_id}/edit/transitions")
def update_transition(project_id: str, payload: TransitionIn) -> dict:
    project = _project(project_id)
    state = _load_state(project_id)
    segment = next((s for s in state.segments if s.id == payload.segment_id), None)
    if segment is None:
        raise HTTPException(status_code=404, detail="That clip is not in the edit list.")
    segment.transition = payload.transition
    segment.transition_duration = payload.duration
    _save_state(project_id, state, f"transition: {payload.transition}")
    db().log_activity("edit.transition", f"{payload.transition} {payload.duration:.2f}s", project_id)
    return {"edit": _view(project, state)}


@router.put("/projects/{project_id}/edit/audio")
def update_audio(project_id: str, payload: AudioUpdate) -> dict:
    project = _project(project_id)
    state = _load_state(project_id)
    patch = payload.model_dump(exclude_unset=True)
    if "music_asset_id" in patch and patch["music_asset_id"]:
        row = next((a for a in project.get("assets", []) if a["id"] == patch["music_asset_id"]), None)
        if row is None:
            raise HTTPException(status_code=404, detail="That music file is not in this project.")
        if not row["has_audio"]:
            raise HTTPException(status_code=400, detail="That file has no audio track to use as music.")
    state.audio = state.audio.model_copy(update=patch)
    _save_state(project_id, state, "audio settings")
    db().log_activity("edit.audio", ", ".join(f"{k}={v}" for k, v in patch.items())[:160], project_id)
    return {"edit": _view(project, state)}


@router.put("/projects/{project_id}/edit/export")
def put_export_settings(project_id: str, payload: ExportSettings) -> dict:
    project = _project(project_id)
    state = _load_state(project_id)
    state.export = payload
    _save_state(project_id, state, "export settings")
    return {"edit": _view(project, state)}


def _safe_name(name: str) -> str:
    cleaned = re.sub(r"[^\w\-. \u0600-\u06FF]", "_", name).strip() or "export"
    return cleaned[:80]


@router.post("/projects/{project_id}/export", status_code=202)
def start_export(project_id: str) -> dict:
    project = _project(project_id)
    assets = _assets(project)
    state = _load_state(project_id)
    if not state.segments:
        raise HTTPException(
            status_code=400,
            detail="The edit list is empty. Add at least one clip before exporting.",
        )
    _validate(state, assets)

    extension = state.export.format
    output_name = f"{_safe_name(project['name'])}.{extension}"
    out_dir = SETTINGS.exports_dir / project_id
    out_dir.mkdir(parents=True, exist_ok=True)
    music: Asset | None = None
    if state.audio.music_asset_id:
        row = next((a for a in project.get("assets", []) if a["id"] == state.audio.music_asset_id), None)
        if row is None:
            raise HTTPException(
                status_code=400,
                detail="The music track is no longer in this project. Pick another one in the audio panel.",
            )
        music = Asset(
            id=row["id"],
            path=Path(row["path"]),
            duration=float(row["duration"] or 0.0),
            has_audio=True,
            width=0,
            height=0,
        )

    subtitle_path: Path | None = None
    fonts_dir: Path | None = None
    overlays = [overlay.model_dump() for overlay in state.overlays]
    if state.export.burn_captions or overlays:
        raw = db().get_captions(project_id)
        track = None
        if raw:
            try:
                track = caption_tools.CaptionTrack.model_validate_json(raw)
            except Exception:
                track = None
        if state.export.burn_captions and (track is None or not track.cues):
            raise HTTPException(
                status_code=400,
                detail="Burn-in is on but this project has no captions yet. Create the captions first, or turn burn-in off.",
            )
        if track is None:
            track = caption_tools.CaptionTrack()
        first = next(iter(assets.values()))
        width, height = state.target_size(first.width, first.height)
        fonts_dir = Path(__file__).resolve().parent.parent / "assets" / "fonts"
        subtitle_path = SETTINGS.temp_dir / f"{project_id}-{uuid.uuid4().hex[:8]}.ass"
        caption_tools.write_ass(subtitle_path, track, width, height, overlays or None)

    job = db().create_job(project_id, "export", state.model_dump(), output_name)
    out_path = out_dir / f"{job['id']}.{extension}"

    def runner(progress, cancel):
        progress(0.02, "preparing")
        try:
            run_export(
                state.segments,
                assets,
                state,
                out_path,
                progress=lambda value, stage: progress(0.04 + 0.95 * value, stage),
                cancel=cancel,
                subtitle_path=subtitle_path,
                fonts_dir=fonts_dir,
                music=music,
            )
        finally:
            if subtitle_path is not None:
                subtitle_path.unlink(missing_ok=True)
        db().log_activity("export.done", output_name, project_id)
        return {"output_path": str(out_path), "output_name": output_name}

    job_manager().submit(job["id"], runner)
    db().log_activity("export.start", f"{output_name} ({state.export.format})", project_id)
    return {"job": db().get_job(job["id"])}


def _job_payload(job: dict[str, Any]) -> dict[str, Any]:
    """A job with the facts the export centre shows: file, size, project name."""
    done = job.get("status") == "done"
    job["file_url"] = f"/api/jobs/{job['id']}/file" if done else None
    path = Path(job["output_path"]) if job.get("output_path") else None
    job["file_size"] = path.stat().st_size if path and path.exists() else 0
    project = db().get_project(job["project_id"]) if job.get("project_id") else None
    job["project_name"] = project["name"] if project else ""
    try:
        params = json.loads(job.get("params_json") or "{}")
    except Exception:
        params = {}
    export = params.get("export") if isinstance(params, dict) else None
    job["preset"] = export if isinstance(export, dict) else {}
    return job


@router.get("/jobs")
def list_jobs(project_id: str | None = None) -> dict:
    return {"jobs": [_job_payload(job) for job in db().list_jobs(project_id, limit=30)]}


@router.get("/jobs/{job_id}")
def get_job(job_id: str) -> dict:
    job = db().get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return _job_payload(job)


@router.post("/jobs/{job_id}/cancel")
def cancel_job(job_id: str) -> dict:
    job = db().get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["status"] in {"done", "failed", "cancelled"}:
        return {"cancelled": False, "job": job, "detail": f"This job already finished as {job['status']}."}
    stopped = job_manager().cancel(job_id)
    db().log_activity("export.cancel", job_id, job["project_id"])
    return {"cancelled": stopped, "job": db().get_job(job_id)}


@router.get("/jobs/{job_id}/file")
def download_job(job_id: str):
    from fastapi.responses import FileResponse

    job = db().get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["status"] != "done" or not job.get("output_path"):
        raise HTTPException(status_code=409, detail=f"This job is {job['status']}, there is no file yet.")
    path = Path(job["output_path"])
    if not path.exists():
        raise HTTPException(status_code=410, detail="The exported file is missing from disk.")
    media_type = {
        "mp4": "video/mp4",
        "mov": "video/quicktime",
        "webm": "video/webm",
    }.get(path.suffix.lstrip("."), "application/octet-stream")
    return FileResponse(path, media_type=media_type, filename=job.get("output_name") or path.name)


@router.delete("/jobs/{job_id}")
def delete_job(job_id: str) -> dict:
    job = db().get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["status"] == "running":
        raise HTTPException(status_code=409, detail="Stop the export before deleting it.")
    if job.get("output_path"):
        Path(job["output_path"]).unlink(missing_ok=True)
    db().delete_job(job_id)
    return {"deleted": True, "id": job_id}
