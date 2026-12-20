"""Captions API: transcribe on this machine, edit the cues, download SRT/VTT.

Transcription runs as a normal background job, so it shows real progress and can
be cancelled like an export. Nothing is uploaded anywhere.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from ..config import SETTINGS
from ..database import utcnow
from ..video import captions as cap
from ..video.analyzer import probe
from .deps import db
from .editing import _assets, _project, job_manager

router = APIRouter(tags=["captions"])
log = logging.getLogger(__name__)


class TranscribeRequest(BaseModel):
    asset_id: str | None = None
    language: str | None = Field(default=None, max_length=12)
    model: str = Field(default="base", max_length=40)


class CueIn(BaseModel):
    start: float = Field(ge=0.0)
    end: float = Field(ge=0.0)
    text: str = Field(default="", max_length=2000)


class StyleIn(BaseModel):
    font: str = Field(default="Almarai", max_length=80)
    size: int = Field(default=44, ge=12, le=160)
    color: str = Field(default="#FFFFFF", max_length=9)
    outline_color: str = Field(default="#000000", max_length=9)
    outline: float = Field(default=2.2, ge=0.0, le=8.0)
    shadow: float = Field(default=0.8, ge=0.0, le=8.0)
    bold: bool = True
    position: str = Field(default="bottom", pattern="^(bottom|middle|top)$")
    margin_v: int = Field(default=64, ge=0, le=600)
    background: bool = False


class TrackUpdate(BaseModel):
    cues: list[CueIn] = Field(default_factory=list, max_length=5000)
    style: StyleIn | None = None
    language: str | None = Field(default=None, max_length=12)


def _track(project_id: str) -> cap.CaptionTrack | None:
    raw = db().get_captions(project_id)
    if not raw:
        return None
    try:
        return cap.CaptionTrack.model_validate_json(raw)
    except Exception:
        return None


def _payload(track: cap.CaptionTrack | None) -> dict[str, Any]:
    if track is None:
        return {"captions": None}
    return {"captions": {**track.model_dump(), "summary": cap.summarise(track)}}


@router.get("/projects/{project_id}/captions")
def get_captions(project_id: str) -> dict:
    _project(project_id)
    return _payload(_track(project_id))


@router.put("/projects/{project_id}/captions")
def save_captions(project_id: str, payload: TrackUpdate) -> dict:
    _project(project_id)
    track = _track(project_id) or cap.CaptionTrack(created_at=utcnow())
    cues = []
    for cue in payload.cues:
        if cue.end <= cue.start:
            raise HTTPException(status_code=400, detail=f"Line '{cue.text[:40]}' ends before it starts.")
        cues.append(cap.Cue(start=round(cue.start, 3), end=round(cue.end, 3), text=cue.text))
    track.cues = cues
    if payload.style is not None:
        track.style = cap.CaptionStyle(**payload.style.model_dump())
    if payload.language:
        track.language = payload.language
    db().save_captions(project_id, track.model_dump_json())
    db().log_activity("captions.save", f"{len(cues)} lines", project_id)
    return _payload(track)


@router.delete("/projects/{project_id}/captions")
def clear_captions(project_id: str) -> dict:
    _project(project_id)
    db().delete_captions(project_id)
    db().log_activity("captions.clear", "captions removed", project_id)
    return {"cleared": True}


@router.get("/projects/{project_id}/captions.srt", response_class=PlainTextResponse)
def download_srt(project_id: str) -> PlainTextResponse:
    project = _project(project_id)
    track = _track(project_id)
    if track is None or not track.cues:
        raise HTTPException(status_code=404, detail="This project has no captions yet.")
    name = "".join(ch for ch in project["name"] if ch.isalnum() or ch in " -_")[:60].strip() or "captions"
    return PlainTextResponse(
        cap.to_srt(track),
        media_type="application/x-subrip; charset=utf-8",
        headers={"content-disposition": f'attachment; filename="{name}.srt"'},
    )


@router.get("/projects/{project_id}/captions.vtt", response_class=PlainTextResponse)
def download_vtt(project_id: str) -> PlainTextResponse:
    _project(project_id)
    track = _track(project_id)
    if track is None or not track.cues:
        raise HTTPException(status_code=404, detail="This project has no captions yet.")
    return PlainTextResponse(cap.to_vtt(track), media_type="text/vtt; charset=utf-8")


@router.post("/projects/{project_id}/transcribe", status_code=202)
def start_transcription(project_id: str, payload: TranscribeRequest) -> dict:
    project = _project(project_id)
    assets = _assets(project)
    if not assets:
        raise HTTPException(status_code=400, detail="Upload a video with audio first: there is nothing to transcribe.")

    asset_id = payload.asset_id
    if asset_id is None:
        # the first video that actually has sound
        asset_id = next((row["id"] for row in project.get("assets", []) if row["kind"] == "video" and row["has_audio"]), None)
        if asset_id is None:
            raise HTTPException(status_code=400, detail="None of this project's videos has an audio track.")
    asset = assets.get(asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="That video is not in this project.")

    ok, reason = cap.transcription_available()
    if not ok:
        raise HTTPException(status_code=503, detail=reason)

    job = db().create_job(
        project_id,
        "transcribe",
        {"asset_id": asset_id, "language": payload.language, "model": payload.model},
        output_name=f"{asset.path.stem}.srt",
    )
    project_row = project

    def runner(progress, cancel) -> dict[str, Any]:
        info = probe(asset.path)
        track = cap.transcribe(
            asset.path,
            model_name=payload.model,
            language=payload.language,
            duration=info["duration"],
            progress=progress,
            cancel=cancel,
        )
        track.source_asset_id = asset_id
        track.created_at = utcnow()
        progress(0.98, "saving")
        db().save_captions(project_id, track.model_dump_json())
        srt_path = SETTINGS.storage_dir / "captions" / f"{project_row['id']}.srt"
        cap.write_srt(srt_path, track)
        db().log_activity("captions.transcribe", f"{len(track.cues)} lines ({track.model})", project_id)
        return {"cues": len(track.cues), "language": track.language, "srt_path": str(srt_path), "output_path": str(srt_path)}

    job_manager().submit(job["id"], runner)
    return {"job": job}
