"""Project CRUD. Every project keeps its own files under storage/uploads/<id>."""

from __future__ import annotations

import shutil
from pathlib import Path

from fastapi import APIRouter, HTTPException

from ..config import SETTINGS
from ..database import new_id
from ..models import ProjectCreate, ProjectUpdate
from .deps import db

router = APIRouter(prefix="/projects", tags=["projects"])


def _require(project_id: str) -> dict:
    project = db().get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def _with_urls(project: dict) -> dict:
    assets = []
    for asset in project.get("assets", []):
        assets.append(
            {
                **asset,
                "file_url": f"/api/assets/{asset['id']}/file",
                "thumbnail_url": f"/api/assets/{asset['id']}/thumb" if asset.get("thumbnail_path") else None,
            }
        )
    project["assets"] = assets
    return project


@router.get("")
def list_projects() -> dict:
    projects = db().list_projects()
    for project in projects:
        if project.get("poster_asset_id"):
            project["poster_url"] = f"/api/assets/{project['poster_asset_id']}/thumb"
        else:
            project["poster_url"] = None
    return {"projects": projects}


@router.post("", status_code=201)
def create_project(payload: ProjectCreate) -> dict:
    project = db().create_project(
        name=payload.name.strip(),
        project_type=payload.project_type,
        aspect=payload.aspect,
        language=payload.language,
    )
    db().log_activity("project.create", project["name"], project["id"])
    return _with_urls(project)


@router.get("/{project_id}")
def get_project(project_id: str) -> dict:
    return _with_urls(_require(project_id))


@router.patch("/{project_id}")
def update_project(project_id: str, payload: ProjectUpdate) -> dict:
    _require(project_id)
    project = db().update_project(project_id, **payload.model_dump(exclude_none=True))
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    db().log_activity("project.update", payload.model_dump(exclude_none=True).__str__(), project_id)
    return _with_urls(project)


@router.post("/{project_id}/duplicate", status_code=201)
def duplicate_project(project_id: str) -> dict:
    source = _require(project_id)
    copy = db().create_project(
        name=f"{source['name']} (copy)",
        project_type=source["project_type"],
        aspect=source["aspect"],
        language=source["language"],
    )
    source_dir = SETTINGS.uploads_dir / project_id
    target_dir = SETTINGS.uploads_dir / copy["id"]
    target_dir.mkdir(parents=True, exist_ok=True)
    for asset in source.get("assets", []):
        original = Path(asset["path"])
        if not original.exists():
            continue
        new_path = target_dir / original.name
        shutil.copy2(original, new_path)
        new_thumb = None
        if asset.get("thumbnail_path"):
            source_thumb = Path(asset["thumbnail_path"])
            if source_thumb.exists():
                candidate = SETTINGS.previews_dir / f"{new_id('ast_')}.jpg"
                shutil.copy2(source_thumb, candidate)
                new_thumb = str(candidate)
        db().add_asset(
            project_id=copy["id"],
            kind=asset["kind"],
            original_name=asset["original_name"],
            stored_name=asset["stored_name"],
            path=str(new_path),
            mime_type=asset["mime_type"],
            size_bytes=asset["size_bytes"],
            duration=asset["duration"],
            width=asset["width"],
            height=asset["height"],
            fps=asset["fps"],
            video_codec=asset["video_codec"],
            audio_codec=asset["audio_codec"],
            has_audio=asset["has_audio"],
            thumbnail_path=new_thumb,
        )
    db().log_activity("project.duplicate", source["name"], copy["id"])
    return _with_urls(db().get_project(copy["id"]))


@router.delete("/{project_id}")
def delete_project(project_id: str) -> dict:
    project = _require(project_id)
    for asset in project.get("assets", []):
        for key in ("path", "thumbnail_path"):
            target = asset.get(key)
            if target and Path(target).exists():
                Path(target).unlink()
    folder = SETTINGS.uploads_dir / project_id
    if folder.exists():
        shutil.rmtree(folder, ignore_errors=True)
    db().delete_project(project_id)
    db().log_activity("project.delete", project["name"], None)
    return {"deleted": True, "id": project_id}
