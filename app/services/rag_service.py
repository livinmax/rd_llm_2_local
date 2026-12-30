"""Hybrid retrieval: FAISS, word overlap, then an ONNX reranker."""

from __future__ import annotations

import asyncio
import re
import threading
from pathlib import Path

import numpy as np

from app.config import (
    CHUNK_MAX,
    CHUNK_OVERLAP,
    CHUNK_TARGET,
    MODELS_DIR,
    RAG_CANDIDATES,
    RAG_CHUNKS,
    RAG_RERANK,
)
from app.db.database import faiss_path, project_db
from app.services.facts import case_bonus, focus_bonus, looks_like_header

_TOKEN = re.compile(r"[A-Za-zА-Яа-я0-9_]{2,}")
_CODE_EXT = {".py", ".java", ".js", ".ts", ".abap", ".cds", ".sql"}
_CODE_BOUNDARY = re.compile(
    r"^(?:async\s+def\s+|def\s+|class\s+|function\s+|"
    r"export\s+(?:default\s+)?(?:function|class)\s+|"
    r"(?:public|private|protected)\s+|"
    r"METHOD\s+|FORM\s+|CLASS\s+|FUNCTION\s+|"
    r"CREATE\s+(?:OR\s+REPLACE\s+)?(?:PROCEDURE|FUNCTION)\s+)",
    re.I,
)
_MD_HEADING = re.compile(r"^#{1,6}\s+\S")
_DRAWING_XML = re.compile(r"(?i)<(?:[\w.]+:)?(?:drawing|blip|pic|wsp|graphicData)\b")
_HEADER_PATH = re.compile(r"(?i)(?:^|[\\/])(header|profile|шапка|профиль)(?:[\\/]|$)")
_lock = threading.Lock()
_embed_session = None
_embed_tokenizer = None
_rank_session = None
_rank_tokenizer = None


def _ready(folder: Path) -> bool:
    return (folder / "model.onnx").is_file() and (folder / "tokenizer.json").is_file()


def embed_folder() -> Path | None:
    base = MODELS_DIR / "e5-base"
    if _ready(base):
        return base
    small = MODELS_DIR / "e5-small"
    if _ready(small):
        return small
    return None


def embeddings_ready() -> bool:
    return embed_folder() is not None


def reranker_ready() -> bool:
    return _ready(MODELS_DIR / "reranker")


def _load(folder: Path, length: int):
    import onnxruntime as ort
    from tokenizers import Tokenizer

    tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
    tokenizer.enable_truncation(max_length=length)
    tokenizer.enable_padding(length=length)
    session = ort.InferenceSession(str(folder / "model.onnx"), providers=["CPUExecutionProvider"])
    return session, tokenizer


def _embedder():
    global _embed_session, _embed_tokenizer
    with _lock:
        folder = embed_folder()
        if folder is None:
            raise FileNotFoundError("Missing models_cache/e5-base (model.onnx and tokenizer.json).")
        if _embed_session is None:
            _embed_session, _embed_tokenizer = _load(folder, 256)
        return _embed_session, _embed_tokenizer


def _reranker():
    global _rank_session, _rank_tokenizer
    with _lock:
        if _rank_session is None:
            _rank_session, _rank_tokenizer = _load(MODELS_DIR / "reranker", 256)
        return _rank_session, _rank_tokenizer


def _feeds(session, input_ids: np.ndarray, attention: np.ndarray, type_ids: np.ndarray | None) -> dict:
    feeds = {}
    for item in session.get_inputs():
        name = item.name.lower()
        if "mask" in name:
            feeds[item.name] = attention
        elif "type" in name:
            feeds[item.name] = type_ids if type_ids is not None else np.zeros_like(input_ids)
        else:
            feeds[item.name] = input_ids
    return feeds


