"""Local HTTP API. Bound to 127.0.0.1 by the server, not this router."""

from __future__ import annotations

import asyncio
import json
import shutil
from pathlib import Path
from typing import Literal, Optional

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel, Field

from app.config import DATA_DIR, UI_DIR
from app.db.database import init_project_db, new_id, project_db, project_dir, registry, utc_now
from app.services.agent_service import (
    ensure_default_agents,
    mark_agents_configured,
    mirror_linked_agents,
    mirror_project_agents,
    validate_agent_file,
)
from app.services.chat_search import search_chats
from app.services.chat_service import reply_events
from app.services.export_service import message_rows, to_docx, to_pdf, to_txt
from app.services.llm_service import runtime_status
from app.services.metrics_service import chat_report, drop_chat, project_report
from app.services.sync_service import (
    OCR_IMAGE_NAMES,
    SOURCE_GROUPS,
    index_status,
    mark_index,
    parse_source_formats,
    run_ready,
    schedule_sync,
    sync_project,
    watch_folder,
)
router = APIRouter()


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    folder: str


class RenameIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)


class MessageIn(BaseModel):
    text: str = Field(min_length=1, max_length=8000)


class SearchIn(BaseModel):
    query: str = Field(default="", max_length=500)


class SettingsIn(BaseModel):
    temperature: float = Field(ge=0, le=1.5)
    top_p: float = Field(ge=0.05, le=1)
    top_k: int = Field(ge=1, le=100)
    context: int = Field(ge=512, le=8192)
    ocr_enabled: bool = True
    ocr_formats: str = "jpeg,png,tiff,webp,pdf"
    source_formats: Optional[str] = None
    rag_projects: str = ""


class ExportIn(BaseModel):
    fmt: Literal["pdf", "txt", "docx"] = "txt"
    path: str = ""


class CatalogAgentIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    role: str = Field(min_length=1, max_length=200)
    file_path: str = Field(min_length=1)


class ProjectAgentsIn(BaseModel):
    ids: list[str] = Field(default_factory=list)


def _stored_formats(body: SettingsIn) -> tuple[str, str]:
    if body.source_formats is not None:
        enabled = parse_source_formats(body.source_formats, None)
    else:
        enabled = parse_source_formats(None, body.ocr_formats)
    images = [name for name in enabled if name in OCR_IMAGE_NAMES]
    return ",".join(enabled), ",".join(images)


async def _stored_projects(project_id: str, raw: str) -> str:
    wanted = []
    seen = set()
    for part in raw.split(","):
        item = part.strip()
        if not item or item == project_id or item in seen:
            continue
        seen.add(item)
        wanted.append(item)
    if not wanted:
        return ""
    async with registry() as db:
        rows = await (await db.execute("SELECT id FROM projects")).fetchall()
    known = {row["id"] for row in rows}
    return ",".join(item for item in wanted if item in known)


@router.get("/")
async def index() -> HTMLResponse:
    return HTMLResponse((UI_DIR / "index.html").read_text(encoding="utf-8"))


@router.get("/api/runtime")
async def runtime() -> dict:
    return runtime_status()


@router.post("/api/pick-folder")
async def pick_folder() -> dict:
    def choose() -> str:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        selected = filedialog.askdirectory()
        root.destroy()
        return selected or ""

    path = await asyncio.to_thread(choose)
    return {"path": path}


@router.post("/api/pick-file")
async def pick_file() -> dict:
    def choose() -> str:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        selected = filedialog.askopenfilename(
            filetypes=[("Markdown", "*.md"), ("All files", "*.*")],
        )
        root.destroy()
        return selected or ""

    path = await asyncio.to_thread(choose)
    return {"path": path}


@router.post("/api/search")
async def search_messages(body: SearchIn) -> list[dict]:
    return await search_chats(body.query)


@router.get("/api/projects")
async def list_projects() -> list[dict]:
    async with registry() as db:
        rows = await (await db.execute("SELECT id, name, folder, created_at FROM projects ORDER BY created_at")).fetchall()
    result = []
    for row in rows:
        async with project_db(row["id"]) as db:
            count = await (await db.execute("SELECT COUNT(*) AS n FROM chats")).fetchone()
        indexed = await index_status(row["id"])
        result.append({**dict(row), "chats": count["n"], **indexed})
    return result


