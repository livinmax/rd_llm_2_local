"""One routing decision, then an allowlisted agent call. The local model answers once."""

from __future__ import annotations

import json
import re

from pathlib import Path

from app.services.web_service import fetch_agent

Route = str

_WEB_HINT = re.compile(r"проверь|в интернете|на сайте|в вебе|онлайн|look up|search the web|browse", re.I)
_GREETING = re.compile(
    r"^(?:привет|здравствуй(?:те)?|добрый\s+(?:день|вечер|утро)|hello|hi|hey|"
    r"thanks|thank you|спасибо|пока|bye)[!.?\s]*$",
    re.I,
)


def wants_web(question: str) -> bool:
    return _WEB_HINT.search(question) is not None


def route_rules(question: str) -> Route | None:
    """Return rag, agent, both, or none.

    A project chat looks in the project files first. The web agent is only
    for an explicit web request, and then the files are still searched.
    """
    text = question.strip()
    if not text:
        return "none"
    if len(text) <= 80 and _GREETING.match(text):
        return "none"
    if wants_web(text):
        return "both"
    return "rag"


def parse_route(text: str) -> Route:
    word = re.split(r"\s+", text.strip().lower())[0] if text.strip() else ""
    word = word.strip(".,:;")
    if word in {"rag", "agent", "both", "none"}:
        return word
    return "rag"


def apply_agent_route(route: Route, question: str, agent: dict | None) -> Route:
    """A linked agent covers a real question. none stays only for small talk."""
    if route != "none" or agent is None or not agent.get("url"):
        return route
    text = question.strip()
    if len(text) <= 24 or _GREETING.match(text):
        return route
    return "agent"


def route_prompt(question: str, agents: list[dict] | None = None) -> str:
    lines = [
        f"- {agent.get('name', '')}: {agent.get('role', '')}"
        for agent in agents or []
        if agent.get("url") or agent.get("kind")
    ]
    catalog = "\n".join(lines) if lines else "none"
    system = (
        "Choose one label: rag, agent, both, none. "
        "rag: the answer is in the project files. "
        "agent: a linked agent should look it up, including how-to and setup questions. "
        "both: project files and a linked agent. "
        "none: only a greeting or small talk. "
        f"Linked agents:\n{catalog}\n"
        "Reply with the label only."
    )
    return (
        "<|im_start|>system\n"
        f"{system}<|im_end|>\n"
        "<|im_start|>user\n"
        f"{question.strip()}<|im_end|>\n"
        "<|im_start|>assistant\n"
    )


def _front_matter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text
    meta: dict[str, str] = {}
    for line in parts[1].splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        meta[key.strip().lower()] = value.strip().strip("\"'")
    return meta, parts[2].strip()


def _sections(body: str) -> dict[str, str]:
    matches = list(re.finditer(r"(?m)^#{1,3}[ \t]+(.+?)[ \t]*$", body))
    found: dict[str, str] = {}
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        found[match.group(1).strip().lower()] = body[start:end].strip()
    return found


def _pick(meta: dict[str, str], sections: dict[str, str], *names: str) -> str:
    for name in names:
        if meta.get(name):
            return meta[name].strip()
        if sections.get(name):
            return sections[name].strip()
    return ""


def read_agent_file(path: str) -> dict:
    text = Path(path).read_text(encoding="utf-8")
    meta, body = _front_matter(text)
    sections = _sections(body)
    raw_params = _pick(meta, sections, "params", "параметры")
    try:
        params = json.loads(raw_params) if raw_params else {}
    except json.JSONDecodeError:
        params = {}
    instruction = _pick(meta, sections, "instruction", "инструкция")
    if not instruction:
        instruction = body or text
    url = _pick(meta, sections, "url", "ссылка", "link") or _first_url(text)
    return {
        "url": url,
        "kind": _pick(meta, sections, "kind", "тип", "действие").lower(),
        "keywords": _pick(meta, sections, "keywords", "ключевые слова"),
        "input": _pick(meta, sections, "input", "вход", "входные данные"),
        "output": _pick(meta, sections, "output", "формат", "формат ответа"),
        "instruction": instruction,
        "params": params if isinstance(params, dict) else {},
    }


def _first_url(text: str) -> str:
    match = re.search(r"https?://[^\s)>\]]+", text)
    return match.group(0).rstrip(".,;") if match else ""


def validate_agent_file(path: str) -> dict:
    file = Path(path)
    if not file.is_file():
        raise ValueError("Agent file not found.")
    if file.suffix.lower() != ".md":
        raise ValueError("The agent file must be .md.")
    spec = read_agent_file(str(file))
    return spec


