"""One user message: retrieve, maybe call an agent, stream one model reply."""

from __future__ import annotations

import asyncio
import json
import re
import time
import traceback
from datetime import datetime
from pathlib import Path

from app.config import (
    DATA_DIR,
    DEFAULT_MAX_NEW_TOKENS,
    DEEP_TEMPERATURE,
    FOLLOWUP_CHUNKS,
    FOLLOWUP_MAX_NEW_TOKENS,
    RAG_CHUNKS,
    SYSTEM_PROMPT,
)
from app.db.database import new_id, project_db, registry, utc_now
from app.services.agent_service import (
    load_agents,
    apply_agent_route,
    finish_route,
    parse_route,
    pick_agent,
    route_prompt,
    route_rules,
    run_agent,
)
from app.services.export_service import message_rows, to_txt
from app.services.case_record import ensure_record, ground_answer, lookup_answer, render_record
from app.services.facts import classify, merge_card, needs_long, render_card, sum_amounts
from app.services.jobs import cpu_lock
from app.services.llm_service import answer_model, get_engine
from app.services.log_service import log_error, span
from app.services.metrics_service import record_turn
from app.services.rag_service import search
from app.services.sync_service import index_status


async def _settings(project_id: str) -> dict:
    async with project_db(project_id) as db:
        rows = await (await db.execute("SELECT key, value FROM settings")).fetchall()
    values = {row["key"]: row["value"] for row in rows}
    return {
        "temperature": float(values.get("temperature", "0.6")),
        "top_p": float(values.get("top_p", "0.9")),
        "top_k": int(values.get("top_k", "20")),
        "context": int(values.get("context", "4096")),
        "rag_projects": values.get("rag_projects", ""),
    }


def _reply_language(question: str) -> str:
    del question
    return "en"


def _copy(language: str) -> dict[str, str]:
    del language
    return {
        "system": SYSTEM_PROMPT,
        "chunks": "Project document excerpts:\n",
        "empty_index": "Search over the project files found nothing. Say that the project has no matching excerpts. Do not ask the user to paste project files, screenshots, or folder text.\n",
        "web": "External agent text. Use it for the answer and keep its links:\n",
        "history": "Recent lines from this chat:\n",
        "user_role": "User",
        "assistant_role": "Assistant",
        "question": "Question: ",
        "no_agent": "This project has no matching agent.",
        "agent_fail": "Agent “{name}” did not answer: {exc}",
        "done": "The linked agent already finished. Answer from its text and keep paths and links. Do not claim you have no access to the computer, browser, or screen.\n",
        "long": "For an error, a calculation, a table, or how to reproduce, name the order, amount, category, status, and step from the excerpts. Do not stop at one line.\n",
        "repair": "The excerpts are already in the request. Name the case facts. Do not say you cannot check screenshots, and do not stop at one line.\n",
    }


_BODY_LIMIT = 3200
_FOLLOW_BODY = 1600
_HISTORY_LIMIT = 1200
_HISTORY_TURNS = 4
_SHORT_QUESTION = 120
_SCREEN_DENY = re.compile(
    r"не могу проверить скрин|не вижу скрин|пришлите скрин|"
    r"cannot (?:check|see) (?:the )?screenshot",
    re.I,
)
_CLARIFY = re.compile(r"^(?:а |и |но |уточни|подробнее|почему|зачем|why|how come)\b", re.I)
_DENIES_AGENT = re.compile(
    r"не имею доступа|не могу выполнить|текстов\w+ (?:ai|ассистент)|"
    r"no access|cannot (?:access|perform)|i am a text",
    re.I,
)


def _is_short_reply(content: str) -> bool:
    text = content.strip()
    return bool(text) and "\n" not in text and len(text) < 180


def _ocr_noise(content: str) -> bool:
    text = content.strip()
    if len(text) < 200:
        return False
    letters = sum(1 for ch in text if ch.isalpha())
    return letters / len(text) < 0.45


def _history_body(messages: list[dict], language: str, clarify: bool = False) -> str:
    """Last few turns. A short previous reply is not a sample for a follow-up."""
    copy = _copy(language)
    lines: list[str] = []
    for msg in messages[-_HISTORY_TURNS:]:
        content = str(msg.get("content") or "").strip()
        if not content:
            continue
        if msg.get("role") != "user":
            if clarify and _is_short_reply(content):
                continue
            if _ocr_noise(content):
                continue
            content = " ".join(content.split())
        else:
            content = " ".join(content.split())
        role = copy["user_role"] if msg.get("role") == "user" else copy["assistant_role"]
        lines.append(f"{role}: {content}")
    while len(lines) > 1 and len("\n".join(lines)) > _HISTORY_LIMIT:
        lines.pop(0)
    text = "\n".join(lines)
    if len(text) > _HISTORY_LIMIT:
        text = text[-_HISTORY_LIMIT:]
    return text


