"""Error log and per-request timing chain."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from app.config import LOG_RETENTION_HOURS
from app.db.database import new_id, project_db, registry, utc_now


async def log_error(project_id: str, program: str, file_name: str, message: str) -> None:
    async with project_db(project_id) as db:
        await db.execute(
            "INSERT INTO logs(id, program, file, level, message, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (new_id(), program, file_name, "error", message[:2000], utc_now()),
        )


@asynccontextmanager
async def span(project_id: str, chat_id: str | None, program: str, detail: str = ""):
    started = utc_now()
    trace_id = new_id()
    try:
        yield
    except Exception as exc:
        await log_error(project_id, program, "", str(exc))
        detail = f"{detail} error={exc}".strip()
        raise
    finally:
        async with project_db(project_id) as db:
            await db.execute(
                """INSERT INTO traces(id, chat_id, program, started_at, ended_at, detail)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (trace_id, chat_id, program, started, utc_now(), detail[:1000]),
            )


async def purge_old_logs() -> None:
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=LOG_RETENTION_HOURS)).isoformat()
    async with registry() as db:
        rows = await (await db.execute("SELECT id FROM projects")).fetchall()
    for row in rows:
        async with project_db(row["id"]) as db:
            await db.execute("DELETE FROM logs WHERE created_at < ?", (cutoff,))
            await db.execute("DELETE FROM traces WHERE started_at < ?", (cutoff,))
