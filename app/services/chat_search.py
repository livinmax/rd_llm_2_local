"""Semantic search across chat messages in every project database."""

from __future__ import annotations

import asyncio
import hashlib
import threading

import numpy as np

from app.db.database import project_db, project_db_path, registry
from app.services.rag_service import embed_texts, embeddings_ready

_CACHE_LIMIT = 4000
_MAX_RESULTS = 80
_MIN_SCORE = 0.82
_PASSAGE = 500
_RADIUS = 90
_lock = threading.Lock()
_cache: dict[str, tuple[str, np.ndarray]] = {}


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _passage(text: str) -> str:
    flat = " ".join(text.split())
    return flat[:_PASSAGE]


def _snippet(text: str, query: str) -> str:
    flat = " ".join(text.split())
    folded = flat.casefold()
    needle = query.casefold()
    at = folded.find(needle) if needle else -1
    if at < 0:
        piece = flat[: _RADIUS * 2]
        return piece + ("…" if len(flat) > len(piece) else "")
    start = max(0, at - _RADIUS)
    end = min(len(flat), at + len(needle) + _RADIUS)
    piece = flat[start:end]
    if start:
        piece = "…" + piece
    if end < len(flat):
        piece += "…"
    return piece


def _remember(message_id: str, text: str, vector: np.ndarray) -> None:
    if len(_cache) >= _CACHE_LIMIT:
        _cache.pop(next(iter(_cache)))
    _cache[message_id] = (_digest(text), vector)


def _vectors(rows: list[dict]) -> np.ndarray:
    ordered: list[np.ndarray | None] = [None] * len(rows)
    missing: list[tuple[int, dict]] = []
    with _lock:
        for index, row in enumerate(rows):
            cached = _cache.get(row["message_id"])
            if cached and cached[0] == _digest(row["content"]):
                ordered[index] = cached[1]
            else:
                missing.append((index, row))
    if missing:
        embedded = embed_texts([_passage(row["content"]) for _index, row in missing], "passage: ")
        with _lock:
            for (index, row), vector in zip(missing, embedded):
                _remember(row["message_id"], row["content"], vector)
                ordered[index] = vector
    return np.vstack(ordered)


def _rank_messages(query: str, rows: list[dict]) -> list[dict]:
    needle = " ".join(query.split()).casefold()
    lexical = [row for row in rows if needle in " ".join(row["content"].split()).casefold()]
    lexical.sort(key=lambda row: row["created_at"], reverse=True)
    chosen = {row["message_id"] for row in lexical}
    semantic: list[tuple[float, dict]] = []
    rest = [row for row in rows if row["message_id"] not in chosen]
    if rest and len(needle) >= 2 and embeddings_ready():
        try:
            query_vector = embed_texts([query], "query: ")[0]
            scores = _vectors(rest) @ query_vector
            order = np.argsort(-scores)
            for index in order:
                score = float(scores[int(index)])
                if score < _MIN_SCORE:
                    break
                semantic.append((score, rest[int(index)]))
                if len(lexical) + len(semantic) >= _MAX_RESULTS:
                    break
        except Exception:
            semantic = []
    hits = lexical[:_MAX_RESULTS]
    room = _MAX_RESULTS - len(hits)
    if room > 0:
        hits.extend(row for _score, row in semantic[:room])
    return [
        {
            "project_id": row["project_id"],
            "project_name": row["project_name"],
            "chat_id": row["chat_id"],
            "chat_name": row["chat_name"],
            "message_id": row["message_id"],
            "snippet": _snippet(row["content"], query),
        }
        for row in hits
    ]


async def search_chats(query: str) -> list[dict]:
    text = query.strip()
    if not text:
        return []
    async with registry() as db:
        projects = await (await db.execute("SELECT id, name FROM projects ORDER BY name")).fetchall()
    rows: list[dict] = []
    for project in projects:
        if not project_db_path(project["id"]).is_file():
            continue
        async with project_db(project["id"]) as db:
            found = await (
                await db.execute(
                    """SELECT m.id AS message_id, m.chat_id, m.content, m.created_at, c.name AS chat_name
                       FROM messages m
                       JOIN chats c ON c.id = m.chat_id"""
                )
            ).fetchall()
        for item in found:
            content = (item["content"] or "").strip()
            if not content:
                continue
            rows.append(
                {
                    "project_id": project["id"],
                    "project_name": project["name"],
                    "chat_id": item["chat_id"],
                    "chat_name": item["chat_name"],
                    "message_id": item["message_id"],
                    "content": content,
                    "created_at": item["created_at"] or "",
                }
            )
    return await asyncio.to_thread(_rank_messages, text, rows)