def _search_query(question: str, messages: list[dict]) -> str:
    """A short follow-up is searched together with the previous user turn."""
    text = question.strip()
    if len(text) > _SHORT_QUESTION:
        return question
    previous = ""
    for msg in reversed(messages):
        if msg.get("role") == "user" and str(msg.get("content") or "").strip():
            previous = " ".join(str(msg["content"]).split())
            break
    if not previous:
        return question
    return f"{previous}\n{text}"


def _prompt(
    question: str,
    chunks: list[str],
    web: str,
    language: str,
    prior: list[dict] | None = None,
    index_empty: bool = False,
    card: str = "",
    computed: str = "",
    long_form: bool = False,
    repair: bool = False,
    follow_up: bool = False,
    clarify: bool = False,
) -> str:
    copy = _copy(language)
    history_body = _history_body(prior or [], language, clarify=clarify or follow_up)
    body_limit = _FOLLOW_BODY if follow_up else _BODY_LIMIT
    ceiling = body_limit + _HISTORY_LIMIT
    chunk_block = ""
    if chunks:
        joined = "\n\n".join(chunks)
        budget = body_limit - len(copy["chunks"])
        if budget > 80:
            chunk_block = copy["chunks"] + joined[:budget]
    elif index_empty:
        chunk_block = copy["empty_index"]
    room = body_limit - len(chunk_block) - (2 if chunk_block else 0)
    web_block = f"{copy['done']}{copy['web']}{web}" if web else ""
    if len(web_block) > room:
        web_block = web_block[:room] if room > 80 else ""
    history_block = f"{copy['history']}{history_body}" if history_body else ""
    spare = ceiling - len(web_block) - len(chunk_block)
    spare -= (2 if chunk_block and (web_block or history_block) else 0)
    spare -= (2 if web_block and history_block else 0)
    if history_block and spare < len(history_block):
        keep = spare - len(copy["history"])
        if keep < 40:
            history_block = ""
        else:
            history_block = copy["history"] + history_body[-keep:]
    guide = copy["repair"] if repair else (copy["long"] if long_form else "")
    body = "\n\n".join(
        part for part in (chunk_block, web_block, history_block, card, computed, guide.strip()) if part
    )
    user = f"{body}\n\n{copy['question']}{question}" if body else question
    return _chat(copy["system"], user)


def _chat(system: str, user: str) -> str:
    return (
        f"<|im_start|>system\n{system}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        "<|im_start|>assistant\n"
    )


def _note_failure(exc: Exception) -> None:
    path = Path(DATA_DIR) / "error.log"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(traceback.format_exc())
        if not str(exc):
            handle.write(repr(exc) + "\n")


async def _store_failure(project_id: str, chat_id: str, question: str, exc: Exception) -> None:
    text = str(exc).strip() or exc.__class__.__name__
    try:
        async with project_db(project_id) as db:
            last = await (
                await db.execute(
                    "SELECT role, content FROM messages WHERE chat_id = ? ORDER BY rowid DESC LIMIT 1",
                    (chat_id,),
                )
            ).fetchone()
            if last is None or last["role"] != "user" or last["content"] != question:
                await db.execute(
                    "INSERT INTO messages(id, chat_id, role, content, created_at) VALUES (?, ?, ?, ?, ?)",
                    (new_id(), chat_id, "user", question, utc_now()),
                )
            await db.execute(
                "INSERT INTO messages(id, chat_id, role, content, created_at) VALUES (?, ?, ?, ?, ?)",
                (new_id(), chat_id, "assistant", text, utc_now()),
            )
        await log_error(project_id, "chat_service", "", text)
    except Exception:
        _note_failure(exc)


_RUNNING: set[asyncio.Task] = set()


