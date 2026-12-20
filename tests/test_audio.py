"""Phase 5b: the audio studio — cleanup filters and a music bed with ducking."""

from __future__ import annotations

import subprocess
import tempfile
import time
from pathlib import Path

import pytest

from backend.video.editmodel import AudioSettings, EditState, ExportSettings, Segment
from backend.video.engine import Asset, build_command


@pytest.fixture(scope="session")
def music_file() -> Path:
    target = Path(tempfile.mkdtemp(prefix="wesam-music-")) / "music.wav"
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-y", "-f", "lavfi", "-i", "sine=frequency=220:duration=3",
         "-c:a", "pcm_s16le", str(target)],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        pytest.skip(f"ffmpeg could not build the music file: {proc.stderr[-300:]}")
    return target


def make_project(client, sample_video: Path, music: Path, name: str = "Audio") -> tuple[str, str, str]:
    project = client.post("/api/projects", json={"name": name}).json()
    with open(sample_video, "rb") as handle:
        video = client.post(
            f"/api/projects/{project['id']}/assets",
            files={"file": ("clip.mp4", handle, "video/mp4")},
        ).json()
    with open(music, "rb") as handle:
        track = client.post(
            f"/api/projects/{project['id']}/assets",
            files={"file": ("music.wav", handle, "audio/wav")},
        ).json()
    client.post(f"/api/projects/{project['id']}/edit/segments", json={"asset_id": video["id"], "start": 0.0, "end": 1.5})
    return project["id"], video["id"], track["id"]


def _asset(tmp_path: Path) -> Asset:
    return Asset(id="a", path=tmp_path / "v.mp4", duration=4.0, has_audio=True, width=1280, height=720)


def test_cleanup_filters_reach_the_command(tmp_path: Path):
    state = EditState(
        segments=[Segment(id="s1", asset_id="a", start=0.0, end=2.0)],
        audio=AudioSettings(denoise=True, denoise_strength=18, normalize=True),
    )
    args, _ = build_command(state.segments, {"a": _asset(tmp_path)}, state, tmp_path / "out.mp4")
    joined = " ".join(args)
    assert "afftdn=nr=18" in joined
    assert "loudnorm=I=-16" in joined


def test_music_bed_loops_ducks_and_fades(tmp_path: Path):
    state = EditState(
        segments=[Segment(id="s1", asset_id="a", start=0.0, end=2.0)],
        audio=AudioSettings(music_asset_id="m", music_volume=0.3, music_ducking=True,
                            music_fade_in=0.5, music_fade_out=0.4),
    )
    music = Asset(id="m", path=tmp_path / "music.wav", duration=3.0, has_audio=True, width=0, height=0)
    args, expected = build_command(state.segments, {"a": _asset(tmp_path)}, state, tmp_path / "out.mp4", music=music)
    joined = " ".join(args)
    assert "-stream_loop" in joined
    assert "[music]" in joined
    assert "sidechaincompress" in joined
    assert "asplit=2[main1][main2]" in joined
    assert "amix=inputs=2" in joined
    assert "afade=t=in" in joined and "afade=t=out" in joined
    assert expected == pytest.approx(2.0, abs=0.01)


def test_music_can_play_without_ducking(tmp_path: Path):
    state = EditState(
        segments=[Segment(id="s1", asset_id="a", start=0.0, end=2.0)],
        audio=AudioSettings(music_asset_id="m", music_ducking=False),
    )
    music = Asset(id="m", path=tmp_path / "music.wav", duration=3.0, has_audio=True, width=0, height=0)
    args, _ = build_command(state.segments, {"a": _asset(tmp_path)}, state, tmp_path / "out.mp4", music=music)
    joined = " ".join(args)
    assert "sidechaincompress" not in joined
    assert "amix=inputs=2" in joined


def test_audio_settings_round_trip(client, sample_video: Path, music_file: Path):
    project_id, _, music_id = make_project(client, sample_video, music_file, "Audio settings")

    saved = client.put(
        f"/api/projects/{project_id}/edit/audio",
        json={"denoise": True, "normalize": True, "music_asset_id": music_id, "music_volume": 0.4, "music_ducking": False},
    )
    assert saved.status_code == 200, saved.text
    audio = saved.json()["edit"]["audio"]
    assert audio["denoise"] is True
    assert audio["music_asset_id"] == music_id
    assert audio["music_volume"] == 0.4
    assert audio["music_ducking"] is False

    again = client.get(f"/api/projects/{project_id}/edit").json()["edit"]["audio"]
    assert again["music_asset_id"] == music_id

    missing = client.put(f"/api/projects/{project_id}/edit/audio", json={"music_asset_id": "ast_missing"})
    assert missing.status_code == 404


def test_export_with_music_and_cleanup_is_a_real_file(client, sample_video: Path, music_file: Path):
    project_id, _, music_id = make_project(client, sample_video, music_file, "Audio export")
    client.put(
        f"/api/projects/{project_id}/edit/audio",
        json={"denoise": True, "normalize": True, "music_asset_id": music_id, "music_volume": 0.3},
    )
    client.put(
        f"/api/projects/{project_id}/edit/export",
        json={"format": "mp4", "resolution": "720p", "aspect": "16:9", "fps": 25, "quality": "standard"},
    )
    started = client.post(f"/api/projects/{project_id}/export")
    assert started.status_code == 202, started.text
    job_id = started.json()["job"]["id"]
    for _ in range(600):
        job = client.get(f"/api/jobs/{job_id}").json()
        if job["status"] in ("done", "failed", "cancelled"):
            break
        time.sleep(0.2)
    assert job["status"] == "done", job
    download = client.get(f"/api/jobs/{job_id}/file")
    assert download.status_code == 200
    assert len(download.content) > 2000
