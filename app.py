from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from schemas import ProjectData
from rules import preview_rows
from storage import delete_project, get_project, list_projects, save_project, init_db
from docgen import (
    build_checklist,
    checklist_download_filename,
    doc_to_bytes,
    generate_pack,
    pack_download_filename,
)


BASE_DIR = Path(__file__).parent
app = FastAPI(title="A1 Signing Automation", version="0.1.0")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.on_event("startup")
def startup():
    init_db()


@app.get("/")
def index():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/api/projects")
def projects_list():
    return list_projects()


@app.post("/api/projects")
def projects_save(project: ProjectData):
    return save_project(project)


@app.get("/api/projects/{project_id}")
def projects_get(project_id: str):
    project = get_project(project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    return project


@app.delete("/api/projects/{project_id}")
def projects_delete(project_id: str):
    delete_project(project_id)
    return {"ok": True}


@app.post("/api/preview")
def preview(project: ProjectData):
    return {"rows": preview_rows(project)}


@app.post("/api/generate/checklist")
def generate_checklist(project: ProjectData):
    doc = build_checklist(project)
    filename = checklist_download_filename(project)
    return Response(
        content=doc_to_bytes(doc),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"},
    )


@app.post("/api/generate/pack")
def generate_signing_pack(project: ProjectData, side: str = Query("all", pattern="^(all|issuer|sponsor)$")):
    payload = generate_pack(project, side=side)
    filename = pack_download_filename(project, side)
    return Response(
        content=payload,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"},
    )