async def reply_events(project_id: str, chat_id: str, question: str):
    """Yield text while the model writes, then one done or error event.

    The generation task keeps running if the client drops the connection, so the
    finished answer is still stored.
    """
    queue: asyncio.Queue = asyncio.Queue()
    started = time.perf_counter()

    async def run() -> None:
        try:
            await _run_reply(project_id, chat_id, question, started, queue)
        except Exception as exc:
            _note_failure(exc)
            detail = str(exc).strip() or exc.__class__.__name__
            await queue.put({"event": "error", "detail": detail})

    task = asyncio.create_task(run())
    _RUNNING.add(task)
    task.add_done_callback(_RUNNING.discard)
    while True:
        event = await queue.get()
        yield event
        if event.get("event") in {"done", "error"}:
            return


async def _run_reply(
    project_id: str,
    chat_id: str,
    question: str,
    started: float,
    queue: asyncio.Queue,
) -> None:
    async with project_db(project_id) as db:
        chat = await (await db.execute("SELECT id FROM chats WHERE id = ?", (chat_id,))).fetchone()
        if chat is None:
            await queue.put({"event": "error", "detail": "Chat not found."})
            return
        await db.execute(
            "INSERT INTO messages(id, chat_id, role, content, created_at) VALUES (?, ?, ?, ?, ?)",
            (new_id(), chat_id, "user", question, utc_now()),
        )

    def on_text(text: str) -> None:
        queue.put_nowait({"event": "text", "text": text})

    try:
        result = await _reply_body(project_id, chat_id, question, started, on_text)
    except Exception as exc:
        _note_failure(exc)
        await _store_failure(project_id, chat_id, question, exc)
        await _safe_turn(
            project_id,
            chat_id,
            _turn(
                "",
                question,
                "",
                "",
                False,
                False,
                0,
                0,
                int((time.perf_counter() - started) * 1000),
                [{"id": "error", "ok": False, "skipped": False, "detail": str(exc).strip() or exc.__class__.__name__}],
                [],
            ),
        )
        detail = str(exc).strip() or exc.__class__.__name__
        await queue.put({"event": "error", "detail": detail})
        return
    trace = result.pop("_trace", None)
    if trace:
        await _safe_turn(project_id, chat_id, trace)
    await queue.put({"event": "done", **result})


async def _complete(
    project_id: str,
    chat_id: str,
    name: str,
    prompt: str,
    max_new: int,
    settings: dict,
    temperature: float | None = None,
    passes: list[str] | None = None,
    mark: str = "",
    on_text=None,
    model_path: str | None = None,
) -> tuple[str, bool, int, int]:
    loop = asyncio.get_running_loop()

    def publish(text: str) -> None:
        if on_text is not None:
            loop.call_soon_threadsafe(on_text, text)

    async with cpu_lock:
        async with span(project_id, chat_id, name):
            engine = await asyncio.to_thread(get_engine, model_path)
            result = await asyncio.to_thread(
                engine.generate,
                prompt,
                max_new,
                settings["temperature"] if temperature is None else temperature,
                settings["top_p"],
                settings["top_k"],
                settings["context"],
                publish,
            )
    if passes is not None and mark:
        passes.append(mark)
    return result


def _source_files(hits: list[dict]) -> list[dict]:
    counts: dict[str, int] = {}
    for hit in hits:
        path = str(hit.get("path") or "").strip()
        if path:
            counts[path] = counts.get(path, 0) + 1
    return [{"path": path, "chunks": count} for path, count in counts.items()]


def _turn(
    message_id: str,
    question: str,
    route: str,
    work: str,
    ok: bool,
    truncated: bool,
    prompt_tokens: int,
    completion_tokens: int,
    elapsed_ms: int,
    steps: list[dict],
    files: list[dict],
) -> dict:
    return {
        "message_id": message_id,
        "at": utc_now(),
        "question": " ".join(question.split())[:300],
        "route": route,
        "work": work,
        "ok": ok,
        "truncated": truncated,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "elapsed_ms": elapsed_ms,
        "steps": steps,
        "files": files,
    }


async def _safe_turn(project_id: str, chat_id: str, run: dict) -> None:
    try:
        await record_turn(project_id, chat_id, run)
    except Exception as exc:
        _note_failure(exc)


async def _prior_messages(project_id: str, chat_id: str, question: str) -> list[dict]:
    """Earlier turns only. The user message just stored for this question stays out."""
    async with project_db(project_id) as db:
        rows = await (
            await db.execute(
                """SELECT role, content FROM messages
                   WHERE chat_id = ?
                   ORDER BY rowid DESC
                   LIMIT ?""",
                (chat_id, _HISTORY_TURNS + 1),
            )
        ).fetchall()
    items = [{"role": row["role"], "content": row["content"]} for row in reversed(rows)]
    if items and items[-1]["role"] == "user" and items[-1]["content"] == question:
        items.pop()
    return items[-_HISTORY_TURNS:]


