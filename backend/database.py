"""SQLite storage: projects, uploaded assets and AI provider settings."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

SCHEMA = """
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    project_type TEXT NOT NULL DEFAULT 'general',
    aspect TEXT NOT NULL DEFAULT '16:9',
    language TEXT NOT NULL DEFAULT 'ar',
    status TEXT NOT NULL DEFAULT 'draft',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS assets (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    original_name TEXT NOT NULL,
    stored_name TEXT NOT NULL,
    path TEXT NOT NULL,
    mime_type TEXT NOT NULL DEFAULT '',
    size_bytes INTEGER NOT NULL DEFAULT 0,
    duration REAL,
    width INTEGER,
    height INTEGER,
    fps REAL,
    video_codec TEXT,
    audio_codec TEXT,
    has_audio INTEGER NOT NULL DEFAULT 0,
    thumbnail_path TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_assets_project ON assets(project_id);

CREATE TABLE IF NOT EXISTS ai_providers (
    id TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    purpose TEXT NOT NULL DEFAULT 'planning',
    model TEXT NOT NULL DEFAULT '',
    base_url TEXT NOT NULL DEFAULT '',
    key_ciphertext TEXT NOT NULL,
    key_last4 TEXT NOT NULL,
    is_default INTEGER NOT NULL DEFAULT 0,
    last_test_at TEXT,
    last_test_ok INTEGER,
    last_test_message TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(provider, purpose)
);

CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    kind TEXT NOT NULL DEFAULT 'export',
    status TEXT NOT NULL DEFAULT 'queued',
    progress REAL NOT NULL DEFAULT 0,
    message TEXT NOT NULL DEFAULT '',
    error TEXT NOT NULL DEFAULT '',
    output_path TEXT,
    output_name TEXT NOT NULL DEFAULT '',
    params_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    started_at TEXT,
    finished_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_jobs_project ON jobs(project_id);

CREATE TABLE IF NOT EXISTS edit_revisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    state_json TEXT NOT NULL,
    label TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_revisions_project ON edit_revisions(project_id, id);

CREATE TABLE IF NOT EXISTS plans (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    instruction TEXT NOT NULL DEFAULT '',
    plan_json TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'proposed',
    provider TEXT NOT NULL DEFAULT '',
    model TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    applied_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_plans_project ON plans(project_id);

CREATE TABLE IF NOT EXISTS captions (
    project_id TEXT PRIMARY KEY REFERENCES projects(id) ON DELETE CASCADE,
    track_json TEXT NOT NULL DEFAULT '{}',
    updated_at TEXT NOT NULL
);


CREATE TABLE IF NOT EXISTS activity (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT,
    action TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
"""


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id(prefix: str = "") -> str:
    raw = uuid.uuid4().hex[:12]
    return f"{prefix}{raw}" if prefix else raw


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA)
            columns = {row["name"] for row in conn.execute("PRAGMA table_info(projects)").fetchall()}
            if "edit_json" not in columns:
                conn.execute("ALTER TABLE projects ADD COLUMN edit_json TEXT NOT NULL DEFAULT ''")
            if "edit_cursor" not in columns:
                conn.execute("ALTER TABLE projects ADD COLUMN edit_cursor INTEGER NOT NULL DEFAULT 0")
            provider_columns = {row["name"] for row in conn.execute("PRAGMA table_info(ai_providers)").fetchall()}
            if "headers_ciphertext" not in provider_columns:
                conn.execute("ALTER TABLE ai_providers ADD COLUMN headers_ciphertext TEXT NOT NULL DEFAULT ''")

    # projects -----------------------------------------------------------
    def create_project(self, name: str, project_type: str, aspect: str, language: str) -> dict[str, Any]:
        project_id = new_id("prj_")
        now = utcnow()
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO projects (id, name, project_type, aspect, language, status, created_at, updated_at)"
                " VALUES (?, ?, ?, ?, ?, 'draft', ?, ?)",
                (project_id, name, project_type, aspect, language, now, now),
            )
        return self.get_project(project_id)  # type: ignore[return-value]

    def get_project(self, project_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
            if row is None:
                return None
            project = dict(row)
            project["assets"] = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM assets WHERE project_id = ? ORDER BY created_at ASC", (project_id,)
                ).fetchall()
            ]
        return project

    def list_projects(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT p.*,
                       (SELECT COUNT(*) FROM assets a WHERE a.project_id = p.id) AS asset_count,
                       (SELECT COALESCE(SUM(a.size_bytes), 0) FROM assets a WHERE a.project_id = p.id) AS total_bytes,
                       (SELECT a.id FROM assets a WHERE a.project_id = p.id AND a.kind = 'video'
                        ORDER BY a.created_at ASC LIMIT 1) AS poster_asset_id
                FROM projects p
                ORDER BY p.updated_at DESC, p.rowid DESC
                """
            ).fetchall()
        return [dict(r) for r in rows]

    def update_project(self, project_id: str, **fields: Any) -> dict[str, Any] | None:
        allowed = {"name", "project_type", "aspect", "language", "status", "notes"}
        updates = {k: v for k, v in fields.items() if k in allowed and v is not None}
        if updates:
            updates["updated_at"] = utcnow()
            assignments = ", ".join(f"{key} = ?" for key in updates)
            with self.connect() as conn:
                conn.execute(
                    f"UPDATE projects SET {assignments} WHERE id = ?",
                    (*updates.values(), project_id),
                )
        return self.get_project(project_id)

    def touch_project(self, project_id: str) -> None:
        with self.connect() as conn:
            conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (utcnow(), project_id))

    def delete_project(self, project_id: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        return cur.rowcount > 0

    # edit history -------------------------------------------------------
    def push_edit_state(self, project_id: str, state_json: str, label: str) -> int:
        """Store a new edit state as a revision and move the undo cursor to it."""
        with self.connect() as conn:
            row = conn.execute(
                "SELECT edit_cursor FROM projects WHERE id = ?", (project_id,)
            ).fetchone()
            cursor = int(row["edit_cursor"] or 0) if row else 0
            conn.execute("DELETE FROM edit_revisions WHERE project_id = ? AND id > ?", (project_id, cursor))
            cur = conn.execute(
                "INSERT INTO edit_revisions (project_id, state_json, label, created_at) VALUES (?, ?, ?, ?)",
                (project_id, state_json, label[:200], utcnow()),
            )
            new_cursor = int(cur.lastrowid)
            conn.execute(
                "UPDATE projects SET edit_json = ?, edit_cursor = ?, updated_at = ? WHERE id = ?",
                (state_json, new_cursor, utcnow(), project_id),
            )
        return new_cursor

    def _restore_revision(self, project_id: str, revision_id: int) -> str | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT state_json FROM edit_revisions WHERE id = ? AND project_id = ?",
                (revision_id, project_id),
            ).fetchone()
            if not row:
                return None
            conn.execute(
                "UPDATE projects SET edit_json = ?, edit_cursor = ?, updated_at = ? WHERE id = ?",
                (row["state_json"], revision_id, utcnow(), project_id),
            )
        return row["state_json"]

    def undo_edit(self, project_id: str) -> str | None:
        with self.connect() as conn:
            row = conn.execute("SELECT edit_cursor FROM projects WHERE id = ?", (project_id,)).fetchone()
            cursor = int(row["edit_cursor"] or 0) if row else 0
            previous = conn.execute(
                "SELECT id FROM edit_revisions WHERE project_id = ? AND id < ? ORDER BY id DESC LIMIT 1",
                (project_id, cursor),
            ).fetchone()
        if not previous:
            return None
        return self._restore_revision(project_id, int(previous["id"]))

    def redo_edit(self, project_id: str) -> str | None:
        with self.connect() as conn:
            row = conn.execute("SELECT edit_cursor FROM projects WHERE id = ?", (project_id,)).fetchone()
            cursor = int(row["edit_cursor"] or 0) if row else 0
            following = conn.execute(
                "SELECT id FROM edit_revisions WHERE project_id = ? AND id > ? ORDER BY id ASC LIMIT 1",
                (project_id, cursor),
            ).fetchone()
        if not following:
            return None
        return self._restore_revision(project_id, int(following["id"]))

    def edit_history(self, project_id: str, limit: int = 30) -> list[dict[str, Any]]:
        with self.connect() as conn:
            cursor_row = conn.execute("SELECT edit_cursor FROM projects WHERE id = ?", (project_id,)).fetchone()
            cursor = int(cursor_row["edit_cursor"] or 0) if cursor_row else 0
            rows = conn.execute(
                "SELECT id, label, created_at FROM edit_revisions WHERE project_id = ?"
                " ORDER BY id DESC LIMIT ?",
                (project_id, limit),
            ).fetchall()
        return [{**dict(row), "current": int(row["id"]) == cursor, "future": int(row["id"]) > cursor} for row in rows]

    def can_undo(self, project_id: str) -> bool:
        with self.connect() as conn:
            row = conn.execute("SELECT edit_cursor FROM projects WHERE id = ?", (project_id,)).fetchone()
            cursor = int(row["edit_cursor"] or 0) if row else 0
            return conn.execute(
                "SELECT 1 FROM edit_revisions WHERE project_id = ? AND id < ? LIMIT 1", (project_id, cursor)
            ).fetchone() is not None

    def can_redo(self, project_id: str) -> bool:
        with self.connect() as conn:
            row = conn.execute("SELECT edit_cursor FROM projects WHERE id = ?", (project_id,)).fetchone()
            cursor = int(row["edit_cursor"] or 0) if row else 0
            return conn.execute(
                "SELECT 1 FROM edit_revisions WHERE project_id = ? AND id > ? LIMIT 1", (project_id, cursor)
            ).fetchone() is not None

    # AI plans -----------------------------------------------------------
    def create_plan(self, project_id: str, instruction: str, plan: dict[str, Any], provider: str, model: str) -> dict[str, Any]:
        plan_id = new_id("pln_")
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO plans (id, project_id, instruction, plan_json, provider, model, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (plan_id, project_id, instruction[:2000], to_json(plan), provider, model, utcnow()),
            )
        return self.get_plan(plan_id)  # type: ignore[return-value]

    def get_plan(self, plan_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM plans WHERE id = ?", (plan_id,)).fetchone()
        return dict(row) if row else None

    def list_plans(self, project_id: str, limit: int = 20) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM plans WHERE project_id = ? ORDER BY created_at DESC LIMIT ?",
                (project_id, limit),
            ).fetchall()
        return [dict(r) for r in rows]

    def set_plan_status(self, plan_id: str, status: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE plans SET status = ?, applied_at = ? WHERE id = ?",
                (status, utcnow() if status == "applied" else None, plan_id),
            )


    # ---------- captions ----------

    def get_captions(self, project_id: str) -> str:
        with self.connect() as conn:
            row = conn.execute("SELECT track_json FROM captions WHERE project_id = ?", (project_id,)).fetchone()
        return row["track_json"] if row else ""

    def save_captions(self, project_id: str, payload: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO captions (project_id, track_json, updated_at) VALUES (?, ?, ?)"
                " ON CONFLICT(project_id) DO UPDATE SET track_json = excluded.track_json,"
                " updated_at = excluded.updated_at",
                (project_id, payload, utcnow()),
            )

    def delete_captions(self, project_id: str) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM captions WHERE project_id = ?", (project_id,))

    def get_edit_json(self, project_id: str) -> str:
        with self.connect() as conn:
            row = conn.execute("SELECT edit_json FROM projects WHERE id = ?", (project_id,)).fetchone()
        return (row["edit_json"] if row and row["edit_json"] else "")

    def save_edit_json(self, project_id: str, payload: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE projects SET edit_json = ?, updated_at = ? WHERE id = ?",
                (payload, utcnow(), project_id),
            )

    # jobs ---------------------------------------------------------------
    def create_job(self, project_id: str, kind: str, params: dict[str, Any], output_name: str) -> dict[str, Any]:
        job_id = new_id("job_")
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO jobs (id, project_id, kind, status, params_json, output_name, created_at)"
                " VALUES (?, ?, ?, 'queued', ?, ?, ?)",
                (job_id, project_id, kind, to_json(params), output_name, utcnow()),
            )
        return self.get_job(job_id)  # type: ignore[return-value]

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return dict(row) if row else None

    def update_job(self, job_id: str, **fields: Any) -> None:
        allowed = {"status", "progress", "message", "error", "output_path", "output_name", "started_at", "finished_at"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return
        assignments = ", ".join(f"{key} = ?" for key in updates)
        with self.connect() as conn:
            conn.execute(f"UPDATE jobs SET {assignments} WHERE id = ?", (*updates.values(), job_id))

    def list_jobs(self, project_id: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
        with self.connect() as conn:
            if project_id:
                rows = conn.execute(
                    "SELECT * FROM jobs WHERE project_id = ? ORDER BY created_at DESC LIMIT ?",
                    (project_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?", (limit,)
                ).fetchall()
        return [dict(r) for r in rows]

    def delete_job(self, job_id: str) -> dict[str, Any] | None:
        job = self.get_job(job_id)
        if not job:
            return None
        with self.connect() as conn:
            conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
        return job

    def reset_stale_jobs(self) -> int:
        """Jobs left running by a crash or a restart are marked failed, not lost."""
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE jobs SET status = 'failed', error = ?, finished_at = ?"
                " WHERE status IN ('queued', 'running')",
                ("The app restarted before this job finished.", utcnow()),
            )
        return cur.rowcount

    # assets -------------------------------------------------------------
    def add_asset(self, **fields: Any) -> dict[str, Any]:
        asset_id = fields.pop("id", None) or new_id("ast_")
        fields.setdefault("created_at", utcnow())
        fields["id"] = asset_id
        columns = ", ".join(fields)
        placeholders = ", ".join("?" for _ in fields)
        with self.connect() as conn:
            conn.execute(f"INSERT INTO assets ({columns}) VALUES ({placeholders})", tuple(fields.values()))
            conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (utcnow(), fields["project_id"]))
            row = conn.execute("SELECT * FROM assets WHERE id = ?", (asset_id,)).fetchone()
        return dict(row)

    def get_asset(self, asset_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM assets WHERE id = ?", (asset_id,)).fetchone()
        return dict(row) if row else None

    def delete_asset(self, asset_id: str) -> dict[str, Any] | None:
        asset = self.get_asset(asset_id)
        if not asset:
            return None
        with self.connect() as conn:
            conn.execute("DELETE FROM assets WHERE id = ?", (asset_id,))
            conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (utcnow(), asset["project_id"]))
        return asset

    # settings -----------------------------------------------------------
    def upsert_provider(self, **fields: Any) -> dict[str, Any]:
        now = utcnow()
        fields.setdefault("id", new_id("aip_"))
        fields.setdefault("created_at", now)
        fields["updated_at"] = now
        columns = ", ".join(fields)
        placeholders = ", ".join("?" for _ in fields)
        updates = ", ".join(f"{k} = excluded.{k}" for k in fields if k not in {"id", "created_at"})
        with self.connect() as conn:
            conn.execute(
                f"INSERT INTO ai_providers ({columns}) VALUES ({placeholders})"
                f" ON CONFLICT(provider, purpose) DO UPDATE SET {updates}",
                tuple(fields.values()),
            )
            row = conn.execute(
                "SELECT * FROM ai_providers WHERE provider = ? AND purpose = ?",
                (fields["provider"], fields["purpose"]),
            ).fetchone()
        return dict(row)

    def list_providers(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM ai_providers ORDER BY created_at ASC").fetchall()
        return [dict(r) for r in rows]

    def get_provider(self, provider: str, purpose: str = "planning") -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM ai_providers WHERE provider = ? AND purpose = ?", (provider, purpose)
            ).fetchone()
        return dict(row) if row else None

    def delete_provider(self, provider: str, purpose: str = "planning") -> bool:
        with self.connect() as conn:
            cur = conn.execute(
                "DELETE FROM ai_providers WHERE provider = ? AND purpose = ?", (provider, purpose)
            )
        return cur.rowcount > 0

    def record_test(self, provider: str, purpose: str, ok: bool, message: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE ai_providers SET last_test_at = ?, last_test_ok = ?, last_test_message = ?, updated_at = ?"
                " WHERE provider = ? AND purpose = ?",
                (utcnow(), 1 if ok else 0, message[:500], utcnow(), provider, purpose),
            )

    # activity -----------------------------------------------------------
    def log_activity(self, action: str, detail: str = "", project_id: str | None = None) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO activity (project_id, action, detail, created_at) VALUES (?, ?, ?, ?)",
                (project_id, action, detail[:500], utcnow()),
            )

    def recent_activity(self, limit: int = 20) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM activity ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]

    def stats(self) -> dict[str, Any]:
        with self.connect() as conn:
            projects = conn.execute("SELECT COUNT(*) AS c FROM projects").fetchone()["c"]
            videos = conn.execute("SELECT COUNT(*) AS c FROM assets WHERE kind = 'video'").fetchone()["c"]
            assets = conn.execute("SELECT COUNT(*) AS c FROM assets").fetchone()["c"]
            bytes_total = conn.execute("SELECT COALESCE(SUM(size_bytes), 0) AS s FROM assets").fetchone()["s"]
            providers = conn.execute("SELECT COUNT(*) AS c FROM ai_providers").fetchone()["c"]
        return {
            "projects": projects,
            "videos": videos,
            "assets": assets,
            "bytes": int(bytes_total),
            "providers": providers,
        }


def to_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, default=str)
