"""Edit list operations and export jobs over the HTTP API."""

from __future__ import annotations

import time
from pathlib import Path


def make_project_with_clip(client, sample_video: Path) -> tuple[str, str]:
    project = client.post("/api/projects", json={"name": "Edit test"}).json()
    with open(sample_video, "rb") as handle:
        asset = client.post(
            f"/api/projects/{project['id']}/assets",
            files={"file": ("clip.mp4", handle, "video/mp4")},
        ).json()
    return project["id"], asset["id"]


def test_edit_list_operations(client, sample_video: Path):
    project_id, asset_id = make_project_with_clip(client, sample_video)

    empty = client.get(f"/api/projects/{project_id}/edit").json()
    assert empty["edit"]["segments"] == []
    assert empty["edit"]["total_duration"] == 0

    added = client.post(
        f"/api/projects/{project_id}/edit/segments",
        json={"asset_id": asset_id, "start": 0.2, "end": 1.6},
    )
    assert added.status_code == 201
    segment = added.json()["edit"]["segments"][0]
    assert segment["output_duration"] == 1.4
    assert added.json()["edit"]["total_duration"] == 1.4

    patched = client.patch(
        f"/api/projects/{project_id}/edit/segments/{segment['id']}",
        json={"speed": 2.0, "volume": 0.4},
    ).json()
    assert patched["edit"]["segments"][0]["speed"] == 2.0
    assert patched["edit"]["total_duration"] == 0.7

    split = client.post(
        f"/api/projects/{project_id}/edit/segments/{segment['id']}/split", json={"at": 0.9}
    ).json()
    assert len(split["edit"]["segments"]) == 2
    assert split["edit"]["segments"][0]["start"] == 0.2
    assert split["edit"]["segments"][1]["start"] == 0.9

    order = [s["id"] for s in split["edit"]["segments"]][::-1]
    reordered = client.post(f"/api/projects/{project_id}/edit/reorder", json={"order": order}).json()
    assert [s["id"] for s in reordered["edit"]["segments"]] == order

    deleted = client.delete(f"/api/projects/{project_id}/edit/segments/{order[0]}")
    assert deleted.status_code == 200
    assert len(deleted.json()["edit"]["segments"]) == 1

    bad_split = client.post(
        f"/api/projects/{project_id}/edit/segments/{order[1]}/split", json={"at": 99}
    )
    assert bad_split.status_code == 400


def test_edit_rejects_unknown_asset_and_bad_range(client, sample_video: Path):
    project_id, asset_id = make_project_with_clip(client, sample_video)
    assert client.post(
        f"/api/projects/{project_id}/edit/segments", json={"asset_id": "ast_missing", "start": 0, "end": 1}
    ).status_code == 404
    assert client.post(
        f"/api/projects/{project_id}/edit/segments", json={"asset_id": asset_id, "start": 1.0, "end": 1.0}
    ).status_code == 400


def test_export_requires_clips(client, sample_video: Path):
    project_id, _ = make_project_with_clip(client, sample_video)
    response = client.post(f"/api/projects/{project_id}/export")
    assert response.status_code == 400
    assert "empty" in response.json()["error"].lower()


def test_export_job_runs_and_serves_a_real_file(client, sample_video: Path):
    project_id, asset_id = make_project_with_clip(client, sample_video)
    client.post(f"/api/projects/{project_id}/edit/segments", json={"asset_id": asset_id, "start": 0.0, "end": 1.5})
    client.put(
        f"/api/projects/{project_id}/edit/export",
        json={"format": "mp4", "resolution": "720p", "aspect": "16:9", "fps": 25, "quality": "standard"},
    )
    started = client.post(f"/api/projects/{project_id}/export")
    assert started.status_code == 202
    job_id = started.json()["job"]["id"]

    status = "queued"
    for _ in range(60):
        job = client.get(f"/api/jobs/{job_id}").json()
        status = job["status"]
        if status in {"done", "failed", "cancelled"}:
            break
        time.sleep(0.4)

    assert status == "done", job
    assert job["output_name"].endswith(".mp4")
    download = client.get(f"/api/jobs/{job_id}/file")
    assert download.status_code == 200
    assert len(download.content) > 1000
    assert download.headers["content-type"].startswith("video/mp4")

    listing = client.get(f"/api/jobs?project_id={project_id}").json()["jobs"]
    assert any(item["id"] == job_id for item in listing)


def test_cancel_a_running_export(client, sample_video: Path):
    project_id, asset_id = make_project_with_clip(client, sample_video)
    client.post(f"/api/projects/{project_id}/edit/segments", json={"asset_id": asset_id, "start": 0.0, "end": 1.8})
    client.put(
        f"/api/projects/{project_id}/edit/export",
        json={"format": "mp4", "resolution": "4k", "aspect": "16:9", "fps": 60, "quality": "maximum"},
    )
    job_id = client.post(f"/api/projects/{project_id}/export").json()["job"]["id"]
    time.sleep(0.6)
    cancelled = client.post(f"/api/jobs/{job_id}/cancel")
    assert cancelled.status_code == 200

    status = "running"
    for _ in range(40):
        job = client.get(f"/api/jobs/{job_id}").json()
        status = job["status"]
        if status in {"done", "failed", "cancelled"}:
            break
        time.sleep(0.4)
    assert status in {"cancelled", "done"}
    if status == "cancelled":
        assert client.get(f"/api/jobs/{job_id}/file").status_code == 409


def test_jobs_carry_the_export_centre_facts(client, sample_video: Path):
    project_id, asset_id = make_project_with_clip(client, sample_video)
    client.post(f"/api/projects/{project_id}/edit/segments", json={"asset_id": asset_id, "start": 0.0, "end": 1.2})
    client.put(
        f"/api/projects/{project_id}/edit/export",
        json={"format": "mp4", "resolution": "720p", "aspect": "9:16", "fps": 25, "quality": "standard"},
    )
    started = client.post(f"/api/projects/{project_id}/export").json()
    job_id = started["job"]["id"]
    for _ in range(300):
        job = client.get(f"/api/jobs/{job_id}").json()
        if job["status"] in ("done", "failed", "cancelled"):
            break
        time.sleep(0.2)
    assert job["status"] == "done"
    assert job["project_name"].startswith("Edit test")
    assert job["file_size"] > 1000
    assert job["preset"]["aspect"] == "9:16"
    assert job["file_url"].endswith("/file")