def _too_short(text: str, tokens: int, long_form: bool) -> bool:
    if not long_form:
        return False
    if tokens <= 50:
        return True
    body = text.strip()
    return "\n" not in body and len(body) < 180


def _new_focus(question: str, memory: dict) -> bool:
    if re.search(r"\.(?:png|jpe?g|pdf|docx|xlsx|txt|xml)\b", question, re.I):
        return True
    ids = {re.sub(r"\D", "", item) for item in re.findall(r"\d{5,}", question)}
    blob = json.dumps(memory.get("card") or {}, ensure_ascii=False)
    blob += "\n".join(str(item.get("text") or "") for item in memory.get("chunks") or [])
    known = {re.sub(r"\D", "", item) for item in re.findall(r"\d{5,}", blob)}
    return any(item and item not in known for item in ids)


async def _memory(project_id: str, chat_id: str) -> dict:
    async with project_db(project_id) as db:
        row = await (
            await db.execute("SELECT value FROM settings WHERE key = ?", (f"memory:{chat_id}",))
        ).fetchone()
    if row is None:
        return {}
    try:
        data = json.loads(row["value"])
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


async def _save_memory(project_id: str, chat_id: str, hits: list[dict], card: dict) -> None:
    payload = json.dumps(
        {
            "chunks": [{"text": hit.get("text") or "", "path": hit.get("path") or ""} for hit in hits[:10]],
            "card": card,
        },
        ensure_ascii=False,
    )
    async with project_db(project_id) as db:
        await db.execute(
            """INSERT INTO settings(key, value) VALUES (?, ?)
               ON CONFLICT(key) DO UPDATE SET value = excluded.value""",
            (f"memory:{chat_id}", payload),
        )


async def _recent_paths(project_id: str, chat_id: str) -> list[str]:
    async with project_db(project_id) as db:
        row = await (
            await db.execute("SELECT runs FROM chat_metrics WHERE chat_id = ?", (chat_id,))
        ).fetchone()
    if row is None:
        return []
    try:
        runs = json.loads(row["runs"] or "[]")
    except json.JSONDecodeError:
        return []
    paths: list[str] = []
    for run in runs[-4:]:
        if not isinstance(run, dict):
            continue
        seen: set[str] = set()
        for item in run.get("files") or []:
            path = str(item.get("path") or "").strip()
            if path and path not in seen:
                seen.add(path)
                paths.append(path)
    return paths


def _date_text(language: str) -> str:
    del language
    today = datetime.now().strftime("%d.%m.%Y")
    return f"Today is {today}."


async def _save_chat_file(project_id: str, chat_id: str, language: str) -> str:
    del language
    name, rows = await message_rows(project_id, chat_id)
    folder = DATA_DIR / "exports"
    folder.mkdir(parents=True, exist_ok=True)
    safe = "".join(ch for ch in name if ch.isalnum() or ch in " _-").strip() or "chat"
    dest = folder / f"{safe}.txt"
    await asyncio.to_thread(to_txt, name, rows, dest)
    return f"Saved the chat to {dest}."


