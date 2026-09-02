from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from schemas import ProjectData
from longboard_schemas import LongBoardProject
from longboard_rules import catalogue_payload, default_documents, preview_rows as long_board_preview_rows
from rules import preview_rows
from storage import (
    delete_long_board_project,
    delete_project,
    get_long_board_project,
    get_project,
    list_long_board_projects,
    list_projects,
    save_long_board_project,
    save_project,
    init_db,
)
from docgen import (
    build_checklist,
    checklist_download_filename,
    doc_to_bytes,
    generate_pack,
    pack_download_filename,
)
from pdfconvert import (
    ConversionError,
    ConversionUnavailableError,
    InvalidConversionInput,
    convert_word_payload,
    converter_status,
)
from longboard_docgen import (
    build_checklist as build_long_board_checklist,
    checklist_filename as long_board_checklist_filename,
    doc_to_bytes as long_board_doc_to_bytes,
    generate_pack as generate_long_board_pack,
    pack_filename as long_board_pack_filename,
)


BASE_DIR = Path(__file__).parent
app = FastAPI(title="A1 Signing Automation", version="0.2.0")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.on_event("startup")
def startup():
    init_db()


@app.get("/")
def index():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/long-board")
def long_board_index():
    return FileResponse(BASE_DIR / "static" / "longboard.html")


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


@app.get("/api/long-board/catalogue")
def long_board_catalogue():
    return catalogue_payload()


@app.get("/api/long-board/projects")
def long_board_projects_list():
    return list_long_board_projects()


@app.post("/api/long-board/projects")
def long_board_projects_save(project: LongBoardProject):
    if not project.documents:
        project.documents = default_documents()
    return save_long_board_project(project)


@app.get("/api/long-board/projects/{project_id}")
def long_board_projects_get(project_id: str):
    project = get_long_board_project(project_id)
    if not project:
        raise HTTPException(404, "Long-board project not found")
    return project


@app.delete("/api/long-board/projects/{project_id}")
def long_board_projects_delete(project_id: str):
    delete_long_board_project(project_id)
    return {"ok": True}


@app.post("/api/long-board/preview")
def long_board_preview(project: LongBoardProject):
    return {"rows": long_board_preview_rows(project)}


@app.post("/api/long-board/generate/checklist")
def generate_long_board_checklist_endpoint(project: LongBoardProject):
    document = build_long_board_checklist(project)
    filename = long_board_checklist_filename(project)
    return Response(
        content=long_board_doc_to_bytes(document),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"},
    )


@app.post("/api/long-board/generate/pack")
def generate_long_board_pack_endpoint(
    project: LongBoardProject,
    party: str = Query(
        "all",
        pattern="^(all|issuer_counsel|sponsor_counsel|auditor|overseas_counsel|share_registrar|receiving_bank|company|other)$",
    ),
):
    payload = generate_long_board_pack(project, party=party)
    filename = long_board_pack_filename(project, party)
    return Response(
        content=payload,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"},
    )


@app.get("/api/convert/word-to-pdf/status")
def word_to_pdf_status():
    return converter_status()


@app.post("/api/convert/word-to-pdf")
async def word_to_pdf(request: Request, filename: str = Query(..., min_length=1, max_length=255)):
    payload = await request.body()
    try:
        result = convert_word_payload(payload, filename)
    except InvalidConversionInput as exc:
        raise HTTPException(400, str(exc)) from exc
    except ConversionUnavailableError as exc:
        raise HTTPException(503, str(exc)) from exc
    except ConversionError as exc:
        raise HTTPException(422, str(exc)) from exc

    return Response(
        content=result.content,
        media_type=result.media_type,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(result.filename)}",
            "X-Converted-Files": str(result.converted_files),
        },
    )
