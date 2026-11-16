"""Chat and project totals, plus the path of each reply."""

from __future__ import annotations

import json
import re

from app.db.database import project_db, utc_now

_TOKEN = re.compile(r"[A-Za-zА-Яа-я0-9_]{2,}")
_RUN_CAP = 60

_CHAT_FIELDS = (
    "turns",
    "prompt_tokens",
    "completion_tokens",
    "elapsed_ms",
    "errors",
    "truncated",
    "rag_calls",
    "rag_hits",
    "rag_empty",
    "agent_calls",
    "agent_errors",
    "retries",
    "files_used",
)

_EMPTY = {name: 0 for name in _CHAT_FIELDS}


def _words(text: str) -> set[str]:
    return set(_TOKEN.findall(text.lower()))


def _retry(previous: str, question: str) -> bool:
    left = _words(previous)
    right = _words(question)
    if len(right) < 2 or not left:
        return False
    return len(left & right) / len(right) >= 0.6


def _step(run: dict, step_id: str) -> dict | None:
    for step in run.get("steps") or []:
        if step.get("id") == step_id:
            return step
    return None


def summarize(runs: list[dict]) -> dict:
    totals = dict(_EMPTY)
    paths: set[str] = set()
    totals["turns"] = len(runs)
    for run in runs:
        totals["prompt_tokens"] += int(run.get("prompt_tokens") or 0)
        totals["completion_tokens"] += int(run.get("completion_tokens") or 0)
        totals["elapsed_ms"] += int(run.get("elapsed_ms") or 0)
        if not run.get("ok", True):
            totals["errors"] += 1
        if run.get("truncated"):
            totals["truncated"] += 1
        if run.get("retry"):
            totals["retries"] += 1
        rag = _step(run, "rag")
        if rag and not rag.get("skipped"):
            totals["rag_calls"] += 1
            totals["rag_hits"] += int(rag.get("hits") or 0)
            if rag.get("empty"):
                totals["rag_empty"] += 1
        agent = _step(run, "agent")
        if agent and not agent.get("skipped"):
            totals["agent_calls"] += 1
            if not agent.get("ok"):
                totals["agent_errors"] += 1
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


