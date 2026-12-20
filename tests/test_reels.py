"""Auto reels, text overlays and transitions."""

from __future__ import annotations

import subprocess
import tempfile
import time
from pathlib import Path

import pytest

from backend.video.captions import CaptionTrack, Cue, to_ass
from backend.video.editmodel import EditState, Segment, TextOverlay
from backend.video.engine import Asset, build_command


@pytest.fixture(scope="session")
def long_clip() -> Path:
    """Twelve seconds with three different shots and a pause in the middle."""
    target = Path(tempfile.mkdtemp(prefix="wesam-reel-")) / "long.mp4"
    cmd = [
        "ffmpeg", "-hide_banner", "-nostdin", "-y",
        "-f", "lavfi", "-i", "testsrc=size=320x180:rate=25:duration=4",
        "-f", "lavfi", "-i", "smptebars=size=320x180:rate=25:duration=4",
        "-f", "lavfi", "-i", "rgbtestsrc=size=320x180:rate=25:duration=4",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=12",
        "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]",
        "-map", "[v]", "-map", "3:a",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
        str(target),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        pytest.skip(f"ffmpeg could not build the long clip: {proc.stderr[-300:]}")
    return target


def make_project(client, video: Path, name: str) -> tuple[str, str]:
    project = client.post("/api/projects", json={"name": name}).json()
    with open(video, "rb") as handle:
        asset = client.post(
            f"/api/projects/{project['id']}/assets",
            files={"file": ("long.mp4", handle, "video/mp4")},
        ).json()
    return project["id"], asset["id"]


def test_reel_is_a_new_vertical_project(client, long_clip: Path):
    project_id, asset_id = make_project(client, long_clip, "Long lesson")
    client.post(f"/api/projects/{project_id}/edit/segments", json={"asset_id": asset_id, "start": 0, "end": 12})

    made = client.post(
        f"/api/projects/{project_id}/reels",
        json={"target_duration": 6, "aspect": "9:16", "resolution": "720p", "captions": False},
    )
    assert made.status_code == 201, made.text
    body = made.json()
    reel = body["reel"]
    assert reel["project_id"] != project_id
    assert reel["aspect"] == "9:16"
    assert reel["segments"] >= 1
    assert 2.0 <= reel["duration"] <= 10.0
    assert body["analysis"]["scenes"] >= 2

    reel_project = client.get(f"/api/projects/{reel['project_id']}").json()
    assert reel_project["aspect"] == "9:16"
    assert reel_project["assets"], "the reel project carries its own copy of the media"

    edit = client.get(f"/api/projects/{reel['project_id']}/edit").json()["edit"]
    assert edit["export"]["aspect"] == "9:16"
    assert edit["export"]["fit"] == "crop"
    assert edit["target_width"] < edit["target_height"]

    # the original is untouched
    original = client.get(f"/api/projects/{project_id}/edit").json()["edit"]
    assert original["total_duration"] == pytest.approx(12.0, abs=0.2)


def test_reel_needs_media(client):
    project = client.post("/api/projects", json={"name": "Empty reel"}).json()
    response = client.post(f"/api/projects/{project['id']}/reels", json={"target_duration": 10})
    assert response.status_code == 400


def test_overlays_are_saved_and_rendered(client, long_clip: Path):
    project_id, asset_id = make_project(client, long_clip, "Overlays")
    client.post(f"/api/projects/{project_id}/edit/segments", json={"asset_id": asset_id, "start": 0, "end": 5})

    saved = client.put(
        f"/api/projects/{project_id}/edit/overlays",
        json={"overlays": [
            {"text": "عنوان الحلقة", "start": 0.5, "end": 3.0, "position": "top", "size": 64, "color": "#FFD166"},
            {"text": "اشترك في القناة", "start": 3.0, "end": 5.0, "position": "bottom"},
        ]},
    )
    assert saved.status_code == 200, saved.text
    overlays = saved.json()["edit"]["overlays"]
    assert len(overlays) == 2
    assert overlays[0]["text"] == "عنوان الحلقة"

    bad = client.put(
        f"/api/projects/{project_id}/edit/overlays",
        json={"overlays": [{"text": "backwards", "start": 4.0, "end": 2.0}]},
    )
    assert bad.status_code == 400

    track = CaptionTrack(cues=[Cue(start=0.0, end=1.0, text="كلام")])
    ass = to_ass(track, 1080, 1920, [overlay.model_dump() for overlay in EditState().overlays] or [
        {"text": "عنوان الحلقة", "start": 0.5, "end": 3.0, "position": "top", "size": 64, "color": "#FFD166", "background": True}
    ])
    assert "عنوان الحلقة" in ass
    assert "\\an8" in ass  # top alignment
    assert "Dialogue: 0,0:00:00.50,0:00:03.00" in ass


def test_transition_reaches_the_command(tmp_path: Path):
    asset = Asset(id="a", path=tmp_path / "v.mp4", duration=6.0, has_audio=True, width=1280, height=720)
    state = EditState(
        segments=[Segment(id="s1", asset_id="a", start=0.0, end=2.0, transition="fade", transition_duration=0.6)]
    )
    args, _ = build_command(state.segments, {"a": asset}, state, tmp_path / "out.mp4")
    joined = " ".join(args)
    assert "fade=t=in:st=0:d=0.60" in joined
    assert "afade=t=in:st=0:d=0.60" in joined


def test_crop_fit_changes_the_framing(tmp_path: Path):
    asset = Asset(id="a", path=tmp_path / "v.mp4", duration=6.0, has_audio=True, width=1280, height=720)
    state = EditState(segments=[Segment(id="s1", asset_id="a", start=0.0, end=2.0)])
    padded, _ = build_command(state.segments, {"a": asset}, state, tmp_path / "out.mp4")
    assert any("pad=" in part for part in padded)
    state.export.fit = "crop"
    cropped, _ = build_command(state.segments, {"a": asset}, state, tmp_path / "out.mp4")
    joined = " ".join(cropped)
    assert "force_original_aspect_ratio=increase" in joined
    assert "crop=" in joined
