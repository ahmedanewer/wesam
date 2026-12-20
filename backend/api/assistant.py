"""The AI assistant: propose a plan, show it, apply it only when approved."""

from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..ai import planner, provider_manager
from ..ai.operations import OperationError, apply_operations, needs_analysis, parse_operations
from ..security import SecretBoxError
from ..video import analysis as media
from .deps import db, secret_box
from .settings import _decrypt_headers
from .editing import _assets, _load_state, _project, _view  # shared helpers

router = APIRouter(tags=["assistant"])
log = logging.getLogger(__name__)


class Instruction(BaseModel):
    instruction: str = Field(min_length=2, max_length=2000)


class PlanRef(BaseModel):
    plan_id: str


def _planning_provider() -> dict[str, Any]:
    providers = [row for row in db().list_providers() if row["purpose"] == "planning"]
    if not providers:
        raise HTTPException(
            status_code=400,
            detail=(
                "No AI provider is configured. Open Settings, add a provider key and press "
                "Test connection. The editor works without it; only the assistant needs it."
            ),
        )
    return providers[0]


def _plan_payload(row: dict[str, Any]) -> dict[str, Any]:
    data = json.loads(row["plan_json"] or "{}")
    return {
        "id": row["id"],
        "project_id": row["project_id"],
        "instruction": row["instruction"],
        "status": row["status"],
        "provider": row["provider"],
        "model": row["model"],
        "created_at": row["created_at"],
        "applied_at": row["applied_at"],
        **data,
    }


@router.get("/assistant/operations")
def operations_catalog() -> dict:
    return {"operations": planner.catalog_for_ui()}


@router.post("/projects/{project_id}/assistant/plan")
def propose_plan(project_id: str, payload: Instruction) -> dict:
    project = _project(project_id)
    assets = _assets(project)
    if not assets:
        raise HTTPException(status_code=400, detail="Upload a video first: the assistant edits the project's media.")
    state = _load_state(project_id)
    provider_row = _planning_provider()
    try:
        api_key = secret_box().decrypt(provider_row["key_ciphertext"])
    except SecretBoxError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    cached = {asset_id: data for asset_id in assets if (data := media.read_cached(asset_id))}
    try:
        result = planner.run_plan(
            payload.instruction,
            project,
            state,
            assets,
            provider_row,
            api_key,
            _decrypt_headers(provider_row),
            analysis=cached or None,
        )
    except provider_manager.GenerationError as exc:
        log.warning("planner failed: %s", exc)
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    try:
        operations = parse_operations(result["operations"])
        analysis = media.analyse_assets(assets) if needs_analysis(operations) else None
        proposed, log_lines = apply_operations(state, operations, assets, analysis)
    except OperationError as exc:
        raise HTTPException(
            status_code=422,
            detail=f"The assistant proposed something Wesam cannot do: {exc}",
        ) from exc

    preview = _view(project, proposed)
    stored = db().create_plan(
        project_id,
        payload.instruction,
        {
            "summary": result["summary"],
            "operations": result["operations"],
            "steps": log_lines,
            "result": {
                "duration": preview["total_duration"],
                "segments": len(preview["segments"]),
                "export": preview["export"],
            },
        },
        result["provider"],
        result["model"],
    )
    db().log_activity("ai.plan", f"{len(operations)} operation(s)", project_id)
    return {"plan": _plan_payload(stored), "current": _view(project, state)}


@router.post("/projects/{project_id}/assistant/apply")
def apply_plan(project_id: str, payload: PlanRef) -> dict:
    project = _project(project_id)
    row = db().get_plan(payload.plan_id)
    if not row or row["project_id"] != project_id:
        raise HTTPException(status_code=404, detail="That plan does not belong to this project.")
    if row["status"] != "proposed":
        raise HTTPException(status_code=409, detail=f"This plan is already {row['status']}.")

    assets = _assets(project)
    state = _load_state(project_id)
    data = json.loads(row["plan_json"] or "{}")
    try:
        operations = parse_operations(data.get("operations", []))
        analysis = media.analyse_assets(assets) if needs_analysis(operations) else None
        new_state, log_lines = apply_operations(state, operations, assets, analysis)
    except OperationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    db().push_edit_state(project_id, new_state.model_dump_json(), f"AI: {data.get('summary', '')[:120]}")
    db().set_plan_status(payload.plan_id, "applied")
    db().log_activity("ai.apply", data.get("summary", "")[:200], project_id)
    return {
        "edit": _view(project, new_state),
        "steps": log_lines,
        "plan": _plan_payload(db().get_plan(payload.plan_id)),
    }


@router.post("/projects/{project_id}/assistant/discard")
def discard_plan(project_id: str, payload: PlanRef) -> dict:
    row = db().get_plan(payload.plan_id)
    if not row or row["project_id"] != project_id:
        raise HTTPException(status_code=404, detail="That plan does not belong to this project.")
    if row["status"] == "applied":
        raise HTTPException(status_code=409, detail="This plan was already applied.")
    db().set_plan_status(payload.plan_id, "discarded")
    return {"discarded": True, "id": payload.plan_id}


@router.get("/projects/{project_id}/assistant/plans")
def list_plans(project_id: str) -> dict:
    _project(project_id)
    return {"plans": [_plan_payload(row) for row in db().list_plans(project_id)]}
