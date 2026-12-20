"""The AI assistant: plan, review, apply, undo. No provider is called in tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from backend.ai import planner
from backend.ai.provider_manager import GenerationError


@pytest.fixture()
def project_with_clip(client, sample_video: Path):
    project = client.post("/api/projects", json={"name": "Assistant test"}).json()
    with open(sample_video, "rb") as handle:
        asset = client.post(
            f"/api/projects/{project['id']}/assets",
            files={"file": ("clip.mp4", handle, "video/mp4")},
        ).json()
    client.post(
        f"/api/projects/{project['id']}/edit/segments",
        json={"asset_id": asset["id"], "start": 0.0, "end": 1.8},
    )
    return project["id"], asset["id"]


def configure_provider(client):
    response = client.post(
        "/api/settings/ai",
        json={
            "provider": "gemini",
            "purpose": "planning",
            "api_key": "AIzaAssistantTestKey123",
            "model": "gemini-3.6-flash",
        },
    )
    assert response.status_code == 201


def segment_ids(client, project_id: str) -> list[str]:
    return [s["id"] for s in client.get(f"/api/projects/{project_id}/edit").json()["edit"]["segments"]]


def test_plan_requires_a_provider(client, project_with_clip):
    project_id, _ = project_with_clip
    client.delete("/api/settings/ai/gemini?purpose=planning")
    response = client.post(f"/api/projects/{project_id}/assistant/plan", json={"instruction": "make it vertical"})
    assert response.status_code == 400
    assert "No AI provider" in response.json()["error"]


def test_plan_is_proposed_then_applied_then_undone(client, project_with_clip, monkeypatch):
    project_id, _ = project_with_clip
    configure_provider(client)
    ids = segment_ids(client, project_id)

    def fake_plan(instruction, project, state, assets, provider_row, api_key, extra_headers=None, analysis=None):
        return {
            "summary": "سأجعل المقاس عمودياً وأقصّر المقطع.",
            "operations": [
                {"type": "set_export", "aspect": "9:16", "resolution": "720p"},
                {"type": "trim_clip", "segment_id": ids[0], "end": 1.0},
            ],
            "provider": provider_row["provider"],
            "model": provider_row["model"],
            "raw": {},
        }

    monkeypatch.setattr(planner, "run_plan", fake_plan)

    proposed = client.post(
        f"/api/projects/{project_id}/assistant/plan", json={"instruction": "خلي الفيديو عمودي وقصّره"}
    )
    assert proposed.status_code == 200, proposed.text
    plan = proposed.json()["plan"]
    assert plan["status"] == "proposed"
    assert plan["result"]["export"]["aspect"] == "9:16"
    assert len(plan["steps"]) == 2
    assert plan["result"]["duration"] == pytest.approx(1.0, abs=0.05)

    # Nothing changed yet: review comes before execution.
    before = client.get(f"/api/projects/{project_id}/edit").json()
    assert before["edit"]["export"]["aspect"] != "9:16"

    applied = client.post(
        f"/api/projects/{project_id}/assistant/apply", json={"plan_id": plan["id"]}
    )
    assert applied.status_code == 200
    assert applied.json()["edit"]["export"]["aspect"] == "9:16"
    assert applied.json()["edit"]["total_duration"] == pytest.approx(1.0, abs=0.05)

    # Applying the same plan twice is refused.
    assert client.post(
        f"/api/projects/{project_id}/assistant/apply", json={"plan_id": plan["id"]}
    ).status_code == 409

    undo = client.post(f"/api/projects/{project_id}/undo")
    assert undo.status_code == 200
    assert undo.json()["edit"]["export"]["aspect"] != "9:16"
    assert undo.json()["can_redo"] is True

    redo = client.post(f"/api/projects/{project_id}/redo")
    assert redo.status_code == 200
    assert redo.json()["edit"]["export"]["aspect"] == "9:16"


def test_unknown_operation_is_refused(client, project_with_clip, monkeypatch):
    project_id, _ = project_with_clip
    configure_provider(client)

    monkeypatch.setattr(
        planner,
        "run_plan",
        lambda *args, **kwargs: {
            "summary": "run something",
            "operations": [{"type": "run_shell", "command": "rm -rf /"}],
            "provider": "gemini",
            "model": "gemini-3.6-flash",
            "raw": {},
        },
    )
    response = client.post(
        f"/api/projects/{project_id}/assistant/plan", json={"instruction": "do something weird"}
    )
    assert response.status_code == 422
    assert "does not allow" in response.json()["error"]


def test_invalid_operation_parameters_are_refused(client, project_with_clip, monkeypatch):
    project_id, _ = project_with_clip
    configure_provider(client)
    ids = segment_ids(client, project_id)
    monkeypatch.setattr(
        planner,
        "run_plan",
        lambda *args, **kwargs: {
            "summary": "bad trim",
            "operations": [{"type": "trim_clip", "segment_id": ids[0], "end": 999}],
            "provider": "gemini",
            "model": "gemini-3.6-flash",
            "raw": {},
        },
    )
    response = client.post(f"/api/projects/{project_id}/assistant/plan", json={"instruction": "trim it"})
    assert response.status_code == 422
    assert "Operation 1" in response.json()["error"]


def test_provider_errors_are_surfaced_verbatim(client, project_with_clip, monkeypatch):
    project_id, _ = project_with_clip
    configure_provider(client)

    def boom(*args, **kwargs):
        raise GenerationError("HTTP 400: API key not valid. Please pass a valid API key.")

    monkeypatch.setattr(planner, "run_plan", boom)
    response = client.post(f"/api/projects/{project_id}/assistant/plan", json={"instruction": "make it vertical"})
    assert response.status_code == 502
    assert "API key not valid" in response.json()["error"]


def test_discard_marks_the_plan_and_blocks_apply(client, project_with_clip, monkeypatch):
    project_id, _ = project_with_clip
    configure_provider(client)
    monkeypatch.setattr(
        planner,
        "run_plan",
        lambda *args, **kwargs: {
            "summary": "set export",
            "operations": [{"type": "set_export", "quality": "maximum"}],
            "provider": "gemini",
            "model": "gemini-3.6-flash",
            "raw": {},
        },
    )
    plan = client.post(f"/api/projects/{project_id}/assistant/plan", json={"instruction": "best quality"}).json()["plan"]
    assert client.post(
        f"/api/projects/{project_id}/assistant/discard", json={"plan_id": plan["id"]}
    ).status_code == 200
    assert client.post(
        f"/api/projects/{project_id}/assistant/apply", json={"plan_id": plan["id"]}
    ).status_code == 409


def test_operation_catalog_is_exposed(client):
    body = client.get("/api/assistant/operations").json()
    types = {item["type"] for item in body["operations"]}
    assert {"add_clip", "trim_clip", "set_export", "set_speed"} <= types
    assert "run_shell" not in types