async def _persist(
    project_id: str,
    chat_id: str,
    question: str,
    started: float,
    text: str,
    truncated: bool,
    prompt_tokens: int,
    completion_tokens: int,
    route: str,
    work: str,
    steps: list[dict],
    hits: list[dict],
) -> dict:
    message_id = new_id()
    elapsed_ms = int((time.perf_counter() - started) * 1000)
    async with project_db(project_id) as db:
        await db.execute(
            "INSERT INTO messages(id, chat_id, role, content, created_at) VALUES (?, ?, ?, ?, ?)",
            (message_id, chat_id, "assistant", text, utc_now()),
        )
        await db.execute(
            """INSERT INTO token_usage(id, chat_id, message_id, prompt_tokens, completion_tokens, elapsed_ms, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (new_id(), chat_id, message_id, prompt_tokens, completion_tokens, elapsed_ms, utc_now()),
        )
    return {
        "message_id": message_id,
        "content": text,
        "truncated": truncated,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "elapsed_ms": elapsed_ms,
        "_trace": _turn(
            message_id,
            question,
            route,
            work,
            True,
            bool(truncated),
            prompt_tokens,
            completion_tokens,
            elapsed_ms,
            steps,
            _source_files(hits),
        ),
    }


async def _reply_body(
    project_id: str,
    chat_id: str,
    question: str,
    started: float,
    on_text,
) -> dict:
    language = _reply_language(question)
    kind = classify(question)
    record = await ensure_record(project_id)
    direct = lookup_answer(question, record, language, kind)
    if direct:
        on_text(direct)
        steps = [
            {"id": "router", "ok": True, "skipped": True, "detail": "record"},
            {"id": "rag", "ok": True, "skipped": True, "detail": "0", "hits": 0, "empty": False},
            {"id": "agent", "ok": False, "skipped": True, "detail": "", "error": ""},
            {"id": "llm", "ok": True, "skipped": True, "detail": "record", "passes": ["record"]},
        ]
        return await _persist(
            project_id, chat_id, question, started, direct, False, 0, 0, "none", "none", steps, []
        )
    if kind in {"date", "save"}:
        text = _date_text(language) if kind == "date" else await _save_chat_file(project_id, chat_id, language)
        on_text(text)
        steps = [
            {"id": "router", "ok": True, "skipped": True, "detail": "code"},
            {"id": "rag", "ok": True, "skipped": True, "detail": "0", "hits": 0, "empty": False},
            {"id": "agent", "ok": False, "skipped": True, "detail": "", "error": ""},
            {"id": "llm", "ok": True, "skipped": True, "detail": "code", "passes": ["code"]},
        ]
        return await _persist(
            project_id, chat_id, question, started, text, False, 0, 0, "none", "none", steps, []
        )

    settings = await _settings(project_id)
    agents = await load_agents(project_id)
    agent = pick_agent(question, agents)
    route = route_rules(question)
    route_prompt_tokens = 0
    route_completion_tokens = 0
    if route is None:
        label, _, route_prompt_tokens, route_completion_tokens = await _complete(
            project_id,
            chat_id,
            "router",
            route_prompt(question, agents),
            8,
            {"temperature": 0.0, "top_p": 1.0, "top_k": 1, "context": 512},
            0.0,
            model_path=answer_model(False),
        )
        route = parse_route(label)
    route = finish_route(apply_agent_route(route, question, agent), agent)
    work = "rag" if agent is None and route == "both" else route
    prior = await _prior_messages(project_id, chat_id, question)
    search_text = _search_query(question, prior)
    follow = bool(prior) and len(question.strip()) <= _SHORT_QUESTION
    memory = await _memory(project_id, chat_id)
    reuse = follow and bool(memory.get("chunks")) and not _new_focus(question, memory)

    async def _linked_projects() -> list[tuple[str, str]]:
        raw = str(settings.get("rag_projects") or "")
        ids = [part.strip() for part in raw.split(",") if part.strip() and part.strip() != project_id]
        if not ids:
            return []
        async with registry() as db:
            rows = await (await db.execute("SELECT id, name FROM projects")).fetchall()
        names = {row["id"]: row["name"] for row in rows}
        linked = []
        for other_id in ids:
            if other_id not in names:
                continue
            status = await index_status(other_id)
            if status["index_state"] == "ready":
                linked.append((other_id, names[other_id]))
        return linked

    def _blend(streams: list[list[dict]], cap: int) -> list[dict]:
        merged = []
        cursors = [0] * len(streams)
        while len(merged) < cap:
            moved = False
            for index, stream in enumerate(streams):
                if cursors[index] >= len(stream):
                    continue
                merged.append(stream[cursors[index]])
                cursors[index] += 1
                moved = True
                if len(merged) >= cap:
                    break
            if not moved:
                break
        return merged

    async def _documents() -> list[dict]:
        if work == "none":
            return []
        if reuse:
            return list(memory.get("chunks") or [])[:FOLLOWUP_CHUNKS]
        keep = FOLLOWUP_CHUNKS if follow else None
        async with span(project_id, chat_id, "rag_service"):
            primary = await search(
                project_id,
                search_text,
                limit=keep,
                recent_paths=await _recent_paths(project_id, chat_id),
            )
            linked = await _linked_projects()
            if not linked:
                return primary

            async def _extra(other_id: str, name: str) -> list[dict]:
                rows = await search(other_id, search_text, limit=keep or RAG_CHUNKS)
                tagged = []
                for row in rows:
                    path = row.get("path") or ""
                    tagged.append({
                        **row,
                        "path": f"{name}/{path}" if path else name,
                        "text": f"[{name}] {row.get('text') or ''}",
                    })
                return tagged

            others = await asyncio.gather(*(_extra(other_id, name) for other_id, name in linked))
            return _blend([primary, *others], (keep or RAG_CHUNKS) * 2)

    async def _external() -> tuple[str, Exception | None]:
        if work not in {"agent", "both"} or agent is None:
            return None, None
        async with span(project_id, chat_id, agent["name"]):
            try:
                return await run_agent(agent, question, "en", project_id), None
            except Exception as exc:
                return None, exc

    hits, (web, failed) = await asyncio.gather(_documents(), _external())
    chunks = [hit["text"] for hit in hits]
    copy = _copy("en")
    agent_note = ""
    if failed is not None and agent is not None:
        reason = str(failed).strip() or failed.__class__.__name__
        agent_note = copy["agent_fail"].format(name=agent["name"], exc=reason)
    elif route == "agent" and agent is None:
        agent_note = copy["no_agent"]
    long_form = needs_long(kind)
    clarify = follow or _CLARIFY.match(question.strip()) is not None
    brief = render_record(record, question, language)
    if brief:
        chunks = [hit["text"][:500] for hit in hits[:2]]
    source = "\n".join(chunks)
    computed = sum_amounts(source) if kind == "calc" and not brief else ""
    card = brief or render_card(memory.get("card"), language)
    prompt = _prompt(
        question,
        chunks,
        web,
        language,
        prior,
        index_empty=work != "none" and not chunks,
        card=card,
        computed=computed,
        long_form=long_form,
        follow_up=follow,
        clarify=bool(clarify),
    )
    passes: list[str] = []
    max_new = FOLLOWUP_MAX_NEW_TOKENS if follow and not long_form else DEFAULT_MAX_NEW_TOKENS
    temperature = min(settings["temperature"], DEEP_TEMPERATURE) if long_form else None
    model_path = answer_model(kind == "compare")
    text, truncated, prompt_tokens, completion_tokens = await _complete(
        project_id,
        chat_id,
        "llm_service",
        prompt,
        max_new,
        settings,
        temperature,
        passes=passes,
        mark="native",
        on_text=on_text,
        model_path=model_path,
    )
    if chunks and (_SCREEN_DENY.search(text) or _too_short(text, completion_tokens, long_form)):
        repair = _prompt(
            question,
            chunks,
            web,
            language,
            prior,
            card=card,
            computed=computed,
            long_form=True,
            repair=True,
            follow_up=follow,
            clarify=bool(clarify),
        )
        repaired, truncated, extra_prompt, extra_completion = await _complete(
            project_id,
            chat_id,
            "llm_service",
            repair,
            DEFAULT_MAX_NEW_TOKENS,
            settings,
            DEEP_TEMPERATURE,
            passes=passes,
            mark="repair",
            on_text=on_text,
            model_path=model_path,
        )
        if repaired.strip():
            text = repaired
        prompt_tokens += extra_prompt
        completion_tokens += extra_completion
    if brief:
        text = ground_answer(text, record)
    prompt_tokens += route_prompt_tokens
    completion_tokens += route_completion_tokens
    if web and _DENIES_AGENT.search(text):
        text = web
    if agent_note:
        text = f"{text}\n\n{agent_note}".strip()
    on_text(text)
    updated = merge_card(memory.get("card"), source, "")
    if brief:
        updated["tail"] = ""
    await _save_memory(project_id, chat_id, hits, updated)

    rag_on = work != "none"
    agent_on = work in {"agent", "both"}
    agent_error = ""
    if failed is not None:
        agent_error = str(failed).strip() or failed.__class__.__name__
    steps = [
        {"id": "router", "ok": True, "skipped": False, "detail": route},
        {
            "id": "rag",
            "ok": bool(hits) or not rag_on,
            "skipped": not rag_on,
            "detail": str(len(hits)),
            "hits": len(hits),
            "empty": rag_on and not hits,
        },
        {
            "id": "agent",
            "ok": agent_on and agent is not None and failed is None,
            "skipped": not agent_on,
            "detail": agent["name"] if agent_on and agent is not None else "",
            "error": agent_error[:180],
        },
        {"id": "llm", "ok": True, "skipped": False, "detail": ", ".join(passes), "passes": passes},
    ]
    return await _persist(
        project_id,
        chat_id,
        question,
        started,
        text,
        truncated,
        prompt_tokens,
        completion_tokens,
        route,
        work,
        steps,
        hits,
    )