def _embed_batch(texts: list[str], prefix: str) -> np.ndarray:
    session, tokenizer = _embedder()
    encoded = tokenizer.encode_batch([f"{prefix}{text}" for text in texts])
    input_ids = np.asarray([item.ids for item in encoded], dtype=np.int64)
    attention = np.asarray([item.attention_mask for item in encoded], dtype=np.int64)
    type_ids = None
    if encoded and encoded[0].type_ids:
        type_ids = np.asarray([item.type_ids for item in encoded], dtype=np.int64)
    hidden = session.run(None, _feeds(session, input_ids, attention, type_ids))[0]
    if hidden.ndim == 3:
        mask = attention[..., None].astype(np.float32)
        hidden = (hidden * mask).sum(axis=1) / np.clip(mask.sum(axis=1), 1, None)
    vectors = np.asarray(hidden, dtype=np.float32)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.clip(norms, 1e-8, None)


def embed_texts(texts: list[str], prefix: str) -> np.ndarray:
    if not texts:
        return np.zeros((0, 1), dtype=np.float32)
    parts = [_embed_batch(texts[start : start + 16], prefix) for start in range(0, len(texts), 16)]
    return np.concatenate(parts, axis=0)


def _blocks(text: str, suffix: str) -> list[str]:
    if suffix in _CODE_EXT:
        blocks: list[str] = []
        current: list[str] = []
        for line in text.split("\n"):
            if current and _CODE_BOUNDARY.match(line.strip()):
                blocks.append("\n".join(current))
                current = [line]
            else:
                current.append(line)
        if current:
            blocks.append("\n".join(current))
        return blocks
    if suffix == ".md":
        blocks = []
        current = []
        for line in text.split("\n"):
            if current and _MD_HEADING.match(line.strip()):
                blocks.append("\n".join(current))
                current = [line]
            else:
                current.append(line)
        if current:
            blocks.append("\n".join(current))
        return blocks
    if suffix in {".html", ".xml"}:
        return [piece for piece in re.split(r"(?i)(?=<h[1-6]\b)", text) if piece.strip()]
    return re.split(r"\n\s*\n", text)


def _window(text: str, size: int, overlap: int) -> list[str]:
    pieces = []
    start = 0
    while start < len(text):
        pieces.append(text[start : start + size].strip())
        if start + size >= len(text):
            break
        start += size - overlap
    return [piece for piece in pieces if piece]


def _is_drawing_chunk(text: str) -> bool:
    if not text or text.count("<") < 4:
        return False
    return _DRAWING_XML.search(text) is not None


def _table_rows(block: str) -> list[str]:
    """One chunk per document row. The header stays on the row so the cells keep their names."""
    lines = [line.strip() for line in block.splitlines() if line.strip()]
    if len(lines) < 2:
        return [block.strip()] if block.strip() else []
    title = ""
    body = lines
    if body and body[0].startswith("#"):
        title = body[0]
        body = body[1:]
    piped = [line for line in body if line.count("|") >= 1]
    if len(piped) < 2 or len(piped) < max(len(body), 1) * 0.5:
        return [block.strip()]
    header = piped[0]
    rows = []
    for row in piped[1:]:
        rows.append("\n".join(part for part in (title, header, row) if part))
    return rows


def chunk_text(text: str, suffix: str = "") -> list[str]:
    clean = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not clean:
        return []
    chunks: list[str] = []
    buffer = ""
    for block in _blocks(clean, suffix.lower()):
        piece = block.strip()
        if not piece or _is_drawing_chunk(piece):
            continue
        rows = _table_rows(piece)
        if len(rows) > 1:
            if buffer:
                chunks.append(buffer)
                buffer = ""
            chunks.extend(row for row in rows if not _is_drawing_chunk(row))
            continue
        if len(piece) > CHUNK_MAX:
            if buffer:
                chunks.append(buffer)
                buffer = ""
            chunks.extend(_window(piece, CHUNK_MAX, CHUNK_OVERLAP))
            continue
        if buffer and len(buffer) + 1 + len(piece) > CHUNK_TARGET:
            chunks.append(buffer)
            tail = buffer[-CHUNK_OVERLAP:].strip()
            buffer = f"{tail}\n{piece}".strip() if tail else piece
            if len(buffer) > CHUNK_MAX:
                chunks.append(piece)
                buffer = ""
        else:
            buffer = f"{buffer}\n{piece}".strip() if buffer else piece
    if buffer:
        chunks.append(buffer)
    return chunks


