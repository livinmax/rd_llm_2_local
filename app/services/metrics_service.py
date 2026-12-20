"""Chat and project totals. Averages are per turn on a chat and per chat on a project."""

from __future__ import annotations

import json

from app.db.database import project_db, utc_now

_FIELDS = (
    "turns",
    "completion_tokens",
    "elapsed_ms",
    "errors",
    "truncated",
    "rag_empty",
    "files_used",
)
_RUN_CAP = 60


def _step(run: dict, step_id: str) -> dict | None:
    for step in run.get("steps") or []:
        if step.get("id") == step_id:
            return step
    return None


def summarize(runs: list[dict]) -> dict:
    totals = {name: 0 for name in _FIELDS}
    paths: set[str] = set()
    totals["turns"] = len(runs)
    for run in runs:
        totals["completion_tokens"] += int(run.get("completion_tokens") or 0)
        totals["elapsed_ms"] += int(run.get("elapsed_ms") or 0)
        if not run.get("ok", True):
            totals["errors"] += 1
        if run.get("truncated"):
            totals["truncated"] += 1
        rag = _step(run, "rag")
        if rag and not rag.get("skipped") and rag.get("empty"):
            totals["rag_empty"] += 1
        for item in run.get("files") or []:
            path = str(item.get("path") or "").strip()
            if path:
                paths.add(path)
    totals["files_used"] = len(paths)
    return totals


def _loads(raw: str | None) -> list[dict]:
    try:
        data = json.loads(raw or "[]")
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []


def _mean(total: int, count: int) -> float | None:
    if count <= 0:
        return None
    return round(total / count, 1)


def _pack(totals: dict, per: int, files_avg: float | None = None) -> dict:
    packed = {}
    for name in _FIELDS:
        if name == "turns":
            avg = None
        elif name == "files_used" and files_avg is not None:
            avg = files_avg
        else:
            avg = _mean(int(totals[name]), per)
        packed[name] = {"abs": int(totals[name]), "avg": avg}
    return packed


async def record_turn(project_id: str, chat_id: str, run: dict) -> None:
    async with project_db(project_id) as db:
        row = await (
            await db.execute("SELECT runs FROM chat_metrics WHERE chat_id = ?", (chat_id,))
        ).fetchone()
        runs = _loads(row["runs"] if row else "[]")
        runs.append(run)
        runs = runs[-_RUN_CAP:]
        totals = summarize(runs)
        payload = json.dumps(runs, ensure_ascii=False)
        await db.execute(
            """INSERT INTO chat_metrics(
                   chat_id, project_id, turns, completion_tokens, elapsed_ms,
                   errors, truncated, rag_empty, files_used, runs, updated_at
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(chat_id) DO UPDATE SET
                 project_id = excluded.project_id,
                 turns = excluded.turns,
                 completion_tokens = excluded.completion_tokens,
                 elapsed_ms = excluded.elapsed_ms,
                 errors = excluded.errors,
                 truncated = excluded.truncated,
                 rag_empty = excluded.rag_empty,
                 files_used = excluded.files_used,
                 runs = excluded.runs,
                 updated_at = excluded.updated_at""",
            (
                chat_id,
                project_id,
                totals["turns"],
                totals["completion_tokens"],
                totals["elapsed_ms"],
                totals["errors"],
                totals["truncated"],
                totals["rag_empty"],
                totals["files_used"],
                payload,
                utc_now(),
            ),
        )
    await refresh_project(project_id)


async def drop_chat(project_id: str, chat_id: str) -> None:
    async with project_db(project_id) as db:
        await db.execute("DELETE FROM chat_metrics WHERE chat_id = ?", (chat_id,))
    await refresh_project(project_id)


async def refresh_project(project_id: str) -> None:
    async with project_db(project_id) as db:
        rows = await (await db.execute("SELECT * FROM chat_metrics WHERE project_id = ?", (project_id,))).fetchall()
        totals = {name: 0 for name in _FIELDS}
        paths: set[str] = set()
        for row in rows:
            for name in _FIELDS:
                if name == "files_used":
                    continue
                totals[name] += int(row[name] or 0)
            for run in _loads(row["runs"]):
                for item in run.get("files") or []:
                    path = str(item.get("path") or "").strip()
                    if path:
                        paths.add(path)
        totals["files_used"] = len(paths)
        await db.execute(
            """INSERT INTO project_metrics(
                   project_id, turns, completion_tokens, elapsed_ms,
                   errors, truncated, rag_empty, files_used, updated_at
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(project_id) DO UPDATE SET
                 turns = excluded.turns,
                 completion_tokens = excluded.completion_tokens,
                 elapsed_ms = excluded.elapsed_ms,
                 errors = excluded.errors,
                 truncated = excluded.truncated,
                 rag_empty = excluded.rag_empty,
                 files_used = excluded.files_used,
                 updated_at = excluded.updated_at""",
            (
                project_id,
                totals["turns"],
                totals["completion_tokens"],
                totals["elapsed_ms"],
                totals["errors"],
                totals["truncated"],
                totals["rag_empty"],
                totals["files_used"],
                utc_now(),
            ),
        )


def _public_run(run: dict) -> dict:
    return {
        "message_id": run.get("message_id") or "",
        "at": run.get("at") or "",
        "question": run.get("question") or "",
        "route": run.get("route") or "",
        "work": run.get("work") or "",
        "ok": bool(run.get("ok", True)),
        "truncated": bool(run.get("truncated")),
        "prompt_tokens": int(run.get("prompt_tokens") or 0),
        "completion_tokens": int(run.get("completion_tokens") or 0),
        "elapsed_ms": int(run.get("elapsed_ms") or 0),
        "steps": run.get("steps") or [],
        "files": run.get("files") or [],
    }


async def chat_report(project_id: str, chat_id: str) -> dict | None:
    async with project_db(project_id) as db:
        chat = await (await db.execute("SELECT name FROM chats WHERE id = ?", (chat_id,))).fetchone()
        if chat is None:
            return None
        row = await (
            await db.execute("SELECT * FROM chat_metrics WHERE chat_id = ?", (chat_id,))
        ).fetchone()
    totals = {name: 0 for name in _FIELDS}
    runs: list[dict] = []
    if row is not None:
        totals = {name: int(row[name] or 0) for name in _FIELDS}
        runs = [_public_run(item) for item in _loads(row["runs"])]
    return {
        "scope": "chat",
        "project_id": project_id,
        "chat_id": chat_id,
        "title": chat["name"],
        "metrics": _pack(totals, totals["turns"]),
        "runs": runs,
    }


async def project_report(project_id: str) -> dict | None:
    await refresh_project(project_id)
    async with project_db(project_id) as db:
        row = await (
            await db.execute("SELECT * FROM project_metrics WHERE project_id = ?", (project_id,))
        ).fetchone()
        chats = await (
            await db.execute("SELECT files_used FROM chat_metrics WHERE project_id = ?", (project_id,))
        ).fetchall()
    if row is None:
        return None
    totals = {name: int(row[name] or 0) for name in _FIELDS}
    count = len(chats)
    file_values = [int(item["files_used"] or 0) for item in chats]
    files_avg = round(sum(file_values) / count, 1) if count else None
    metrics = _pack(totals, per=count, files_avg=files_avg)
    metrics["turns"]["avg"] = _mean(totals["turns"], count)
    return {
        "scope": "project",
        "project_id": project_id,
        "chat_id": None,
        "title": "",
        "metrics": metrics,
    }