@router.post("/api/projects")
async def create_project(body: ProjectIn) -> dict:
    folder = Path(body.folder)
    if not folder.is_dir():
        raise HTTPException(status_code=400, detail="Choose an existing document folder.")
    project_id = new_id()
    chat_id = new_id()
    await init_project_db(project_id)
    async with registry() as db:
        await db.execute(
            "INSERT INTO projects(id, name, folder, created_at) VALUES (?, ?, ?, ?)",
            (project_id, body.name.strip(), str(folder), utc_now()),
        )
    async with project_db(project_id) as db:
        await db.execute(
            "INSERT INTO chats(id, name, created_at) VALUES (?, ?, ?)",
            (chat_id, "Chat 1", utc_now()),
        )
    await mark_index(project_id, "pending")
    await ensure_default_agents(project_id)
    watch_folder(project_id, str(folder))
    schedule_sync(project_id)
    return {"id": project_id, "chat_id": chat_id, "index_state": "pending"}


@router.patch("/api/projects/{project_id}")
async def rename_project(project_id: str, body: RenameIn) -> dict:
    async with registry() as db:
        cursor = await db.execute("UPDATE projects SET name = ? WHERE id = ?", (body.name.strip(), project_id))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Project not found.")
    return {"ok": True}


@router.delete("/api/projects/{project_id}")
async def delete_project(project_id: str) -> dict:
    async with registry() as db:
        await db.execute("DELETE FROM project_agents WHERE project_id = ?", (project_id,))
        await db.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    shutil.rmtree(project_dir(project_id), ignore_errors=True)
    return {"ok": True}


