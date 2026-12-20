"""Ticket record built once from indexed rows. Fact questions read it; the model does not."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from pathlib import Path

from app.services.facts import extract_facts, number_facts

_KEY = "case_record"
_TABLE_STEM = re.compile(r"^[A-Z][A-Z0-9_]{2,}$")
_DATE = re.compile(r"\b(\d{2})[./](\d{2})[./](\d{4})\b")
_SHIFT = re.compile(
    r"(\d{1,2})[./](\d{1,2})[./](\d{4}).{0,48}?(?:минус|minus|-)\s*(\d{1,4})\s*(?:дн|day)",
    re.I | re.S,
)
_COUNT_Q = re.compile(r"сколько|how many|число строк|число поставок|count of", re.I)
_STATUS_Q = re.compile(r"статус|approved|rejected|одобрен|отклон", re.I)
_OPTION_Q = re.compile(r"вариант|опци|option|что предлож", re.I)
_PROCESS = re.compile(r"(?i)actual results|лист\s+Process|\bProcess\b|лист\s+Data")
_MAX_ROWS = 3000
_LINE = 280


def empty_record() -> dict:
    return {
        "built": False,
        "counts": {},
        "rows": [],
        "options": [],
        "amounts": [],
        "statuses": [],
        "dates": [],
    }


def table_name(path: str) -> str:
    stem = Path(str(path).replace("\\", "/")).stem.upper()
    if _TABLE_STEM.fullmatch(stem):
        return stem
    return ""


def _digits(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def _long_numbers(text: str) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    for item in number_facts(text):
        if len(item) < 6 or item in seen:
            continue
        seen.add(item)
        found.append(item)
    return found[:12]


def _data_lines(text: str) -> list[str]:
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    piped = [line for line in lines if line.count("|") >= 1]
    if len(piped) >= 2:
        return piped[1:]
    return []


def _clip(text: str) -> str:
    flat = " ".join((text or "").split())
    return flat[:_LINE]


def build_record(chunks: list[dict]) -> dict:
    """One row per table line or per excerpt that carries a long number. Counts are row totals."""
    record = empty_record()
    counts: dict[str, int] = {}
    seen_lines: set[str] = set()
    options: list[str] = []
    amounts: list[str] = []
    statuses: list[str] = []
    dates: list[str] = []

    def _keep(item: str, bucket: list[str], limit: int) -> None:
        clean = " ".join(item.split())
        if not clean or clean.lower() in {value.lower() for value in bucket}:
            return
        if len(bucket) < limit:
            bucket.append(clean)

    for chunk in chunks:
        path = str(chunk.get("path") or "")
        if path.replace("\\", "/").lower().startswith("core/"):
            continue
        text = str(chunk.get("text") or "")
        if not text.strip():
            continue
        table = table_name(path)
        lines = _data_lines(text) or [text]
        facts = extract_facts(text)
        for amount in facts.get("amounts") or []:
            _keep(amount, amounts, 40)
        for status in facts.get("statuses") or []:
            _keep(status, statuses, 12)
        for match in _DATE.finditer(text):
            _keep(match.group(0), dates, 20)
        if _PROCESS.search(text) or "process" in Path(path).stem.lower():
            for line in text.splitlines():
                piece = line.strip()
                if 8 <= len(piece) <= 180 and re.search(r"[A-Za-zА-Яа-я]{3}", piece):
                    _keep(piece, options, 12)
        for line in lines:
            numbers = _long_numbers(line)
            if not numbers and not table:
                continue
            if table:
                counts[table] = counts.get(table, 0) + 1
            clipped = _clip(line)
            if not clipped or clipped in seen_lines:
                continue
            seen_lines.add(clipped)
            if len(record["rows"]) >= _MAX_ROWS:
                continue
            record["rows"].append({"path": path, "table": table, "numbers": numbers, "line": clipped})
    record["built"] = True
    record["counts"] = counts
    record["options"] = options
    record["amounts"] = amounts
    record["statuses"] = statuses
    record["dates"] = dates
    return record


def allowed_numbers(record: dict) -> set[str]:
    found: set[str] = set()
    for row in record.get("rows") or []:
        for item in row.get("numbers") or []:
            if item:
                found.add(str(item))
    for amount in record.get("amounts") or []:
        found.update(item for item in number_facts(amount) if len(item) >= 4)
    for value in (record.get("counts") or {}).values():
        found.add(str(int(value)))
    for date in record.get("dates") or []:
        found.add(_digits(date))
    return found


def answer_date_shift(question: str, language: str) -> str | None:
    match = _SHIFT.search(question or "")
    if match is None:
        return None
    day, month, year, days = (int(match.group(i)) for i in range(1, 5))
    try:
        start = datetime(year, month, day)
    except ValueError:
        return None
    end = start - timedelta(days=days)
    shown_start = start.strftime("%d.%m.%Y")
    shown_end = end.strftime("%d.%m.%Y")
    del language
    return f"{shown_start} minus {days} days is {shown_end}."


def _rows_for(record: dict, question: str) -> list[dict]:
    wanted = {item for item in _long_numbers(question)}
    if not wanted:
        return []
    return [row for row in record.get("rows") or [] if wanted & set(row.get("numbers") or [])][:6]


def _named_table(question: str, record: dict) -> str:
    sample = (question or "").upper().replace("Ё", "Е")
    names = sorted((record.get("counts") or {}), key=len, reverse=True)
    for name in names:
        if name and name in sample:
            return name
    return ""


def lookup_answer(question: str, record: dict, language: str, kind: str) -> str | None:
    """Number, count, status, date, and option questions. Cause and comparison stay with the model."""
    shifted = answer_date_shift(question, language)
    if shifted:
        return shifted
    if kind in {"deep", "compare"}:
        return None
    table = _named_table(question, record)
    if table and _COUNT_Q.search(question or ""):
        total = int(record["counts"][table])
        return f"{table} rows in the case record: {total}."
    hits = _rows_for(record, question)
    if hits and kind in {"fact", "calc", "table"}:
        lines = []
        for row in hits[:4]:
            where = row.get("table") or Path(str(row.get("path") or "")).name
            lines.append(f"{where}: {row.get('line')}")
        body = "\n".join(lines)
        return "From the case record:\n" + body
    if kind == "fact" and _STATUS_Q.search(question or "") and record.get("statuses"):
        names = ", ".join(record["statuses"])
        return f"Status in the case record: {names}."
    if kind in {"fact", "table"} and _OPTION_Q.search(question or "") and record.get("options"):
        body = "\n".join(f"- {item}" for item in record["options"][:8])
        return "Options from the case record:\n" + body
    return None


def render_record(record: dict, question: str, language: str) -> str:
    """Short brief for a cause or comparison. Raw OCR stays out of the prompt."""
    if not record or not (record.get("rows") or record.get("counts") or record.get("options")):
        return ""
    del language
    title = "Case record. Use only these numbers. Do not write code."
    count_label = "Rows"
    option_label = "Options"
    row_label = "Rows"
    lines = [title]
    counts = record.get("counts") or {}
    if counts:
        lines.append(count_label + ": " + ", ".join(f"{name} {total}" for name, total in counts.items()))
    if record.get("options"):
        lines.append(option_label + ": " + "; ".join(record["options"][:6]))
    if record.get("statuses"):
        lines.append("Status: " + ", ".join(record["statuses"]))
    picked = _rows_for(record, question) or list(record.get("rows") or [])[:6]
    if picked:
        lines.append(row_label + ":")
        for row in picked[:8]:
            where = row.get("table") or Path(str(row.get("path") or "")).name
            lines.append(f"- {where}: {row.get('line')}")
    text = "\n".join(lines)
    return text[:1800]


def ground_answer(text: str, record: dict) -> str:
    """Drop a long number the case record does not contain."""
    allowed = allowed_numbers(record)
    if not text or not allowed:
        return text

    def replace(match: re.Match[str]) -> str:
        raw = match.group(0)
        digits = _digits(raw)
        if len(digits) < 6 or digits in allowed:
            return raw
        return ""

    cleaned = re.sub(r"\d[\d \u00a0.,]{4,}\d", replace, text)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r" +\n", "\n", cleaned)
    return cleaned.strip() or text


async def load_record(project_id: str) -> dict:
    from app.db.database import project_db

    async with project_db(project_id) as db:
        row = await (await db.execute("SELECT value FROM settings WHERE key = ?", (_KEY,))).fetchone()
    if row is None:
        return empty_record()
    try:
        data = json.loads(row["value"])
    except json.JSONDecodeError:
        return empty_record()
    if not isinstance(data, dict):
        return empty_record()
    base = empty_record()
    base.update({key: data.get(key) or base[key] for key in base})
    return base


async def save_record(project_id: str, record: dict) -> None:
    from app.db.database import project_db

    payload = json.dumps(record, ensure_ascii=False)
    async with project_db(project_id) as db:
        await db.execute(
            """INSERT INTO settings(key, value) VALUES (?, ?)
               ON CONFLICT(key) DO UPDATE SET value = excluded.value""",
            (_KEY, payload),
        )


async def rebuild_record(project_id: str) -> dict:
    from app.db.database import project_db

    async with project_db(project_id) as db:
        rows = await (
            await db.execute(
                """SELECT COALESCE(f.path, '') AS path, c.text
                   FROM chunks c LEFT JOIN files f ON f.id = c.file_id"""
            )
        ).fetchall()
    chunks = [{"path": row["path"], "text": row["text"]} for row in rows]
    record = build_record(chunks)
    await save_record(project_id, record)
    return record


async def ensure_record(project_id: str) -> dict:
    current = await load_record(project_id)
    if current.get("built"):
        return current
    return await rebuild_record(project_id)
