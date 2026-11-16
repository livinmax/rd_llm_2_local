"""Outbound agent calls. Project chunks never leave the machine."""

from __future__ import annotations

import html
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

import httpx

_TAG = re.compile(r"<[^>]+>")
_DEFENDER = Path(r"C:\Program Files\Windows Defender\MpCmdRun.exe")


def _allowed(url: str, agent_url: str) -> bool:
    target = urlparse(url)
    allowed = urlparse(agent_url)
    return (
        target.scheme in {"http", "https"}
        and target.netloc == allowed.netloc
        and target.path.startswith(allowed.path or "/")
    )


def _scan(path: Path) -> None:
    if not _DEFENDER.is_file():
        raise RuntimeError("Windows Defender was not found, so the binary agent reply was rejected.")
    completed = subprocess.run(
        [str(_DEFENDER), "-Scan", "-ScanType", "3", "-File", str(path), "-DisableRemediation"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if completed.returncode != 0:
        raise RuntimeError("The agent file did not pass the virus scan.")


def _as_text(response: httpx.Response) -> str:
    content_type = response.headers.get("content-type", "")
    if "html" in content_type or response.text.lstrip().startswith("<"):
        raw = _TAG.sub(" ", response.text)
        return html.unescape(re.sub(r"\s+", " ", raw)).strip()[:8000]
    if content_type.startswith("text/") or "json" in content_type:
        return response.text[:8000]
    with tempfile.NamedTemporaryFile(delete=False) as handle:
        handle.write(response.content)
        path = Path(handle.name)
    try:
        _scan(path)
        return path.read_bytes()[:8000].decode("utf-8", errors="replace")
    finally:
        path.unlink(missing_ok=True)


def _host(url: str) -> str:
    return urlparse(url).netloc.lower()


def _plain(value: str) -> str:
    raw = _TAG.sub("", value or "")
    return html.unescape(re.sub(r"\s+", " ", raw)).strip()


def _portal_home(agent_url: str) -> bool:
    parsed = urlparse(agent_url)
    return _host(agent_url) == "developers.sap.com" and parsed.path in {"", "/"}


async def _portal_search(question: str, agent_url: str) -> str:
    safe = question.strip().replace("'", " ")
    target = f"https://developers.sap.com/search/semantic_search(query='{quote(safe, safe='')}')"
    if not _allowed(target, agent_url):
        raise ValueError("Search left the agent address.")
    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
        response = await client.get(
            target,
            headers={"Accept": "application/json", "User-Agent": "jobless"},
        )
        response.raise_for_status()
        if urlparse(str(response.url)).netloc.lower() != "developers.sap.com":
            raise RuntimeError("developers.sap.com search redirected to another site.")
    rows = response.json().get("value") or []
    lines = []
    seen: set[str] = set()
    for item in rows:
        key = str(item.get("slug") or item.get("url") or "")
        if not key or key in seen:
            continue
        seen.add(key)
        title = str(item.get("title") or key)
        kind = str(item.get("contentType") or "material")
        step = item.get("stepNumber")
        step_text = f", step {step}" if step else ""
        snippet = str(item.get("snippet") or "").replace("+", " ").strip()
        path = str(item.get("url") or "")
        link = "https://developers.sap.com" + path if path.startswith("/") else path
        lines.append(f"{title} ({kind}{step_text})\n{snippet}\n{link}")
        if len(lines) >= 5:
            break
    if not lines:
        raise RuntimeError("developers.sap.com search found no material.")
    return "\n\n".join(lines)[:8000]


async def _get_json(url: str, params: dict, host: str) -> dict:
    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
        response = await client.get(
            url,
            params=params,
            headers={"Accept": "application/json", "User-Agent": "jobless"},
        )
        response.raise_for_status()
        if _host(str(response.url)) != host:
            raise RuntimeError(f"{host} search redirected to another site.")
    return response.json()


async def _help_search(question: str, agent_url: str) -> str:
    if _host(agent_url) != "help.sap.com":
        raise ValueError("Search left the agent address.")
    query = question.strip()[:300]
    if not query:
        raise RuntimeError("Empty question for help.sap.com.")
    data = await _get_json(
        "https://help.sap.com/http.svc/elasticsearch",
        {
            "transtype": "standard,html",
            "state": "PRODUCTION,TEST,DRAFT",
            "q": query,
            "to": "4",
            "area": "content",
            "advancedSearch": "0",
            "excludeNotSearchable": "1",
            "language": "en-US",
        },
        "help.sap.com",
    )
    rows = ((data.get("data") or {}).get("results")) or []
    lines = []
    seen: set[str] = set()
    for item in rows:
        path = str(item.get("url") or "")
        if not path or path in seen:
            continue
        seen.add(path)
        link = path if path.startswith("http") else "https://help.sap.com" + path
        title = _plain(str(item.get("title") or path))
        product = _plain(str(item.get("product") or "SAP Help"))
        version = _plain(str(item.get("version") or ""))
        where = f"{product} {version}".strip()
        snippet = _plain(str(item.get("snippet") or ""))
        lines.append(f"{title} ({where})\n{snippet}\n{link}")
        if len(lines) >= 5:
            break
    if not lines:
        raise RuntimeError("help.sap.com search found no material.")
    return "\n\n".join(lines)[:8000]


_COMMUNITY_STOP = {
    "the", "a", "an", "of", "in", "on", "for", "to", "and", "or", "is", "are",
    "how", "what", "why", "with", "sap",
}


def _community_query(question: str) -> str:
    """Latin terms only. The forum ANDs every word, so Russian text finds nothing."""
    raw = re.findall(r"[A-Za-z][A-Za-z0-9_]{2,}", question)
    ident: list[str] = []
    rest: list[str] = []
    seen: set[str] = set()
    for word in raw:
        key = word.lower()
        if key in seen or key in _COMMUNITY_STOP:
            continue
        seen.add(key)
        if re.search(r"[\d_]", word):
            ident.append(word)
        else:
            rest.append(word)
    rest.sort(key=len, reverse=True)
    chosen = ident[:3] if ident else rest[:2]
    if chosen:
        return " ".join(chosen)
    return question.strip()[:300].replace("\\", "\\\\").replace("'", " ")


async def _community_rows(where: str) -> list:
    liql = (
        "SELECT subject, search_snippet, post_time, view_href "
        f"FROM messages WHERE {where} AND depth = 0 LIMIT 5"
    )
    data = await _get_json(
        "https://community.sap.com/api/2.0/search",
        {"q": liql},
        "community.sap.com",
    )
    if data.get("status") != "success":
        raise RuntimeError("community.sap.com search rejected the query.")
    return ((data.get("data") or {}).get("items")) or []


async def _community_search(question: str, agent_url: str) -> str:
    if _host(agent_url) != "community.sap.com":
        raise ValueError("Search left the agent address.")
    query = _community_query(question).replace("\\", "\\\\").replace("'", " ")
    if not query:
        raise RuntimeError("Empty question for community.sap.com.")
    rows = await _community_rows(f"subject MATCHES '{query}'")
    if not rows:
        rows = await _community_rows(
            f"(subject MATCHES '{query}' OR body MATCHES '{query}')"
        )
    lines = []
    seen: set[str] = set()
    for item in rows:
        link = str(item.get("view_href") or "")
        if not link or link in seen:
            continue
        if not link.startswith("http"):
            link = "https://community.sap.com" + link
        seen.add(link)
        title = _plain(str(item.get("subject") or link))
        posted = str(item.get("post_time") or "")[:10]
        snippet = _plain(str(item.get("search_snippet") or ""))
        when = f" ({posted})" if posted else ""
        lines.append(f"{title}{when}\n{snippet}\n{link}")
        if len(lines) >= 5:
            break
    if not lines:
        raise RuntimeError("community.sap.com search found no material.")
    return "\n\n".join(lines)[:8000]


def _result_link(href: str) -> str:
    href = html.unescape(href.strip())
    if href.startswith("//"):
        href = "https:" + href
    parsed = urlparse(href)
    target = unquote((parse_qs(parsed.query).get("uddg") or [""])[0])
    link = target or href
    if urlparse(link).scheme not in {"http", "https"}:
        return ""
    if urlparse(link).netloc.lower().endswith("duckduckgo.com"):
        return ""
    return link


async def search_web(question: str) -> str:
    query = question.strip()[:300]
    if not query:
        raise RuntimeError("Empty search question.")
    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
        response = await client.get(
            "https://html.duckduckgo.com/html/",
            params={"q": query},
            headers={
                "Accept": "text/html",
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
                ),
            },
        )
        response.raise_for_status()
    titles = re.findall(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', response.text, re.S)
    snippets = re.findall(r'class="result__snippet"[^>]*>(.*?)</(?:a|td|div)>', response.text, re.S)
    lines = []
    seen: set[str] = set()
    for index, (href, title_html) in enumerate(titles):
        link = _result_link(href)
        if not link or link in seen:
            continue
        seen.add(link)
        title = _plain(title_html) or link
        snippet = _plain(snippets[index]) if index < len(snippets) else ""
        lines.append(f"{title}\n{snippet}\n{link}".strip())
        if len(lines) >= 5:
            break
    if not lines:
        raise RuntimeError("Web search found no material.")
    return "\n\n".join(lines)[:8000]


async def fetch_agent(
    agent_url: str,
    question: str,
    params: dict,
    instruction: str = "",
    incoming: str = "",
    output: str = "",
    language: str = "en",
) -> str:
    if not _allowed(agent_url, agent_url):
        raise ValueError("The agent must have an http or https link.")
    host = _host(agent_url)
    if _portal_home(agent_url):
        return await _portal_search(question, agent_url)
    if host == "help.sap.com":
        return await _help_search(question, agent_url)
    if host == "community.sap.com":
        return await _community_search(question, agent_url)
    payload = {
        "question": question,
        "instruction": instruction[:4000],
        "input": incoming[:1000],
        "output": output[:1000],
        "params": params,
        "language": "en",
    }
    try:
        async with httpx.AsyncClient(timeout=20, follow_redirects=False) as client:
            response = await client.post(agent_url, json=payload)
            response.raise_for_status()
    except httpx.TimeoutException as exc:
        raise TimeoutError(f"{agent_url} did not answer in 20 seconds") from exc
    except httpx.HTTPStatusError as exc:
        code = exc.response.status_code
        raise RuntimeError(
            f"{agent_url} returned {code}. The site page does not accept the question."
        ) from exc
    except httpx.HTTPError as exc:
        raise RuntimeError(str(exc).strip() or exc.__class__.__name__) from exc
    return _as_text(response)
