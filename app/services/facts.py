"""Case facts: numbers, money, names, statuses. Scoring and the prompt share this."""

from __future__ import annotations

import re

_MONEY = re.compile(
    r"(?i)(?P<num>\d{1,3}(?:[ \u00a0]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)"
    r"\s*(?P<cur>руб(?:\.|лей|ля|ль)?|rur|rub|usd|eur|gbp|₽|€|\$)"
)
_LONG_NUM = re.compile(r"\d[\d \u00a0]{2,}\d|\d{4,}|\d+[.,]\d+")
_STATUS = re.compile(r"(?i)(?:\b(?:approved|rejected)\b|одобрен\w*|отклон(?:ен|ён)\w*)")
_CODE = re.compile(r"\b[A-Z]{2,}(?:[-_][A-Z0-9]{2,})+\b")
_CATEGORY = re.compile(
    r"(?i)(?:категор(?:ия|ии)|category)\s*[:#№-]?\s*([A-Za-zА-Яа-я0-9_./-]{2,40})"
)
_ORDER = re.compile(
    r"(?i)(?:номер\s+заказа|заказ|sales\s*order|order)\s*[:#№-]?\s*([A-Z0-9][A-Z0-9\-/]{3,})"
)
_FIELD = re.compile(
    r"(?i)(?:имя\s+поля|поле|field)\s*[:#№-]?\s*([A-Za-zА-Яа-я0-9_./ -]{2,40})"
)
_ERROR = re.compile(r"(?i)\b(ошибк\w*|error|exception|failed|rejected)\b")
_DATE_Q = re.compile(
    r"^(?:какая\s+(?:сегодня\s+)?дата|какой\s+сегодня\s+день|какое\s+сегодня\s+число|"
    r"сегодняшняя\s+дата|what(?:'s| is) (?:the )?date(?: today)?|today'?s date)\s*\??$",
    re.I,
)
_SAVE_Q = re.compile(
    r"^(?:сохрани(?:ть)?(?:\s+этот)?\s+файл|сохрани(?:ть)?\s+чат|"
    r"save(?:\s+the)?\s+file|save(?:\s+the)?\s+chat)\s*\??$",
    re.I,
)
_DEEP_Q = re.compile(
    r"почему|причин|в\s+ч[её]м\s+ошиб|ошибк|шаг|расхожд|объясни|разбер|"
    r"why|because|steps|discrepan|what(?:'s| is) wrong",
    re.I,
)
_TABLE_Q = re.compile(r"таблиц|table", re.I)
_CALC_Q = re.compile(
    r"посчитай|посчитать|сложи|итого|сколько\s+всего|calculate|\btotal\b|add up",
    re.I,
)
_COMPARE_Q = re.compile(
    r"сравни|вариант|что\s+лучше|чем\s+отличается|compare|versus|\bvs\b",
    re.I,
)
_REPRO_Q = re.compile(
    r"как\s+воспроизв|воспроизвести|воспроизведения|reproduce|how\s+to\s+reproduce",
    re.I,
)
_CASE_Q = re.compile(r"ошибк|поставк|скор|error|deliver|scoring|supply|shipment", re.I)
_ACTUAL = re.compile(r"(?i)actual\s+results?")
_SHEET_PROCESS = re.compile(r"(?i)(?:^|\n)\s*#\s*Process\b|лист\s+Process\b")
_SHEET_DATA = re.compile(r"(?i)(?:^|\n)\s*#\s*Data\b|лист\s+Data\b")
_SIM = re.compile(r"(?i)симуляц|simulation")
_GRID = re.compile(r"(?i)\b(?:грид|grid)\b")