async def mirror_project_agents(project_id: str) -> None:
    """Copy agents selected for a project into that project's agents table."""
    from app.db.database import project_db, registry

    async with registry() as db:
        rows = await (
            await db.execute(
                """SELECT a.id, a.name, a.role, a.file_path, a.created_at
                   FROM agents a
                   JOIN project_agents pa ON pa.agent_id = a.id
                   WHERE pa.project_id = ?
                   ORDER BY a.name""",
                (project_id,),
            )
        ).fetchall()
    async with project_db(project_id) as db:
        await db.execute("DELETE FROM agents")
        for row in rows:
            try:
                spec = read_agent_file(row["file_path"])
            except OSError:
                spec = {}
            params = {
                "file_path": row["file_path"],
                "kind": spec.get("kind") or "",
                "keywords": spec.get("keywords") or "",
                "params": spec.get("params") or {},
            }
            await db.execute(
                """INSERT INTO agents(id, name, role, url, params, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    row["id"],
                    row["name"],
                    row["role"],
                    spec.get("url") or "",
                    json.dumps(params, ensure_ascii=False),
                    row["created_at"],
                ),
            )


def _legacy_copy(path: str) -> bool:
    return Path(path).name.lower().startswith("legacy-")


async def dedupe_catalog_agents() -> None:
    """Keep one catalog row per name and role. Prefer the prompt in agents/."""
    from app.db.database import registry

    async with registry() as db:
        rows = await (
            await db.execute("SELECT id, name, role, file_path FROM agents")
        ).fetchall()
        groups: dict[tuple[str, str], list] = {}
        for row in rows:
            key = (row["name"].strip().casefold(), row["role"].strip().casefold())
            groups.setdefault(key, []).append(row)
        for items in groups.values():
            if len(items) < 2:
                continue
            items.sort(key=lambda row: (_legacy_copy(row["file_path"]), row["file_path"], row["id"]))
            keep_id = items[0]["id"]
            for extra in items[1:]:
                linked = await (
                    await db.execute(
                        "SELECT project_id FROM project_agents WHERE agent_id = ?",
                        (extra["id"],),
                    )
                ).fetchall()
                for link in linked:
                    await db.execute(
                        "INSERT OR IGNORE INTO project_agents(project_id, agent_id) VALUES (?, ?)",
                        (link["project_id"], keep_id),
                    )
                await db.execute("DELETE FROM project_agents WHERE agent_id = ?", (extra["id"],))
                await db.execute("DELETE FROM agents WHERE id = ?", (extra["id"],))


async def mirror_linked_agents() -> None:
    from app.db.database import registry

    async with registry() as db:
        rows = await (await db.execute("SELECT id FROM projects")).fetchall()
    for row in rows:
        await mirror_project_agents(row["id"])


async def agents_configured(project_id: str) -> bool:
    from app.db.database import project_db

    async with project_db(project_id) as db:
        row = await (
            await db.execute("SELECT value FROM settings WHERE key = 'agents_configured'")
        ).fetchone()
    return row is not None


async def mark_agents_configured(project_id: str) -> None:
    from app.db.database import project_db

    async with project_db(project_id) as db:
        await db.execute(
            """INSERT INTO settings(key, value) VALUES ('agents_configured', '1')
               ON CONFLICT(key) DO UPDATE SET value = excluded.value"""
        )


async def ensure_default_agents(project_id: str) -> None:
    """A project that has not saved a choice uses every catalog agent."""
    from app.db.database import registry

    if await agents_configured(project_id):
        return
    inserted = False
    async with registry() as db:
        linked = await (
            await db.execute(
                "SELECT 1 FROM project_agents WHERE project_id = ? LIMIT 1",
                (project_id,),
            )
        ).fetchone()
        if linked is not None:
            return
        agents = await (await db.execute("SELECT id FROM agents")).fetchall()
        for agent in agents:
            await db.execute(
                "INSERT OR IGNORE INTO project_agents(project_id, agent_id) VALUES (?, ?)",
                (project_id, agent["id"]),
            )
            inserted = True
    if inserted:
        await mirror_project_agents(project_id)


async def load_agents(project_id: str) -> list[dict]:
    from app.db.database import registry

    await ensure_default_agents(project_id)
    async with registry() as db:
        rows = await (
            await db.execute(
                """SELECT a.id, a.name, a.role, a.file_path
                   FROM agents a
                   JOIN project_agents pa ON pa.agent_id = a.id
                   WHERE pa.project_id = ?
                   ORDER BY a.name""",
                (project_id,),
            )
        ).fetchall()
    agents = []
    for row in rows:
        item = dict(row)
        try:
            item.update(read_agent_file(item["file_path"]))
        except OSError:
            item["url"] = ""
        agents.append(item)
    return agents


def pick_agent(question: str, agents: list[dict]) -> dict | None:
    if not agents:
        return None
    from app.services.local_agents import LOCAL_KINDS

    question_l = question.lower()
    words = set(re.findall(r"[A-Za-zА-Яа-я0-9]{3,}", question_l))
    best = None
    best_score = 0
    for agent in agents:
        blob = f"{agent.get('name', '')} {agent.get('role', '')}".lower()
        score = sum(1 for word in words if word in blob)
        for key in str(agent.get("keywords") or "").split(","):
            key = key.strip().lower()
            if key and key in question_l:
                score += 5
        usable = bool(agent.get("url")) or agent.get("kind") in LOCAL_KINDS
        if usable and score > best_score:
            best = agent
            best_score = score
    if best is not None and best_score > 0:
        return best
    return next((agent for agent in reversed(agents) if agent.get("url")), None)


def finish_route(route: Route, agent: dict | None) -> Route:
    """A matched local agent runs even when the question has no web address."""
    from app.services.local_agents import LOCAL_KINDS

    if agent and agent.get("kind") in LOCAL_KINDS:
        return "both" if route in {"rag", "both"} else "agent"
    return route


async def migrate_legacy_agents() -> None:
    from app.config import DATA_DIR, PROJECTS_DIR
    from app.db.database import new_id, project_db, registry, utc_now

    if not PROJECTS_DIR.is_dir():
        return
    async with registry() as db:
        projects = await (await db.execute("SELECT id FROM projects")).fetchall()
    folder = DATA_DIR / "agents"
    marker_path = folder / "imported.json"
    markers = set(json.loads(marker_path.read_text(encoding="utf-8"))) if marker_path.is_file() else set()
    changed = False
    for project in projects:
        project_id = project["id"]
        try:
            async with project_db(project_id) as pdb:
                exists = await (
                    await pdb.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'agents'")
                ).fetchone()
                if exists is None:
                    continue
                rows = await (await pdb.execute("SELECT id, name, role, url, params FROM agents")).fetchall()
        except Exception:
            continue
        for row in rows:
            key = f"{project_id}:{row['id']}"
            legacy = folder / f"legacy-{project_id}-{row['id']}.md"
            async with registry() as db:
                known = await (
                    await db.execute("SELECT id FROM agents WHERE file_path = ?", (str(legacy),))
                ).fetchone()
            if key in markers:
                continue
            if known is not None:
                markers.add(key)
                changed = True
                continue
            same = None
            async with registry() as db:
                same = await (
                    await db.execute(
                        "SELECT id FROM agents WHERE name = ? COLLATE NOCASE AND role = ? COLLATE NOCASE",
                        (row["name"], row["role"]),
                    )
                ).fetchone()
            if same is not None:
                markers.add(key)
                changed = True
                continue
            folder.mkdir(parents=True, exist_ok=True)
            legacy.write_text(
                "---\n"
                f"url: {row['url'] or ''}\n"
                "input: user question\n"
                "output: text\n"
                f"params: {row['params'] or '{}'}\n"
                "---\n\n"
                f"{row['role']}\n",
                encoding="utf-8",
            )
            agent_id = new_id()
            now = utc_now()
            async with registry() as db:
                await db.execute(
                    """INSERT INTO agents(id, name, role, file_path, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (agent_id, row["name"], row["role"], str(legacy), now, now),
                )
                await db.execute(
                    "INSERT OR IGNORE INTO project_agents(project_id, agent_id) VALUES (?, ?)",
                    (project_id, agent_id),
                )
            markers.add(key)
            changed = True
    if changed:
        folder.mkdir(parents=True, exist_ok=True)
        marker_path.write_text(json.dumps(sorted(markers)), encoding="utf-8")


async def run_agent(agent: dict, question: str, language: str = "en", project_id: str = "") -> str:
    from typing import TypedDict

    from langgraph.graph import END, StateGraph

    from app.services.local_agents import open_site, read_browser, read_outlook, take_screenshot
    from app.services.web_service import search_web

    class FetchState(TypedDict):
        question: str
        web: str

    spec = read_agent_file(agent["file_path"])
    if spec.get("kind") == "outlook":
        return await read_outlook(project_id)
    if spec.get("kind") == "browser":
        return await read_browser()
    if spec.get("kind") == "screenshot":
        return await take_screenshot(project_id)
    if spec.get("kind") == "open_url":
        return await open_site(question, spec.get("url") or "")
    if spec.get("kind") == "web":
        return await search_web(question)
    if not spec["url"].startswith(("http://", "https://")):
        raise ValueError("The agent file has no http or https link.")

    async def call(state: FetchState) -> dict:
        text = await fetch_agent(
            spec["url"],
            state["question"],
            spec.get("params") or {},
            spec.get("instruction") or "",
            spec.get("input") or "",
            spec.get("output") or "",
            language,
        )
        return {"web": text}

    graph = StateGraph(FetchState)
    graph.add_node("fetch", call)
    graph.set_entry_point("fetch")
    graph.add_edge("fetch", END)
    result = await graph.compile().ainvoke({"question": question, "web": ""})
    return result.get("web", "")
