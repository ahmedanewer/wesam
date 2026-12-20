"""Phase 5: captions — real cues, SRT/VTT/ASS output, editable track, transcription job."""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from backend.video import captions as cap


def make_project_with_clip(client, sample_video: Path, name: str = "Captions") -> tuple[str, str]:
    project = client.post("/api/projects", json={"name": name, "language": "ar"}).json()
    with open(sample_video, "rb") as handle:
        asset = client.post(
            f"/api/projects/{project['id']}/assets",
            files={"file": ("clip.mp4", handle, "video/mp4")},
        ).json()
    return project["id"], asset["id"]


def track() -> cap.CaptionTrack:
    return cap.CaptionTrack(
        language="ar",
        model="base",
        cues=[
            cap.Cue(start=0.0, end=1.75, text="السلام عليكم"),
            cap.Cue(start=2.0, end=4.5, text="  ده   اختبار  "),
        ],
    )


def test_cue_text_is_cleaned_and_sorted():
    t = track()
    assert t.sorted_cues()[1].text == "ده اختبار"
    assert t.plain_text().splitlines()[0] == "السلام عليكم"


def test_srt_format_is_real_subrip():
    text = cap.to_srt(track())
    lines = text.strip().splitlines()
    assert lines[0] == "1"
    assert lines[1] == "00:00:00,000 --> 00:00:01,750"
    assert lines[2] == "السلام عليكم"
    assert lines[4] == "2"
    assert lines[5] == "00:00:02,000 --> 00:00:04,500"


def test_vtt_uses_dots():
    text = cap.to_vtt(track())
    assert text.startswith("WEBVTT")
    assert "00:00:00.000 --> 00:00:01.750" in text


def test_ass_scales_with_the_frame_and_keeps_arabic():
    small = cap.to_ass(track(), 1280, 720)
    large = cap.to_ass(track(), 1920, 1080)
    assert "PlayResY: 720" in small and "PlayResY: 1080" in large
    assert "Style: Wesam,Almarai" in large
    # the font size follows the frame height
    size_small = int(small.split("Style: Wesam,Almarai,")[1].split(",")[0])
    size_large = int(large.split("Style: Wesam,Almarai,")[1].split(",")[0])
    assert size_large > size_small
    assert "السلام عليكم" in large
    assert "Dialogue: 0,0:00:02.00,0:00:04.50,Wesam" in large


def test_ass_colour_is_bgr():
    style = cap.CaptionStyle(color="#FF0000", outline_color="#000000")
    t = cap.CaptionTrack(cues=[cap.Cue(start=0, end=1, text="x")], style=style)
    ass = cap.to_ass(t, 1920, 1080)
    assert "&H000000FF" in ass  # red in ASS is BBGGRR


def test_api_saves_edits_and_serves_srt(client, sample_video: Path):
    project_id, _ = make_project_with_clip(client, sample_video)

    empty = client.get(f"/api/projects/{project_id}/captions").json()
    assert empty["captions"] is None

    saved = client.put(
        f"/api/projects/{project_id}/captions",
        json={
            "cues": [{"start": 0.2, "end": 1.4, "text": "أول سطر"}, {"start": 1.5, "end": 2.0, "text": "Second line"}],
            "style": {"size": 52, "position": "top", "color": "#FFE066"},
        },
    )
    assert saved.status_code == 200, saved.text
    body = saved.json()["captions"]
    assert body["summary"]["cues"] == 2
    assert body["style"]["size"] == 52
    assert body["style"]["position"] == "top"

    again = client.get(f"/api/projects/{project_id}/captions").json()["captions"]
    assert again["cues"][0]["text"] == "أول سطر"

    srt = client.get(f"/api/projects/{project_id}/captions.srt")
    assert srt.status_code == 200
    assert "أول سطر" in srt.text
    assert "00:00:00,200 --> 00:00:01,400" in srt.text
    assert "attachment" in srt.headers["content-disposition"]

    vtt = client.get(f"/api/projects/{project_id}/captions.vtt")
    assert vtt.text.startswith("WEBVTT")

    bad = client.put(
        f"/api/projects/{project_id}/captions",
        json={"cues": [{"start": 2.0, "end": 1.0, "text": "backwards"}]},
    )
    assert bad.status_code == 400

    cleared = client.delete(f"/api/projects/{project_id}/captions")
    assert cleared.json()["cleared"] is True
    assert client.get(f"/api/projects/{project_id}/captions").json()["captions"] is None
    assert client.get(f"/api/projects/{project_id}/captions.srt").status_code == 404


def test_transcription_job_stores_real_cues(client, sample_video: Path, monkeypatch):
    project_id, asset_id = make_project_with_clip(client, sample_video, "Transcribe")

    def fake_transcribe(path, model_name="base", language=None, duration=0.0, progress=None, cancel=None):
        assert Path(path).exists()
        if progress:
            progress(0.5, "listening")
        return cap.CaptionTrack(
            language="ar",
            model=model_name,
            cues=[cap.Cue(start=0.1, end=1.2, text="سطر من النموذج")],
        )

    monkeypatch.setattr(cap, "transcribe", fake_transcribe)

    started = client.post(f"/api/projects/{project_id}/transcribe", json={"asset_id": asset_id, "language": "ar"})
    assert started.status_code == 202, started.text
    job_id = started.json()["job"]["id"]

    for _ in range(120):
        job = client.get(f"/api/jobs/{job_id}").json()
        if job["status"] in ("done", "failed", "cancelled"):
            break
        time.sleep(0.1)
    assert job["status"] == "done", job
    assert job["progress"] == 1.0

    saved = client.get(f"/api/projects/{project_id}/captions").json()["captions"]
    assert saved["cues"][0]["text"] == "سطر من النموذج"
    assert saved["source_asset_id"] == asset_id
    assert saved["model"] == "base"

    srt_path = Path(job["output_path"])
    assert srt_path.exists() and "سطر من النموذج" in srt_path.read_text(encoding="utf-8")


def test_transcription_reports_missing_engine(client, sample_video: Path, monkeypatch):
    project_id, asset_id = make_project_with_clip(client, sample_video, "No engine")
    monkeypatch.setattr(cap, "transcription_available", lambda: (False, "faster-whisper is not installed here"))
    response = client.post(f"/api/projects/{project_id}/transcribe", json={"asset_id": asset_id})
    assert response.status_code == 503
    assert "faster-whisper" in response.json()["error"]


def test_transcription_needs_audio(client):
    project = client.post("/api/projects", json={"name": "No media"}).json()
    response = client.post(f"/api/projects/{project['id']}/transcribe", json={})
    assert response.status_code == 400