@router.post("/api/projects/{project_id}/sync")
async def sync_now(project_id: str) -> dict:
    try:
        return await sync_project(project_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/projects/{project_id}/chats")
async def list_chats(project_id: str) -> list[dict]:
    async with project_db(project_id) as db:
        rows = await (await db.execute("SELECT id, name, created_at FROM chats ORDER BY created_at")).fetchall()
    return [dict(row) for row in rows]


async def _require_index(project_id: str) -> None:
    detail = await run_ready(project_id)
    if detail:
        raise HTTPException(status_code=409, detail=detail)


@router.post("/api/projects/{project_id}/chats")
async def create_chat(project_id: str) -> dict:
    await _require_index(project_id)
    chat_id = new_id()
    async with project_db(project_id) as db:
        count = await (await db.execute("SELECT COUNT(*) AS n FROM chats")).fetchone()
        await db.execute(
            "INSERT INTO chats(id, name, created_at) VALUES (?, ?, ?)",
            (chat_id, f"Chat {count['n'] + 1}", utc_now()),
        )
    return {"id": chat_id}


@router.patch("/api/projects/{project_id}/chats/{chat_id}")
async def rename_chat(project_id: str, chat_id: str, body: RenameIn) -> dict:
    async with project_db(project_id) as db:
        cursor = await db.execute("UPDATE chats SET name = ? WHERE id = ?", (body.name.strip(), chat_id))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Chat not found.")
    return {"ok": True}


@router.delete("/api/projects/{project_id}/chats/{chat_id}")
async def delete_chat(project_id: str, chat_id: str) -> dict:
    async with project_db(project_id) as db:
        cursor = await db.execute("DELETE FROM chats WHERE id = ?", (chat_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Chat not found.")
        await db.execute("DELETE FROM messages WHERE chat_id = ?", (chat_id,))
        await db.execute("DELETE FROM token_usage WHERE chat_id = ?", (chat_id,))
        await db.execute("DELETE FROM traces WHERE chat_id = ?", (chat_id,))
    await drop_chat(project_id, chat_id)
    return {"ok": True}


@router.get("/api/projects/{project_id}/metrics")
async def project_metrics(project_id: str) -> dict:
    async with registry() as db:
        project = await (await db.execute("SELECT name FROM projects WHERE id = ?", (project_id,))).fetchone()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    report = await project_report(project_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    report["title"] = project["name"]
    return report


@router.get("/api/projects/{project_id}/chats/{chat_id}/metrics")
async def chat_metrics(project_id: str, chat_id: str) -> dict:
    report = await chat_report(project_id, chat_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Chat not found.")
    return report


@router.get("/api/projects/{project_id}/chats/{chat_id}/messages")
async def list_messages(project_id: str, chat_id: str) -> list[dict]:
    async with project_db(project_id) as db:
        rows = await (
            await db.execute(
                """SELECT m.id, m.role, m.content, m.created_at,
                          u.prompt_tokens, u.completion_tokens, u.elapsed_ms
                   FROM messages m
                   LEFT JOIN token_usage u ON u.message_id = m.id
                   WHERE m.chat_id = ?
                   ORDER BY m.created_at""",
                (chat_id,),
            )
        ).fetchall()
    return [dict(row) for row in rows]


@router.post("/api/projects/{project_id}/chats/{chat_id}/messages")
async def send_message(project_id: str, chat_id: str, body: MessageIn) -> StreamingResponse:
    await _require_index(project_id)

    async def ndjson():
        async for event in reply_events(project_id, chat_id, body.text.strip()):
            yield (json.dumps(event, ensure_ascii=False) + "\n").encode("utf-8")

    return StreamingResponse(
        ndjson(),
        media_type="application/x-ndjson; charset=utf-8",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/api/projects/{project_id}/chats/{chat_id}/files")
async def upload_file(project_id: str, chat_id: str, file: UploadFile = File(...)) -> dict:
    async with registry() as db:
        row = await (await db.execute("SELECT folder FROM projects WHERE id = ?", (project_id,))).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    name = Path(file.filename or "file").name
    dest = Path(row["folder"]) / name
    dest.write_bytes(await file.read())
    schedule_sync(project_id)
    return {"saved": str(dest), "chat_id": chat_id}


def _count_files(folder: Path) -> int:
    if not folder.is_dir():
        return 0
    count = 0
    stack = [folder]
    while stack:
        current = stack.pop()
        try:
            children = list(current.iterdir())
        except OSError:
            continue
        for child in children:
            try:
                if child.is_dir():
                    stack.append(child)
                elif child.is_file():
                    count += 1
            except OSError:
                continue
    return count


def _export_dest(name: str, fmt: str, chosen: str) -> Path:
    suffix = {"pdf": ".pdf", "docx": ".docx"}.get(fmt, ".txt")
    if chosen:
        dest = Path(chosen)
        if dest.suffix.lower() != suffix:
            dest = dest.with_suffix(suffix)
    else:
        folder = DATA_DIR / "exports"
        folder.mkdir(parents=True, exist_ok=True)
        safe = "".join(ch for ch in name if ch.isalnum() or ch in " _-").strip() or "chat"
        dest = folder / f"{safe}{suffix}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    return dest


@router.post("/api/projects/{project_id}/chats/{chat_id}/export")
async def export_chat(project_id: str, chat_id: str, body: ExportIn) -> dict:
    try:
        name, rows = await message_rows(project_id, chat_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    dest = _export_dest(name, body.fmt, body.path.strip())
    try:
        if body.fmt == "pdf":
            await asyncio.to_thread(to_pdf, name, rows, dest)
        elif body.fmt == "docx":
            await asyncio.to_thread(to_docx, name, rows, dest)
        else:
            await asyncio.to_thread(to_txt, name, rows, dest)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"path": str(dest)}


@router.get("/api/projects/{project_id}/settings")
async def get_settings(project_id: str) -> dict:
    async with project_db(project_id) as db:
        rows = await (await db.execute("SELECT key, value FROM settings")).fetchall()
    values = {row["key"]: row["value"] for row in rows}
    return {
        "temperature": float(values.get("temperature", "0.6")),
        "top_p": float(values.get("top_p", "0.9")),
        "top_k": int(values.get("top_k", "20")),
        "context": int(values.get("context", "4096")),
        "ocr_enabled": values.get("ocr_enabled", "1") == "1",
        "ocr_formats": ",".join(
            parse_source_formats(
                values["source_formats"] if "source_formats" in values else None,
                values["ocr_formats"] if "ocr_formats" in values else None,
            )
        ),
        "source_groups": [{"id": group, "formats": list(names)} for group, names in SOURCE_GROUPS],
        "rag_projects": values.get("rag_projects", ""),
    }


@router.put("/api/projects/{project_id}/settings")
async def put_settings(project_id: str, body: SettingsIn) -> dict:
    source_formats, image_formats = _stored_formats(body)
    pairs = {
        "temperature": str(body.temperature),
        "top_p": str(body.top_p),
        "top_k": str(body.top_k),
        "context": str(body.context),
        "ocr_enabled": "1" if body.ocr_enabled else "0",
        "ocr_formats": image_formats,
        "source_formats": source_formats,
        "rag_projects": await _stored_projects(project_id, body.rag_projects),
    }
    async with project_db(project_id) as db:
        for key, value in pairs.items():
            await db.execute(
                "INSERT INTO settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )
    return pairs


def _checked_file(path: str) -> str:
    resolved = str(Path(path).expanduser().resolve())
    try:
        validate_agent_file(resolved)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return resolved


@router.get("/api/agents")
async def list_catalog() -> list[dict]:
    async with registry() as db:
        rows = await (
            await db.execute("SELECT id, name, role, file_path FROM agents ORDER BY name")
        ).fetchall()
    return [dict(row) for row in rows]


@router.post("/api/agents")
async def create_catalog_agent(body: CatalogAgentIn) -> dict:
    file_path = _checked_file(body.file_path)
    agent_id = new_id()
    now = utc_now()
    async with registry() as db:
        await db.execute(
            """INSERT INTO agents(id, name, role, file_path, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (agent_id, body.name.strip(), body.role.strip(), file_path, now, now),
        )
    return {"id": agent_id}


@router.patch("/api/agents/{agent_id}")
async def update_catalog_agent(agent_id: str, body: CatalogAgentIn) -> dict:
    file_path = _checked_file(body.file_path)
    async with registry() as db:
        cursor = await db.execute(
            """UPDATE agents SET name = ?, role = ?, file_path = ?, updated_at = ?
               WHERE id = ?""",
            (body.name.strip(), body.role.strip(), file_path, utc_now(), agent_id),
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Agent not found.")
    await mirror_linked_agents()
    return {"ok": True}


@router.delete("/api/agents/{agent_id}")
async def delete_catalog_agent(agent_id: str) -> dict:
    async with registry() as db:
        await db.execute("DELETE FROM project_agents WHERE agent_id = ?", (agent_id,))
        cursor = await db.execute("DELETE FROM agents WHERE id = ?", (agent_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Agent not found.")
    await mirror_linked_agents()
    return {"ok": True}


@router.get("/api/projects/{project_id}/agents")
async def list_project_agents(project_id: str) -> list[dict]:
    await ensure_default_agents(project_id)
    async with registry() as db:
        rows = await (
            await db.execute(
                """SELECT a.id, a.name, a.role, a.file_path,
                          CASE WHEN pa.agent_id IS NULL THEN 0 ELSE 1 END AS enabled
                   FROM agents a
                   LEFT JOIN project_agents pa
                     ON pa.agent_id = a.id AND pa.project_id = ?
                   ORDER BY a.name""",
                (project_id,),
            )
        ).fetchall()
    return [{**dict(row), "enabled": bool(row["enabled"])} for row in rows]


@router.put("/api/projects/{project_id}/agents")
async def set_project_agents(project_id: str, body: ProjectAgentsIn) -> dict:
    async with registry() as db:
        project = await (await db.execute("SELECT id FROM projects WHERE id = ?", (project_id,))).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found.")
        unique = list(dict.fromkeys(body.ids))
        for agent_id in unique:
            found = await (await db.execute("SELECT id FROM agents WHERE id = ?", (agent_id,))).fetchone()
            if found is None:
                raise HTTPException(status_code=400, detail="Agent not found.")
        await db.execute("DELETE FROM project_agents WHERE project_id = ?", (project_id,))
        for agent_id in unique:
            await db.execute(
                "INSERT INTO project_agents(project_id, agent_id) VALUES (?, ?)",
                (project_id, agent_id),
            )
    await mark_agents_configured(project_id)
    await mirror_project_agents(project_id)
    return {"ok": True}


@router.get("/api/projects/{project_id}/schema")
async def project_schema(project_id: str) -> dict:
    async with registry() as db:
        project = await (await db.execute("SELECT name, folder FROM projects WHERE id = ?", (project_id,))).fetchone()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    async with project_db(project_id) as db:
        chunks = await (await db.execute("SELECT COUNT(*) AS n FROM chunks")).fetchone()
        chats = await (await db.execute("SELECT COUNT(*) AS n FROM chats")).fetchone()
        messages = await (await db.execute("SELECT COUNT(*) AS n FROM messages")).fetchone()
    async with registry() as db:
        rows = await (
            await db.execute(
                """SELECT a.name FROM agents a
                   JOIN project_agents pa ON pa.agent_id = a.id
                   WHERE pa.project_id = ?
                   ORDER BY a.name""",
                (project_id,),
            )
        ).fetchall()
    names = [row["name"] for row in rows]
    files_n = _count_files(Path(project["folder"]))
    return {
        "name": project["name"],
        "folder": project["folder"],
        "files": files_n,
        "chunks": chunks["n"],
        "chats": chats["n"],
        "messages": messages["n"],
        "agents": len(names),
        "agent_names": names,
    }