def _fts_match(query: str) -> str:
    tokens = sorted(set(_TOKEN.findall(query.lower())), key=len, reverse=True)[:12]
    parts = [f'"{token.replace(chr(34), "")}"' for token in tokens if token]
    return " OR ".join(parts)


def _vector_ids(query: str, index_file: Path, limit: int) -> list[int]:
    if not embeddings_ready() or not index_file.is_file():
        return []
    import faiss

    index = faiss.deserialize_index(np.frombuffer(index_file.read_bytes(), dtype=np.uint8).copy())
    vector = embed_texts([query], "query: ")
    if index.d != vector.shape[1] or index.ntotal == 0:
        return []
    stamp = index_file.with_suffix(".embedder")
    folder = embed_folder()
    if stamp.is_file() and folder is not None and stamp.read_text(encoding="utf-8").strip() != folder.name:
        return []
    scores, ids = index.search(vector, min(limit, index.ntotal))
    found = []
    for chunk_id, score in zip(ids[0], scores[0]):
        if int(chunk_id) == -1 or float(score) <= 0:
            continue
        found.append(int(chunk_id))
    return found


def _is_drawing_path(path: str) -> bool:
    low = path.replace("\\", "/").lower()
    name = low.rsplit("/", 1)[-1]
    return "/drawings/" in low or "drawing" in name and name.endswith(".xml")


def _is_screenshot(path: str) -> bool:
    return Path(path).suffix.lower() in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}


def _near_duplicate(left: str, right: str) -> bool:
    a = set(_TOKEN.findall(left.lower()))
    b = set(_TOKEN.findall(right.lower()))
    if len(a) < 4 or len(b) < 4:
        return False
    return len(a & b) / len(a | b) >= 0.72


def _named_in_question(path: str, query: str) -> bool:
    sample = query.lower()
    name = Path(path).name.lower()
    stem = Path(path).stem.lower()
    return bool(name and name in sample) or bool(len(stem) >= 4 and stem in sample)


def _rerank_scores(query: str, rows: list[dict]) -> dict[int, float]:
    if not rows or not reranker_ready():
        return {int(row["id"]): 0.0 for row in rows}
    session, tokenizer = _reranker()
    scores: dict[int, float] = {}
    for start in range(0, len(rows), 8):
        batch = rows[start : start + 8]
        encoded = [tokenizer.encode(query, row["text"]) for row in batch]
        input_ids = np.asarray([item.ids for item in encoded], dtype=np.int64)
        attention = np.asarray([item.attention_mask for item in encoded], dtype=np.int64)
        type_ids = None
        if encoded and encoded[0].type_ids:
            type_ids = np.asarray([item.type_ids for item in encoded], dtype=np.int64)
        logits = session.run(None, _feeds(session, input_ids, attention, type_ids))[0]
        flat = np.asarray(logits, dtype=np.float32).reshape(len(batch), -1)[:, 0]
        for row, score in zip(batch, flat):
            scores[int(row["id"])] = float(score)
    return scores


def _select(
    query: str,
    rows: list[dict],
    recent_paths: list[str],
    limit: int,
    vector_ids: list[int],
    lexical_ids: list[int],
) -> list[dict]:
    if not rows:
        return []
    rank_score: dict[int, float] = {}
    for rank, chunk_id in enumerate(vector_ids):
        rank_score[chunk_id] = rank_score.get(chunk_id, 0.0) + 1.0 / (60 + rank)
    for rank, chunk_id in enumerate(lexical_ids):
        rank_score[chunk_id] = rank_score.get(chunk_id, 0.0) + 1.0 / (60 + rank)
    model_scores = _rerank_scores(query, rows[:RAG_RERANK])
    repeats: dict[str, int] = {}
    for path in recent_paths:
        if path:
            repeats[path] = repeats.get(path, 0) + 1
    scored = []
    for row in rows:
        path = str(row.get("path") or "")
        text = str(row.get("text") or "")
        if _is_drawing_chunk(text) or _is_drawing_path(path):
            continue
        chunk_id = int(row["id"])
        score = model_scores.get(chunk_id, 0.0) + rank_score.get(chunk_id, 0.0)
        score += case_bonus(text)
        score += focus_bonus(query, text)
        if looks_like_header(text) or _HEADER_PATH.search(path):
            score -= 1.2
        if repeats.get(path, 0) >= 2 and not _named_in_question(path, query):
            score -= 2.5
        if _named_in_question(path, query):
            score += 2.0
        scored.append({**row, "score": score})
    scored.sort(key=lambda item: item["score"], reverse=True)
    picked: list[dict] = []
    shots: list[str] = []
    for item in scored:
        text = str(item.get("text") or "")
        path = str(item.get("path") or "")
        if _is_screenshot(path):
            if any(_near_duplicate(text, previous) for previous in shots):
                continue
            shots.append(text)
        picked.append(item)
        if len(picked) >= limit:
            break
    return picked