def _digits(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def _status_key(token: str) -> str:
    text = token.lower().replace("ё", "е")
    if text.startswith("approv") or text.startswith("одобр"):
        return "approved"
    if text.startswith("reject") or text.startswith("отклон"):
        return "rejected"
    return text


def number_facts(text: str) -> set[str]:
    found: set[str] = set()
    for match in _MONEY.finditer(text or ""):
        digits = _digits(match.group("num"))
        if len(digits) >= 2:
            found.add(digits)
    for raw in _LONG_NUM.findall(text or ""):
        digits = _digits(raw)
        if len(digits) >= 4:
            found.add(digits)
    return found


def name_facts(text: str) -> set[str]:
    found: set[str] = set()
    for token in _STATUS.findall(text or ""):
        found.add(_status_key(token))
    for token in _CODE.findall(text or ""):
        found.add(token.upper())
    for token in _CATEGORY.findall(text or ""):
        found.add(token.strip().lower())
    for token in _FIELD.findall(text or ""):
        found.add(token.strip().lower())
    return {item for item in found if item}


def fact_set(text: str) -> set[str]:
    return number_facts(text) | name_facts(text)


def overlap(hypothesis: str, reference: str, facts) -> float:
    refs = facts(reference)
    if not refs:
        return 0.0
    return len(refs & facts(hypothesis)) / len(refs)


def classify(question: str) -> str:
    """date, save, compare, calc, deep, table, or fact."""
    text = (question or "").strip()
    if _DATE_Q.match(text):
        return "date"
    if _SAVE_Q.match(text):
        return "save"
    if _COMPARE_Q.search(text):
        return "compare"
    if _CALC_Q.search(text):
        return "calc"
    if _REPRO_Q.search(text):
        return "repro"
    if _TABLE_Q.search(text):
        return "table"
    if _DEEP_Q.search(text):
        return "deep"
    return "fact"


def needs_long(kind: str) -> bool:
    return kind in {"deep", "table", "calc", "compare", "repro"}


def _currency(token: str) -> str:
    text = token.lower().replace("ё", "е")
    if text in {"₽"} or text.startswith("руб") or text in {"rub", "rur"}:
        return "RUB"
    if text in {"$"} or text == "usd":
        return "USD"
    if text in {"€"} or text == "eur":
        return "EUR"
    if text == "gbp":
        return "GBP"
    return token.upper()


def _parse_amount(raw: str) -> float:
    text = raw.replace("\u00a0", " ").strip()
    compact = text.replace(" ", "")
    if "," in compact and "." in compact:
        if compact.rfind(",") > compact.rfind("."):
            compact = compact.replace(".", "").replace(",", ".")
        else:
            compact = compact.replace(",", "")
    elif re.fullmatch(r"\d+,\d{1,2}", compact):
        compact = compact.replace(",", ".")
    else:
        compact = compact.replace(",", "")
    return float(compact)


def sum_amounts(text: str) -> str:
    """Add currency amounts already present in the excerpts. Order ids stay out."""
    grouped: dict[str, float] = {}
    seen: set[tuple[str, str]] = set()
    for match in _MONEY.finditer(text or ""):
        key = (match.group("num"), _currency(match.group("cur")))
        if key in seen:
            continue
        seen.add(key)
        try:
            value = _parse_amount(match.group("num"))
        except ValueError:
            continue
        grouped[key[1]] = grouped.get(key[1], 0.0) + value
    if not grouped:
        return ""
    parts = []
    for name, value in grouped.items():
        shown = str(int(value)) if value.is_integer() else f"{value:.2f}"
        parts.append(f"{shown} {name}")
    return (
        "The sum is already computed in code: "
        + ", ".join(parts)
        + ". Use it in the reply and do not add the numbers again."
    )


def _unique(items: list[str], limit: int = 8) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    for item in items:
        clean = " ".join(item.split())
        key = clean.lower()
        if not clean or key in seen:
            continue
        seen.add(key)
        found.append(clean)
        if len(found) >= limit:
            break
    return found


def extract_facts(text: str) -> dict:
    amounts = [f"{match.group('num')} {_currency(match.group('cur'))}" for match in _MONEY.finditer(text or "")]
    return {
        "orders": _unique(_ORDER.findall(text or "")),
        "amounts": _unique(amounts),
        "categories": _unique(_CATEGORY.findall(text or "")),
        "fields": _unique(_FIELD.findall(text or "")),
        "programs": _unique(_CODE.findall(text or "")),
        "statuses": _unique([_status_key(item) for item in _STATUS.findall(text or "")]),
    }


def has_case_fact(text: str) -> bool:
    facts = extract_facts(text)
    return any(facts.values()) or bool(number_facts(text))


def conclusion(text: str) -> str:
    """Last reply lines that carry numbers or names, not a raw OCR dump."""
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    if not lines and text:
        lines = [" ".join(text.split())]
    picked = [line for line in lines if has_case_fact(line)]
    if not picked:
        return ""
    return "\n".join(picked)[:900]


def merge_card(previous: dict | None, source: str, answer: str) -> dict:
    card = dict(previous or {})
    fresh = extract_facts(source)
    for key, values in fresh.items():
        card[key] = _unique(list(card.get(key) or []) + values)
    tail = conclusion(answer)
    if tail:
        card["tail"] = tail
    elif "tail" not in card:
        card["tail"] = ""
    return card


def render_card(card: dict | None, language: str) -> str:
    card = card or {}
    del language
    copy = {
        "title": "Case card:",
        "orders": "Order",
        "amounts": "Amounts",
        "categories": "Category",
        "fields": "Fields",
        "programs": "Programs",
        "statuses": "Approved/Rejected",
        "tail": "Last conclusion",
    }
    lines = []
    for key in ("orders", "amounts", "categories", "fields", "programs", "statuses"):
        values = card.get(key) or []
        if values:
            lines.append(f"{copy[key]}: {', '.join(values)}")
    tail = " ".join(str(card.get("tail") or "").split())
    if tail:
        lines.append(f"{copy['tail']}: {tail[:700]}")
    if not lines:
        return ""
    return copy["title"] + "\n" + "\n".join(lines)


def asks_case_row(query: str) -> bool:
    """Error, delivery, and scoring questions should surface the case row, not a neighbor screen."""
    return _CASE_Q.search(query or "") is not None


def focus_bonus(query: str, text: str) -> float:
    """Lift Actual results, Process, Data, a simulation, and the row that contains the asked number."""
    if not asks_case_row(query):
        return 0.0
    sample = text or ""
    bonus = 0.0
    if _ACTUAL.search(sample):
        bonus += 4.0
    if _SHEET_PROCESS.search(sample):
        bonus += 3.5
    if _SHEET_DATA.search(sample):
        bonus += 3.5
    if _SIM.search(sample):
        bonus += 3.5
    wanted = {item for item in number_facts(query) if len(item) >= 4}
    if wanted and "|" in sample and wanted & number_facts(sample):
        bonus += 5.0
    if _GRID.search(sample) or looks_like_header(sample):
        bonus -= 2.0
    return bonus


def case_bonus(text: str) -> float:
    """Prefer an excerpt that has the order, the field, and the error over a header."""
    has_order = _ORDER.search(text or "") is not None or any(len(item) >= 5 for item in number_facts(text or ""))
    has_field = _FIELD.search(text or "") is not None
    has_error = _ERROR.search(text or "") is not None
    if has_order and has_field and has_error:
        return 4.0
    if has_order and (has_field or has_error):
        return 2.0
    if has_field and has_error:
        return 1.5
    return 0.0


def looks_like_header(text: str) -> bool:
    sample = (text or "")[:240].lower()
    return any(word in sample for word in ("шапка", "header", "профиль", "user profile"))
