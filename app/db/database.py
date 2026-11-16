"""Registry database plus one SQLite file per project."""

from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

import aiosqlite

from app.config import PROJECTS_DIR, REGISTRY_PATH
from app.db.models import PROJECT_SCHEMA, REGISTRY_SCHEMA

DEFAULT_SETTINGS = {
    "temperature": "0.6",
    "top_p": "0.9",
    "top_k": "20",
    "context": "4096",
    "ocr_enabled": "1",
    "voice_enabled": "1",
    "language": "ru",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def project_dir(project_id: str) -> Path:
    return PROJECTS_DIR / project_id


def project_db_path(project_id: str) -> Path:
    return project_dir(project_id) / "project.sqlite"


def faiss_path(project_id: str) -> Path:
    return project_dir(project_id) / "vectors.faiss"


async def _apply(db: aiosqlite.Connection, script: str) -> None:
    await db.executescript(script)
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")


async def init_registry() -> None:
    PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(REGISTRY_PATH) as db:
        await _apply(db, REGISTRY_SCHEMA)
        await db.commit()


async def init_project_db(project_id: str) -> None:
    project_dir(project_id).mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(project_db_path(project_id)) as db:
        await _apply(db, PROJECT_SCHEMA)
        for key, value in DEFAULT_SETTINGS.items():
            await db.execute(
                "INSERT OR IGNORE INTO settings(key, value) VALUES (?, ?)",
                (key, value),
            )
        await db.commit()


@asynccontextmanager
async def registry():
    db = await aiosqlite.connect(REGISTRY_PATH, timeout=60)
    db.row_factory = aiosqlite.Row
    try:
        yield db
        await db.commit()
    finally:
        await db.close()


@asynccontextmanager
async def project_db(project_id: str):
    db = await aiosqlite.connect(project_db_path(project_id), timeout=60)
    db.row_factory = aiosqlite.Row
    try:
        columns = await (await db.execute("PRAGMA table_info(token_usage)")).fetchall()
        if columns and "elapsed_ms" not in {row[1] for row in columns}:
            await db.execute("ALTER TABLE token_usage ADD COLUMN elapsed_ms INTEGER NOT NULL DEFAULT 0")
        await db.executescript(PROJECT_SCHEMA)
        yield db
        await db.commit()
    finally:
        await db.close()


def new_id() -> str:
    return uuid.uuid4().hex
