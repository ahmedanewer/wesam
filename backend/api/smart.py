"""Smart cuts: real media analysis (silence, black frames, scenes, repeats) that
proposes cut operations, shows them for review, and applies them only on confirm.

Nothing here invents data: every proposal comes from FFmpeg measuring the actual
files, and every applied cut is stored as a revision so it can be undone.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..ai.operations import OperationError, apply_operations, parse_operations
from ..video import analysis as media
from ..video.editmodel import EditState
from ..video.engine import Asset
from .deps import db
from .editing import _assets, _load_state, _project, _save_state, _validate, _view

router = APIRouter(tags=["smart"])
log = logging.getLogger(__name__)

KINDS = ("silences", "black", "repeats", "highlights", "scenes")

LABELS = {
    "silences": "remove silences",
    "black": "remove black stretches",
    "repeats": "remove repeated shots",
    "highlights": "keep the strongest moments",
    "scenes": "split at scene changes",
}


class AnalysisRequest(BaseModel):
    refresh: bool = False


class SmartRequest(BaseModel):
    kind: str
    segment_id: str | None = None
    target_duration: float | None = Field(default=None, gt=0.0, le=3600.0)
    padding: float = Field(default=0.12, ge=0.0, le=0.5)
    similarity: float = Field(default=0.94, ge=0.5, le=1.0)


def _span_seconds(rows: list[dict] | None) -> float:
    """Total seconds covered by start/end ranges (FFmpeg does not always give a duration)."""
    total = 0.0
    for row in rows or []:
        start = float(row.get("start") or 0.0)
        end = row.get("end")
        total += max(0.0, float(end) - start) if end is not None else 0.0
    return round(total, 2)


def _facts(data: dict[str, Any]) -> dict[str, Any]:
    """The parts of an analysis result the UI needs, without the raw arrays."""
    if data.get("error"):
        return {"error": data["error"], "duration": data.get("duration")}
    energy = data.get("energy") or []
    return {
        "duration": round(float(data.get("duration") or 0.0), 3),
        "silences": len(data.get("silences") or []),
        "silence_seconds": _span_seconds(data.get("silences")),
        "scenes": len(data.get("scenes") or []),
        "black": len(data.get("black") or []),
        "black_seconds": _span_seconds(data.get("black")),
        # the energy envelope is one value per half second
        "speech_seconds": round(sum(1 for value in energy if value > 0.08) * 0.5, 1),
        "analysed_at": data.get("analysed_at"),
    }


def _project_analysis(project_id: str, refresh: bool = False) -> dict[str, dict]:
    project = _project(project_id)
    assets = _assets(project)
    if not assets:
        raise HTTPException(status_code=400, detail="Upload a video first: there is nothing to analyse.")
    results = media.analyse_assets(assets, refresh=refresh)
    failed = [f"{asset_id}: {data.get('error')}" for asset_id, data in results.items() if data.get("error")]
    if len(failed) == len(results):
        raise HTTPException(status_code=422, detail="Analysis failed. " + " | ".join(failed))
    return results


def _operation_for(payload: SmartRequest, state: EditState) -> dict[str, Any]:
    if payload.kind not in KINDS:
        raise HTTPException(status_code=400, detail=f"Unknown smart cut: {payload.kind}. Try one of {', '.join(KINDS)}.")
    if payload.kind == "highlights":
        if not payload.target_duration:
            raise HTTPException(status_code=400, detail="Tell me how long the highlights should be, in seconds.")
        return {"type": "keep_highlights", "target_duration": float(payload.target_duration), "segment_id": payload.segment_id}
    if payload.kind == "scenes":
        segment_id = payload.segment_id
        if not segment_id:
            if len(state.segments) == 1:
                segment_id = state.segments[0].id
            else:
                raise HTTPException(status_code=400, detail="Pick which clip to split at its scene changes.")
        return {"type": "split_at_scenes", "segment_id": segment_id}
    if payload.kind == "silences":
        return {"type": "remove_silences", "segment_id": payload.segment_id, "padding": payload.padding}
    if payload.kind == "black":
        return {"type": "remove_black_frames", "segment_id": payload.segment_id}
    return {"type": "remove_repeated_shots", "segment_id": payload.segment_id, "similarity": payload.similarity}


def _removed_ranges(before: EditState, after: EditState, assets: dict[str, Asset]) -> list[dict[str, Any]]:
    """Source ranges that leave the cut: the old clips minus whatever is still used."""
    def span(segment) -> tuple[float, float]:
        asset = assets.get(segment.asset_id)
        end = segment.resolved_end(asset.duration) if asset else (segment.end or 0.0)
        return segment.start, end

    kept: dict[str, list[tuple[float, float]]] = {}
    for segment in after.segments:
        kept.setdefault(segment.asset_id, []).append(span(segment))

    removed: list[dict[str, Any]] = []
    for segment in before.segments:
        spans = [span(segment)]
        for kept_start, kept_end in kept.get(segment.asset_id, []):
            next_spans: list[tuple[float, float]] = []
            for start, end in spans:
                if kept_end <= start + 0.01 or kept_start >= end - 0.01:
                    next_spans.append((start, end))
                    continue
                if kept_start > start + 0.01:
                    next_spans.append((start, kept_start))
                if kept_end < end - 0.01:
                    next_spans.append((kept_end, end))
            spans = next_spans
        for start, end in spans:
            if end - start > 0.05:
                removed.append(
                    {
                        "asset_id": segment.asset_id,
                        "start": round(start, 2),
                        "end": round(end, 2),
                        "duration": round(end - start, 2),
                    }
                )
    removed.sort(key=lambda row: (row["asset_id"], row["start"]))
    return removed


def _build(project_id: str, payload: SmartRequest, apply_now: bool) -> dict[str, Any]:
    project = _project(project_id)
    assets = _assets(project)
    if not assets:
        raise HTTPException(status_code=400, detail="Upload a video first: the smart cuts work on the project's media.")
    state = _load_state(project_id)
    if not state.segments:
        raise HTTPException(status_code=400, detail="Add a clip to the edit list first: smart cuts change clips that are already there.")

    analysis = media.analyse_assets(assets)
    failed = [f"{data['error']}" for data in analysis.values() if data.get("error")]
    if failed and len(failed) == len(analysis):
        raise HTTPException(status_code=422, detail="Analysis failed. " + " | ".join(failed[:3]))

    raw = _operation_for(payload, state)
    try:
        operations = parse_operations([raw])
        proposed, steps = apply_operations(state, operations, assets, analysis)
    except OperationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    durations = {asset_id: asset.duration for asset_id, asset in assets.items()}
    before = round(state.total_duration(durations), 2)
    after = round(proposed.total_duration(durations), 2)
    removed = _removed_ranges(state, proposed, assets)
    result = {
        "kind": payload.kind,
        "label": LABELS[payload.kind],
        "operations": [raw],
        "steps": steps,
        "before": before,
        "after": after,
        "removed": removed,
        "segments_before": len(state.segments),
        "segments_after": len(proposed.segments),
        "analysis": {asset_id: _facts(data) for asset_id, data in analysis.items()},
        "applied": False,
    }

    if not apply_now:
        return result

    if abs(after - before) < 0.01 and len(proposed.segments) == len(state.segments):
        raise HTTPException(status_code=409, detail="Nothing to change: this clip has no matching material to cut.")

    _validate(proposed, assets)
    _save_state(project_id, proposed, f"smart: {LABELS[payload.kind]}")
    db().log_activity("smart.apply", f"{LABELS[payload.kind]} ({before:.1f}s → {after:.1f}s)", project_id)
    result["applied"] = True
    result["edit"] = _view(project, proposed)
    return result


@router.get("/assets/{asset_id}/analysis")
def asset_analysis(asset_id: str, refresh: bool = False) -> dict:
    row = db().get_asset(asset_id)
    if not row:
        raise HTTPException(status_code=404, detail="That file is not in any project.")
    if row["kind"] != "video":
        raise HTTPException(status_code=400, detail="Only video files can be analysed.")
    try:
        data = media.get_analysis(asset_id, row["path"], refresh=refresh)
    except Exception as exc:  # FFmpeg's own message, surfaced as-is
        raise HTTPException(status_code=422, detail=f"Analysis failed: {exc}") from exc
    return {"asset_id": asset_id, "facts": _facts(data), "analysis": data}


@router.post("/projects/{project_id}/analysis")
def project_analysis(project_id: str, payload: AnalysisRequest) -> dict:
    results = _project_analysis(project_id, refresh=payload.refresh)
    return {
        "assets": {asset_id: _facts(data) for asset_id, data in results.items()},
        "summary": media.summarise(results),
    }


@router.post("/projects/{project_id}/smart/preview")
def smart_preview(project_id: str, payload: SmartRequest) -> dict:
    return _build(project_id, payload, apply_now=False)


@router.post("/projects/{project_id}/smart/apply")
def smart_apply(project_id: str, payload: SmartRequest) -> dict:
    return _build(project_id, payload, apply_now=True)
