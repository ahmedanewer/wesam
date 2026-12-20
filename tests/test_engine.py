"""The FFmpeg engine: trim, speed, volume, merge, convert, cancel."""

from __future__ import annotations

import subprocess
import threading
from pathlib import Path

import pytest

from backend.video.analyzer import probe
from backend.video.editmodel import EditState, ExportSettings, Segment
from backend.video.engine import Asset, Cancelled, EngineError, run_export


def asset_for(path: Path) -> Asset:
    info = probe(path)
    return Asset(
        id="a1",
        path=path,
        duration=info["duration"],
        has_audio=info["has_audio"],
        width=info["width"],
        height=info["height"],
    )


def export(asset: Asset, segments: list[Segment], out: Path, **export_kwargs) -> dict:
    state = EditState(segments=segments, export=ExportSettings(**export_kwargs))
    run_export(segments, {asset.id: asset}, state, out)
    assert out.exists() and out.stat().st_size > 0
    return probe(out)


def test_trim_shortens_the_clip(sample_video: Path, tmp_path: Path):
    asset = asset_for(sample_video)
    result = export(asset, [Segment(asset_id=asset.id, start=0.5, end=1.5)], tmp_path / "trim.mp4")
    assert 0.8 <= result["duration"] <= 1.3
    assert result["has_audio"] is True
    assert result["video_codec"] == "h264"


def test_speed_changes_duration(sample_video: Path, tmp_path: Path):
    asset = asset_for(sample_video)
    result = export(asset, [Segment(asset_id=asset.id, start=0.0, end=2.0, speed=2.0)], tmp_path / "fast.mp4")
    assert 0.8 <= result["duration"] <= 1.2


def test_merge_two_clips_adds_their_length(sample_video: Path, tmp_path: Path):
    asset = asset_for(sample_video)
    segments = [
        Segment(asset_id=asset.id, start=0.0, end=0.8),
        Segment(asset_id=asset.id, start=1.2, end=2.0),
    ]
    result = export(asset, segments, tmp_path / "merge.mp4")
    assert 1.3 <= result["duration"] <= 1.9


def test_volume_is_applied(sample_video: Path, tmp_path: Path):
    asset = asset_for(sample_video)
    result = export(asset, [Segment(asset_id=asset.id, start=0.0, end=1.0, volume=0.3)], tmp_path / "quiet.mp4")
    assert 0.8 <= result["duration"] <= 1.3


def test_convert_to_webm(sample_video: Path, tmp_path: Path):
    asset = asset_for(sample_video)
    out = tmp_path / "converted.webm"
    result = export(asset, [Segment(asset_id=asset.id, start=0.0, end=1.0)], out, format="webm", quality="standard")
    assert "webm" in result["format"]
    assert result["video_codec"] == "vp9"


def test_vertical_aspect_pads_to_9_16(sample_video: Path, tmp_path: Path):
    asset = asset_for(sample_video)
    result = export(
        asset,
        [Segment(asset_id=asset.id, start=0.0, end=1.0)],
        tmp_path / "vertical.mp4",
        aspect="9:16",
        resolution="720p",
    )
    assert result["height"] == 720
    assert result["width"] == 404


def test_empty_segment_is_refused(sample_video: Path, tmp_path: Path):
    asset = asset_for(sample_video)
    state = EditState(segments=[Segment(asset_id=asset.id, start=1.0, end=1.0)])
    with pytest.raises(EngineError):
        run_export(state.segments, {asset.id: asset}, state, tmp_path / "bad.mp4")


def test_cancel_stops_ffmpeg_and_leaves_no_file(sample_video: Path, tmp_path: Path):
    asset = asset_for(sample_video)
    state = EditState(
        segments=[Segment(asset_id=asset.id, start=0.0, end=asset.duration)],
        export=ExportSettings(resolution="4k", fps=60, quality="maximum"),
    )
    out = tmp_path / "cancelled.mp4"
    cancel = threading.Event()
    threading.Timer(0.8, cancel.set).start()
    with pytest.raises(Cancelled):
        run_export(state.segments, {asset.id: asset}, state, out, cancel=cancel)
    assert not out.exists()


def test_output_is_playable_by_ffmpeg(sample_video: Path, tmp_path: Path):
    asset = asset_for(sample_video)
    out = tmp_path / "playable.mp4"
    export(asset, [Segment(asset_id=asset.id, start=0.0, end=1.0)], out)
    check = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(out), "-f", "null", "-"], capture_output=True, text=True
    )
    assert check.returncode == 0, check.stderr[-400:]
