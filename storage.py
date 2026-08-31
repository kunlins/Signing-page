from __future__ import annotations

import json
import sqlite3
import uuid
from pathlib import Path
from datetime import datetime, timezone

from schemas import ProjectData


DB_PATH = Path(__file__).with_name("a1_signing.db")


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                data TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_project(project: ProjectData) -> ProjectData:
    init_db()
    project_id = project.id or str(uuid.uuid4())
    project.id = project_id
    payload = project.model_dump_json()
    now = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO projects(id, name, data, updated_at) VALUES(?, ?, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET name=excluded.name, data=excluded.data, updated_at=excluded.updated_at",
            (project_id, project.project_name, payload, now),
        )
        conn.commit()
    return project


def list_projects() -> list[dict]:
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute("SELECT id, name, updated_at FROM projects ORDER BY updated_at DESC").fetchall()
    return [{"id": r[0], "project_name": r[1], "updated_at": r[2]} for r in rows]


def get_project(project_id: str) -> ProjectData | None:
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute("SELECT data FROM projects WHERE id=?", (project_id,)).fetchone()
    if not row:
        return None
    return ProjectData.model_validate_json(row[0])


def delete_project(project_id: str) -> None:
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("DELETE FROM projects WHERE id=?", (project_id,))
        conn.commit()