async def record_turn(project_id: str, chat_id: str, run: dict) -> None:
    async with project_db(project_id) as db:
        row = await (
            await db.execute("SELECT runs FROM chat_metrics WHERE chat_id = ?", (chat_id,))
        ).fetchone()
        runs = _loads(row["runs"] if row else "[]")
        if runs:
            run["retry"] = _retry(str(runs[-1].get("question") or ""), str(run.get("question") or ""))
        else:
            run["retry"] = False
        runs.append(run)
        runs = runs[-_RUN_CAP:]
        totals = summarize(runs)
        payload = json.dumps(runs, ensure_ascii=False)
        await db.execute(
            """INSERT INTO chat_metrics(
                   chat_id, project_id, turns, prompt_tokens, completion_tokens, elapsed_ms,
                   errors, truncated, rag_calls, rag_hits, rag_empty, agent_calls, agent_errors,
                   retries, files_used, runs, updated_at
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(chat_id) DO UPDATE SET
                 project_id = excluded.project_id,
                 turns = excluded.turns,
                 prompt_tokens = excluded.prompt_tokens,
                 completion_tokens = excluded.completion_tokens,
                 elapsed_ms = excluded.elapsed_ms,
                 errors = excluded.errors,
                 truncated = excluded.truncated,
                 rag_calls = excluded.rag_calls,
                 rag_hits = excluded.rag_hits,
                 rag_empty = excluded.rag_empty,
                 agent_calls = excluded.agent_calls,
                 agent_errors = excluded.agent_errors,
                 retries = excluded.retries,
                 files_used = excluded.files_used,
                 runs = excluded.runs,
                 updated_at = excluded.updated_at""",
            (
                chat_id,
                project_id,
                totals["turns"],
                totals["prompt_tokens"],
                totals["completion_tokens"],
                totals["elapsed_ms"],
                totals["errors"],
                totals["truncated"],
                totals["rag_calls"],
                totals["rag_hits"],
                totals["rag_empty"],
                totals["agent_calls"],
                totals["agent_errors"],
                totals["retries"],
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
        ready = await (
            await db.execute("SELECT COUNT(*) AS n FROM files WHERE status = 'ready'")
        ).fetchone()
        failed = await (
            await db.execute("SELECT COUNT(*) AS n FROM files WHERE status = 'error'")
        ).fetchone()
        totals = dict(_EMPTY)
        paths: set[str] = set()
        for row in rows:
            for name in _CHAT_FIELDS:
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
                   project_id, chats, turns, prompt_tokens, completion_tokens, elapsed_ms,
                   errors, truncated, rag_calls, rag_hits, rag_empty, agent_calls, agent_errors,
                   retries, files_used, files_ready, files_error, updated_at
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(project_id) DO UPDATE SET
                 chats = excluded.chats,
                 turns = excluded.turns,
                 prompt_tokens = excluded.prompt_tokens,
                 completion_tokens = excluded.completion_tokens,
                 elapsed_ms = excluded.elapsed_ms,
                 errors = excluded.errors,
                 truncated = excluded.truncated,
                 rag_calls = excluded.rag_calls,
                 rag_hits = excluded.rag_hits,
                 rag_empty = excluded.rag_empty,
                 agent_calls = excluded.agent_calls,
                 agent_errors = excluded.agent_errors,
                 retries = excluded.retries,
                 files_used = excluded.files_used,
                 files_ready = excluded.files_ready,
                 files_error = excluded.files_error,
                 updated_at = excluded.updated_at""",
            (
                project_id,
                len(rows),
                totals["turns"],
                totals["prompt_tokens"],
                totals["completion_tokens"],
                totals["elapsed_ms"],
                totals["errors"],
                totals["truncated"],
                totals["rag_calls"],
                totals["rag_hits"],
                totals["rag_empty"],
                totals["agent_calls"],
                totals["agent_errors"],
                totals["retries"],
                totals["files_used"],
                int(ready["n"] or 0),
                int(failed["n"] or 0),
                utc_now(),
            ),
        )


def _public_run(run: dict, chat_id: str = "", chat_name: str = "") -> dict:
    item = {
        "message_id": run.get("message_id") or "",
        "at": run.get("at") or "",
        "question": run.get("question") or "",
        "route": run.get("route") or "",
        "work": run.get("work") or "",
        "ok": bool(run.get("ok", True)),
        "truncated": bool(run.get("truncated")),
        "retry": bool(run.get("retry")),
        "prompt_tokens": int(run.get("prompt_tokens") or 0),
        "completion_tokens": int(run.get("completion_tokens") or 0),
        "elapsed_ms": int(run.get("elapsed_ms") or 0),
        "steps": run.get("steps") or [],
        "files": run.get("files") or [],
    }
    if chat_id:
        item["chat_id"] = chat_id
        item["chat_name"] = chat_name
    return item


async def chat_report(project_id: str, chat_id: str) -> dict | None:
    async with project_db(project_id) as db:
        chat = await (await db.execute("SELECT name FROM chats WHERE id = ?", (chat_id,))).fetchone()
        if chat is None:
            return None
        row = await (
            await db.execute("SELECT * FROM chat_metrics WHERE chat_id = ?", (chat_id,))
        ).fetchone()
    metrics = dict(_EMPTY)
    runs: list[dict] = []
    if row is not None:
        metrics = {name: int(row[name] or 0) for name in _CHAT_FIELDS}
        runs = [_public_run(item) for item in _loads(row["runs"])]
    return {
        "scope": "chat",
        "project_id": project_id,
        "chat_id": chat_id,
        "title": chat["name"],
        "metrics": metrics,
        "runs": runs,
    }


async def project_report(project_id: str) -> dict | None:
    await refresh_project(project_id)
    async with project_db(project_id) as db:
        names = await (await db.execute("SELECT id, name FROM chats")).fetchall()
        row = await (
            await db.execute("SELECT * FROM project_metrics WHERE project_id = ?", (project_id,))
        ).fetchone()
        stored = await (
            await db.execute(
                "SELECT chat_id, runs FROM chat_metrics WHERE project_id = ? ORDER BY updated_at",
                (project_id,),
            )
        ).fetchall()
    if row is None:
        return None
    by_id = {item["id"]: item["name"] for item in names}
    runs: list[dict] = []
    for stored_row in stored:
        chat_id = stored_row["chat_id"]
        for item in _loads(stored_row["runs"]):
            runs.append(_public_run(item, chat_id, by_id.get(chat_id, "")))
    metrics = {name: int(row[name] or 0) for name in (*_CHAT_FIELDS, "chats", "files_ready", "files_error")}
    return {
        "scope": "project",
        "project_id": project_id,
        "chat_id": None,
        "title": "",
        "metrics": metrics,
        "runs": runs,
    }
