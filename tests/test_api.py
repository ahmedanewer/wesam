"""Phase 1 end-to-end API tests against a real SQLite database and real FFmpeg."""

from __future__ import annotations

from pathlib import Path


def test_health_reports_ffmpeg(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["ffmpeg"] is True
    assert body["ffprobe"] is True
    assert body["ok"] is True
    assert body["version"]


def test_project_crud(client):
    created = client.post(
        "/api/projects",
        json={"name": "Lesson 1", "project_type": "educational", "aspect": "9:16", "language": "ar"},
    )
    assert created.status_code == 201
    project = created.json()
    assert project["name"] == "Lesson 1"
    assert project["assets"] == []

    listed = client.get("/api/projects").json()["projects"]
    assert any(item["id"] == project["id"] for item in listed)

    patched = client.patch(f"/api/projects/{project['id']}", json={"name": "Lesson 1b", "aspect": "1:1"})
    assert patched.status_code == 200
    assert patched.json()["name"] == "Lesson 1b"
    assert patched.json()["aspect"] == "1:1"

    duplicated = client.post(f"/api/projects/{project['id']}/duplicate")
    assert duplicated.status_code == 201
    assert duplicated.json()["name"] == "Lesson 1b (copy)"

    deleted = client.delete(f"/api/projects/{project['id']}")
    assert deleted.status_code == 200
    assert client.get(f"/api/projects/{project['id']}").status_code == 404


def test_upload_reads_real_metadata(client, sample_video: Path):
    project = client.post("/api/projects", json={"name": "Upload test"}).json()
    with open(sample_video, "rb") as handle:
        response = client.post(
            f"/api/projects/{project['id']}/assets",
            files={"file": ("sample.mp4", handle, "video/mp4")},
        )
    assert response.status_code == 201, response.text
    asset = response.json()
    assert asset["kind"] == "video"
    assert 1.5 < asset["duration"] < 3.0
    assert asset["width"] == 320 and asset["height"] == 180
    assert asset["has_audio"] is True
    assert asset["size_bytes"] > 1000
    assert asset["thumbnail_url"]

    stored = Path(asset["path"])
    assert stored.exists()

    streamed = client.get(f"/api/assets/{asset['id']}/file")
    assert streamed.status_code == 200
    assert len(streamed.content) == stored.stat().st_size

    ranged = client.get(f"/api/assets/{asset['id']}/file", headers={"Range": "bytes=0-99"})
    assert ranged.status_code == 206
    assert len(ranged.content) == 100
    assert ranged.headers["content-range"].startswith("bytes 0-99/")

    thumb = client.get(f"/api/assets/{asset['id']}/thumb")
    assert thumb.status_code == 200
    assert thumb.headers["content-type"].startswith("image/")

    project_after = client.get(f"/api/projects/{project['id']}").json()
    assert len(project_after["assets"]) == 1

    assert client.delete(f"/api/assets/{asset['id']}").status_code == 200
    assert not stored.exists()


def test_upload_rejects_unknown_type(client):
    project = client.post("/api/projects", json={"name": "Bad upload"}).json()
    response = client.post(
        f"/api/projects/{project['id']}/assets",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 400
    assert "Unsupported file type" in response.json()["error"]


def test_upload_rejects_fake_video(client):
    project = client.post("/api/projects", json={"name": "Fake video"}).json()
    response = client.post(
        f"/api/projects/{project['id']}/assets",
        files={"file": ("fake.mp4", b"not really a video", "video/mp4")},
    )
    assert response.status_code == 400
    assert response.json()["error"]


def test_stats_reflects_data(client, sample_video: Path):
    project = client.post("/api/projects", json={"name": "Stats test"}).json()
    with open(sample_video, "rb") as handle:
        client.post(f"/api/projects/{project['id']}/assets", files={"file": ("s.mp4", handle, "video/mp4")})
    stats = client.get("/api/stats").json()
    assert stats["projects"] >= 1
    assert stats["videos"] >= 1
    assert stats["storage_bytes"] > 0
    assert any(item["id"] == project["id"] for item in stats["recent_projects"])