async def _lexical_ids(db, query: str, limit: int) -> list[int]:
    match = _fts_match(query)
    if not match:
        return []
    try:
        rows = await (
            await db.execute(
                """SELECT chunk_id AS id FROM chunks_fts
                   WHERE chunks_fts MATCH ?
                   ORDER BY bm25(chunks_fts)
                   LIMIT ?""",
                (match, limit),
            )
        ).fetchall()
    except Exception:
        return []
    return [int(row["id"]) for row in rows]


async def search(
    project_id: str,
    query: str,
    limit: int | None = None,
    recent_paths: list[str] | None = None,
) -> list[dict]:
    """Ranked excerpts. SQLite picks candidates; Python does not read the whole case."""
    text = query.strip()
    if not text:
        return []
    keep = limit if limit and limit > 0 else RAG_CHUNKS
    index_file = faiss_path(project_id)
    vector_task = asyncio.create_task(asyncio.to_thread(_vector_ids, text, index_file, RAG_CANDIDATES))
    async with project_db(project_id) as db:
        lexical_ids = await _lexical_ids(db, text, RAG_CANDIDATES)
        vector_ids = await vector_task
        ids = list(dict.fromkeys([*vector_ids, *lexical_ids]))
        if not ids:
            return []
        placeholders = ",".join("?" for _ in ids)
        rows = await (
            await db.execute(
                f"""SELECT c.id, c.text, COALESCE(f.path, '') AS path
                    FROM chunks c
                    LEFT JOIN files f ON f.id = c.file_id
                    WHERE c.id IN ({placeholders})""",
                ids,
            )
        ).fetchall()
    by_id = {int(row["id"]): {"id": int(row["id"]), "text": row["text"], "path": row["path"]} for row in rows}
    ordered_rows = []
    seen: set[int] = set()
    for chunk_id in [*vector_ids, *lexical_ids]:
        row = by_id.get(chunk_id)
        if row is None or chunk_id in seen:
            continue
        seen.add(chunk_id)
        ordered_rows.append(row)
    chosen = await asyncio.to_thread(
        _select,
        text,
        ordered_rows[:RAG_RERANK],
        list(recent_paths or []),
        keep,
        [chunk_id for chunk_id in vector_ids if chunk_id in by_id],
        [chunk_id for chunk_id in lexical_ids if chunk_id in by_id],
    )
    return [
        {"chunk_id": int(item["id"]), "text": item["text"], "path": item.get("path") or ""}
        for item in chosen
    ]


def write_index(project_id: str, ids: list[int], vectors: np.ndarray) -> None:
    import faiss

    path = faiss_path(project_id)
    stamp = path.with_suffix(".embedder")
    if len(ids) == 0:
        path.unlink(missing_ok=True)
        stamp.unlink(missing_ok=True)
        return
    base = faiss.IndexFlatIP(vectors.shape[1])
    index = faiss.IndexIDMap2(base)
    index.add_with_ids(np.ascontiguousarray(vectors, dtype=np.float32), np.asarray(ids, dtype=np.int64))
    path.write_bytes(faiss.serialize_index(index).tobytes())
    folder = embed_folder()
    if folder is not None:
        stamp.write_text(folder.name, encoding="utf-8")
