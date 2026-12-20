"""Phase 4: media analysis and smart cuts (silences, black, repeats, highlights, scenes)."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import pytest

from backend.ai.operations import OperationError, apply_operations, parse_operations
from backend.video import analysis as media
from backend.video.editmodel import EditState, Segment
from backend.video.engine import Asset


@pytest.fixture(scope="session")
def analysis_clip() -> Path:
    """A real clip with three shots and a one second hole in the audio."""
    target = Path(tempfile.mkdtemp(prefix="wesam-analysis-")) / "shots.mp4"
    cmd = [
        "ffmpeg", "-hide_banner", "-nostdin", "-y",
        "-f", "lavfi", "-i", "testsrc=size=320x180:rate=25:duration=2",
        "-f", "lavfi", "-i", "color=c=black:size=320x180:rate=25:duration=0.8",
        "-f", "lavfi", "-i", "smptebars=size=320x180:rate=25:duration=2",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono:duration=1",
        "-f", "lavfi", "-i", "sine=frequency=660:duration=1.8",
        "-filter_complex",
        "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v];"
        "[3:a]aresample=44100,aformat=channel_layouts=mono[a1];"
        "[4:a]aresample=44100,aformat=channel_layouts=mono[a2];"
        "[5:a]aresample=44100,aformat=channel_layouts=mono[a3];"
        "[a1][a2][a3]concat=n=3:v=0:a=1[a]",
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-shortest", str(target),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        pytest.skip(f"ffmpeg could not build the analysis clip: {proc.stderr[-400:]}")
    return target


def make_project_with_clip(client, path: Path, name: str = "Smart cuts") -> tuple[str, str]:
    project = client.post("/api/projects", json={"name": name}).json()
    with open(path, "rb") as handle:
        asset = client.post(
            f"/api/projects/{project['id']}/assets",
            files={"file": ("shots.mp4", handle, "video/mp4")},
        ).json()
    return project["id"], asset["id"]


# ---------- analysis itself ----------


def test_analysis_measures_real_media(analysis_clip: Path):
    data = media.analyse(analysis_clip)
    assert data["duration"] == pytest.approx(4.8, abs=0.4)
    assert len(data["scenes"]) >= 2, data["scenes"]
    assert len(data["black"]) >= 1, data["black"]
    assert len(data["silences"]) >= 1, data["silences"]
    assert len(data["energy"]) >= 3
    assert all(row["hash"] for row in data["scene_hashes"])


def test_analysis_is_cached_and_refreshable(analysis_clip: Path):
    first = media.get_analysis("ast_cache_check", analysis_clip)
    assert media.cache_path("ast_cache_check").exists()
    cached = media.get_analysis("ast_cache_check", analysis_clip)
    assert cached["analysed_at"] == first["analysed_at"]
    assert media.read_cached("ast_cache_check") is not None
    assert media.read_cached("ast_never_analysed") is None


def test_analysis_failure_is_reported_not_swallowed(tmp_path: Path):
    broken = tmp_path / "broken.mp4"
    broken.write_bytes(b"not a video")
    with pytest.raises(Exception):
        media.analyse(broken)
    result = media.analyse_assets({"ast_broken": Asset(id="ast_broken", path=broken, duration=0.0, has_audio=False, width=0, height=0)})
    assert "error" in result["ast_broken"]


# ---------- the operations themselves ----------


def _asset(duration: float = 30.0) -> dict[str, Asset]:
    return {"a": Asset(id="a", path=Path("unused.mp4"), duration=duration, has_audio=True, width=1280, height=720)}


def _analysis() -> dict[str, dict]:
    return {
        "a": {
            "silences": [{"start": 4.0, "end": 6.0, "duration": 2.0}, {"start": 18.0, "end": 20.0, "duration": 2.0}],
            "black": [{"start": 10.0, "end": 11.0, "duration": 1.0}],
            "scenes": [{"start": 0.0, "end": 10.0}, {"start": 10.0, "end": 20.0}, {"start": 20.0, "end": 30.0}],
            "scene_hashes": [{"start": 0.0, "hash": "ffff0000"}, {"start": 10.0, "hash": "00ff00ff"}, {"start": 20.0, "hash": "ffff0000"}],
            "energy": [0.5] * 10 + [0.0] * 10 + [0.9] * 10,
        }
    }


def test_remove_silences_cuts_the_measured_parts():
    state = EditState(segments=[Segment(id="s1", asset_id="a", start=0.0, end=30.0)])
    new, steps = apply_operations(state, parse_operations([{"type": "remove_silences"}]), _asset(), _analysis())
    assert len(new.segments) == 3
    assert new.total_duration({"a": 30.0}) < 27.0
    assert "silence" in steps[0].lower()


def test_remove_black_frames_cuts_the_black_stretch():
    state = EditState(segments=[Segment(id="s1", asset_id="a", start=0.0, end=30.0)])
    new, _ = apply_operations(state, parse_operations([{"type": "remove_black_frames"}]), _asset(), _analysis())
    assert all(not (segment.start <= 10.0 and segment.resolved_end(30.0) >= 11.0) for segment in new.segments)


def test_remove_repeated_shots_drops_the_duplicate():
    state = EditState(segments=[Segment(id="s1", asset_id="a", start=0.0, end=30.0)])
    new, _ = apply_operations(state, parse_operations([{"type": "remove_repeated_shots"}]), _asset(), _analysis())
    assert new.total_duration({"a": 30.0}) < 25.0


def test_keep_highlights_stays_near_the_target():
    state = EditState(segments=[Segment(id="s1", asset_id="a", start=0.0, end=30.0)])
    new, _ = apply_operations(
        state, parse_operations([{"type": "keep_highlights", "target_duration": 12}]), _asset(), _analysis()
    )
    assert new.segments
    assert 6.0 <= new.total_duration({"a": 30.0}) <= 16.0


def test_split_at_scenes_splits_where_the_scenes_are():
    state = EditState(segments=[Segment(id="s1", asset_id="a", start=0.0, end=30.0)])
    new, _ = apply_operations(state, parse_operations([{"type": "split_at_scenes", "segment_id": "s1"}]), _asset(), _analysis())
    assert [round(segment.start, 1) for segment in new.segments] == [0.0, 10.0, 20.0]


def test_analysis_operations_need_analysis():
    operations = parse_operations([{"type": "remove_silences"}])
    state = EditState(segments=[Segment(id="s1", asset_id="a", start=0.0, end=30.0)])
    with pytest.raises(OperationError):
        apply_operations(state, operations, _asset(), None)


# ---------- API ----------


def test_analysis_endpoint_and_smart_preview(client, analysis_clip: Path):
    project_id, asset_id = make_project_with_clip(client, analysis_clip)

    measured = client.post(f"/api/projects/{project_id}/analysis", json={"refresh": False})
    assert measured.status_code == 200, measured.text
    facts = measured.json()["assets"][asset_id]
    assert facts["scenes"] >= 2
    assert facts["silences"] >= 1
    assert facts["silence_seconds"] > 0.5
    assert facts["black_seconds"] > 0.5
    assert "error" not in facts

    single = client.get(f"/api/assets/{asset_id}/analysis")
    assert single.status_code == 200
    assert single.json()["facts"]["duration"] == pytest.approx(4.8, abs=0.4)

    client.post(f"/api/projects/{project_id}/edit/segments", json={"asset_id": asset_id, "start": 0.0, "end": 4.6})
    preview = client.post(f"/api/projects/{project_id}/smart/preview", json={"kind": "silences"})
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["applied"] is False
    assert body["after"] < body["before"]
    assert body["removed"]
    # the review list names the parts that leave, never the whole clip
    assert all(row["duration"] <= body["before"] - 0.5 for row in body["removed"]), body["removed"]
    assert body["analysis"][asset_id]["silences"] >= 1

    # a preview must not change the edit list
    unchanged = client.get(f"/api/projects/{project_id}/edit").json()["edit"]
    assert unchanged["total_duration"] == pytest.approx(body["before"], abs=0.05)


def test_smart_apply_cuts_and_undo_restores(client, analysis_clip: Path):
    project_id, asset_id = make_project_with_clip(client, analysis_clip, "Smart apply")
    client.post(f"/api/projects/{project_id}/edit/segments", json={"asset_id": asset_id, "start": 0.0, "end": 4.6})
    before = client.get(f"/api/projects/{project_id}/edit").json()["edit"]["total_duration"]

    applied = client.post(f"/api/projects/{project_id}/smart/apply", json={"kind": "silences"})
    assert applied.status_code == 200, applied.text
    body = applied.json()
    assert body["applied"] is True
    assert body["edit"]["total_duration"] < before
    assert len(body["edit"]["segments"]) >= 2

    undone = client.post(f"/api/projects/{project_id}/undo")
    assert undone.status_code == 200
    assert undone.json()["edit"]["total_duration"] == pytest.approx(before, abs=0.05)


def test_smart_cut_rejects_bad_requests(client, analysis_clip: Path):
    project_id, asset_id = make_project_with_clip(client, analysis_clip, "Smart errors")
    client.post(f"/api/projects/{project_id}/edit/segments", json={"asset_id": asset_id, "start": 0.0, "end": 4.6})

    unknown = client.post(f"/api/projects/{project_id}/smart/preview", json={"kind": "shrink"})
    assert unknown.status_code == 400
    assert "shrink" in unknown.json()["error"]

    no_target = client.post(f"/api/projects/{project_id}/smart/preview", json={"kind": "highlights"})
    assert no_target.status_code == 400
    assert "seconds" in no_target.json()["error"]

    empty_project = client.post("/api/projects", json={"name": "No media"}).json()
    nothing = client.post(f"/api/projects/{empty_project['id']}/analysis", json={"refresh": False})
    assert nothing.status_code == 400


def test_scenes_preview_splits_without_changing_length(client, analysis_clip: Path):
    project_id, asset_id = make_project_with_clip(client, analysis_clip, "Scenes")
    added = client.post(f"/api/projects/{project_id}/edit/segments", json={"asset_id": asset_id, "start": 0.0, "end": 4.6}).json()
    segment_id = added["edit"]["segments"][0]["id"]

    preview = client.post(
        f"/api/projects/{project_id}/smart/preview", json={"kind": "scenes", "segment_id": segment_id}
    )
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["segments_after"] > body["segments_before"]
    assert body["after"] == pytest.approx(body["before"], abs=0.2)


def test_assistant_can_use_analysis_operations(client, analysis_clip: Path, monkeypatch):
    from backend.ai import planner

    project_id, asset_id = make_project_with_clip(client, analysis_clip, "Assistant smart")
    client.post(f"/api/projects/{project_id}/edit/segments", json={"asset_id": asset_id, "start": 0.0, "end": 4.6})

    provider = client.post(
        "/api/settings/ai",
        json={
            "provider": "gemini",
            "purpose": "planning",
            "api_key": "AIzaAnalysisTestKey123",
            "model": "gemini-3.6-flash",
        },
    )
    assert provider.status_code in (200, 201), provider.text

    captured: dict = {}

    def fake_plan(instruction, project, state, assets, provider_row, api_key, extra_headers=None, analysis=None):
        captured["analysis"] = analysis
        return {
            "summary": "هشيل السكات من المقطع.",
            "operations": [{"type": "remove_silences"}],
            "provider": provider_row["provider"],
            "model": provider_row["model"],
            "raw": {},
        }

    monkeypatch.setattr(planner, "run_plan", fake_plan)

    planned = client.post(
        f"/api/projects/{project_id}/assistant/plan", json={"instruction": "شيل السكات من الفيديو"}
    )
    assert planned.status_code == 200, planned.text
    plan = planned.json()["plan"]
    assert plan["result"]["segments"] >= 2
    assert plan["result"]["duration"] < 4.6

    applied = client.post(
        f"/api/projects/{project_id}/assistant/apply", json={"plan_id": plan["id"]}
    )
    assert applied.status_code == 200, applied.text
    assert applied.json()["edit"]["total_duration"] < 4.6
