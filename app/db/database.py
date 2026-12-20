"""Registry database plus one SQLite file per project."""

from __future__ import annotations

import json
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


_CHAT_METRIC_COLUMNS = (
    "chat_id",
    "project_id",
    "turns",
    "completion_tokens",
    "elapsed_ms",
    "errors",
    "truncated",
    "rag_empty",
    "files_used",
    "runs",
    "updated_at",
)
_PROJECT_METRIC_COLUMNS = (
    "project_id",
    "turns",
    "completion_tokens",
    "elapsed_ms",
    "errors",
    "truncated",
    "rag_empty",
    "files_used",
    "updated_at",
)


def _metric_int(row, name: str) -> int:
    try:
        return int(row[name] or 0)
    except (KeyError, IndexError, TypeError, ValueError):
        return 0


async def _slim_metrics(db) -> None:
    """Keep the seven report counters. Older files also stored prompt, RAG, and agent totals."""
    info = await (await db.execute("PRAGMA table_info(chat_metrics)")).fetchall()
    if info and {row[1] for row in info} != set(_CHAT_METRIC_COLUMNS):
        stored = await (await db.execute("SELECT * FROM chat_metrics")).fetchall()
        from app.services.metrics_service import summarize

        await db.execute("ALTER TABLE chat_metrics RENAME TO chat_metrics_old")
        await db.execute(
            """CREATE TABLE chat_metrics (
                   chat_id TEXT PRIMARY KEY,
                   project_id TEXT NOT NULL,
                   turns INTEGER NOT NULL DEFAULT 0,
                   completion_tokens INTEGER NOT NULL DEFAULT 0,
                   elapsed_ms INTEGER NOT NULL DEFAULT 0,
                   errors INTEGER NOT NULL DEFAULT 0,
                   truncated INTEGER NOT NULL DEFAULT 0,
                   rag_empty INTEGER NOT NULL DEFAULT 0,
                   files_used INTEGER NOT NULL DEFAULT 0,
                   runs TEXT NOT NULL DEFAULT '[]',
                   updated_at TEXT NOT NULL
               )"""
        )
        for row in stored:
            try:
                runs = json.loads(row["runs"] or "[]")
            except (KeyError, IndexError, TypeError, json.JSONDecodeError):
                runs = []
            if not isinstance(runs, list):
                runs = []
            totals = summarize(runs) if runs else {
                "turns": _metric_int(row, "turns"),
                "completion_tokens": _metric_int(row, "completion_tokens"),
                "elapsed_ms": _metric_int(row, "elapsed_ms"),
                "errors": _metric_int(row, "errors"),
                "truncated": _metric_int(row, "truncated"),
                "rag_empty": _metric_int(row, "rag_empty"),
                "files_used": _metric_int(row, "files_used"),
            }
            await db.execute(
                """INSERT INTO chat_metrics(
                       chat_id, project_id, turns, completion_tokens, elapsed_ms,
                       errors, truncated, rag_empty, files_used, runs, updated_at
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    row["chat_id"],
                    row["project_id"],
                    totals["turns"],
                    totals["completion_tokens"],
                    totals["elapsed_ms"],
                    totals["errors"],
                    totals["truncated"],
                    totals["rag_empty"],
                    totals["files_used"],
                    json.dumps(runs, ensure_ascii=False),
                    row["updated_at"] if row["updated_at"] else utc_now(),
                ),
            )
        await db.execute("DROP TABLE chat_metrics_old")
    info = await (await db.execute("PRAGMA table_info(project_metrics)")).fetchall()
    if info and {row[1] for row in info} != set(_PROJECT_METRIC_COLUMNS):
        await db.execute("DROP TABLE project_metrics")
        await db.execute(
            """CREATE TABLE project_metrics (
                   project_id TEXT PRIMARY KEY,
                   turns INTEGER NOT NULL DEFAULT 0,
                   completion_tokens INTEGER NOT NULL DEFAULT 0,
                   elapsed_ms INTEGER NOT NULL DEFAULT 0,
                   errors INTEGER NOT NULL DEFAULT 0,
                   truncated INTEGER NOT NULL DEFAULT 0,
                   rag_empty INTEGER NOT NULL DEFAULT 0,
                   files_used INTEGER NOT NULL DEFAULT 0,
                   updated_at TEXT NOT NULL
               )"""
        )


async def _ensure_fts(db) -> None:
    """Lexical candidates come from FTS, so a question does not load every chunk.

    The index is a normal FTS table. External-content rebuild breaks on the
    SQLite build shipped with the portable runtime.
    """
    existing = await (
        await db.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'chunks_fts'")
    ).fetchone()
    if existing is not None and "content=" in str(existing["sql"] or ""):
        await db.execute("DROP TABLE chunks_fts")
        await db.execute("DROP TRIGGER IF EXISTS chunks_ai")
        await db.execute("DROP TRIGGER IF EXISTS chunks_ad")
    await db.execute(
        """CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
               chunk_id UNINDEXED,
               body,
               tokenize='unicode61 remove_diacritics 0'
           )"""
    )
    await db.execute(
        """CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks BEGIN
               INSERT INTO chunks_fts(chunk_id, body) VALUES (new.id, new.text);
           END"""
    )
    await db.execute(
        """CREATE TRIGGER IF NOT EXISTS chunks_ad AFTER DELETE ON chunks BEGIN
               DELETE FROM chunks_fts WHERE chunk_id = old.id;
           END"""
    )
    fts_n = int((await (await db.execute("SELECT COUNT(*) AS n FROM chunks_fts")).fetchone())["n"])
    chunk_n = int((await (await db.execute("SELECT COUNT(*) AS n FROM chunks")).fetchone())["n"])
    if fts_n != chunk_n:
        await db.execute("DELETE FROM chunks_fts")
        await db.execute("INSERT INTO chunks_fts(chunk_id, body) SELECT id, text FROM chunks")


@asynccontextmanager
async def project_db(project_id: str):
    db = await aiosqlite.connect(project_db_path(project_id), timeout=60)
    db.row_factory = aiosqlite.Row
    try:
        columns = await (await db.execute("PRAGMA table_info(token_usage)")).fetchall()
        if columns and "elapsed_ms" not in {row[1] for row in columns}:
            await db.execute("ALTER TABLE token_usage ADD COLUMN elapsed_ms INTEGER NOT NULL DEFAULT 0")
        await db.executescript(PROJECT_SCHEMA)
        await _slim_metrics(db)
        await _ensure_fts(db)
        yield db
        await db.commit()
    finally:
        await db.close()


def new_id() -> str:
    return uuid.uuid4().hex
