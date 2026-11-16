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
            raise FileNotFoundError("Нет models_cache/e5-base (model.onnx и tokenizer.json).")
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


def chunk_text(text: str, suffix: str = "") -> list[str]:
    clean = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not clean:
        return []
    chunks: list[str] = []
    buffer = ""
    for block in _blocks(clean, suffix.lower()):
        piece = block.strip()
        if not piece:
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


def _lexical(query: str, rows: list, limit: int) -> list[tuple[int, str]]:
    needles = set(_TOKEN.findall(query.lower()))
    if not needles:
        return []
    scored = []
    for row in rows:
        words = set(_TOKEN.findall(row["text"].lower()))
        overlap = len(needles & words)
        if overlap:
            scored.append((overlap / len(needles), int(row["id"]), row["text"]))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [(item[1], item[2]) for item in scored[:limit]]


def _vector(query: str, rows: list, index_file: Path, limit: int) -> list[tuple[int, str]]:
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
    by_id = {int(row["id"]): row["text"] for row in rows}
    found = []
    for chunk_id, score in zip(ids[0], scores[0]):
        if int(chunk_id) == -1 or float(score) <= 0:
            continue
        text = by_id.get(int(chunk_id))
        if text:
            found.append((int(chunk_id), text))
    return found


def _fuse(lists: list[list[tuple[int, str]]]) -> list[tuple[int, str]]:
    scores: dict[int, float] = {}
    texts: dict[int, str] = {}
    for ranked in lists:
        for rank, (chunk_id, text) in enumerate(ranked):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (60 + rank)
            texts[chunk_id] = text
    ordered = sorted(scores, key=lambda chunk_id: scores[chunk_id], reverse=True)
    return [(chunk_id, texts[chunk_id]) for chunk_id in ordered[:RAG_RERANK]]


def _rerank(query: str, hits: list[tuple[int, str]]) -> list[tuple[int, str]]:
    if not hits:
        return []
    if not reranker_ready():
        return hits[:RAG_CHUNKS]
    session, tokenizer = _reranker()
    flats: list[np.ndarray] = []
    for start in range(0, len(hits), 8):
        batch = hits[start : start + 8]
        encoded = [tokenizer.encode(query, text) for _chunk_id, text in batch]
        input_ids = np.asarray([item.ids for item in encoded], dtype=np.int64)
        attention = np.asarray([item.attention_mask for item in encoded], dtype=np.int64)
        type_ids = None
        if encoded and encoded[0].type_ids:
            type_ids = np.asarray([item.type_ids for item in encoded], dtype=np.int64)
        logits = session.run(None, _feeds(session, input_ids, attention, type_ids))[0]
        flats.append(np.asarray(logits, dtype=np.float32).reshape(len(batch), -1)[:, 0])
    flat = np.concatenate(flats)
    order = np.argsort(-flat)[:RAG_CHUNKS]
    return [hits[int(index)] for index in order]


def _rank(query: str, rows: list, index_file: Path) -> list[tuple[int, str]]:
    lexical = _lexical(query, rows, RAG_CANDIDATES)
    vector = _vector(query, rows, index_file, RAG_CANDIDATES)
    hits = _fuse([item for item in (vector, lexical) if item])
    if not hits:
        return []
    return _rerank(query, hits)


async def search(project_id: str, query: str) -> list[dict]:
    """Ranked excerpts plus the project file each chunk came from."""
    async with project_db(project_id) as db:
        rows = await (
            await db.execute(
                """SELECT c.id, c.text, COALESCE(f.path, '') AS path
                   FROM chunks c
                   LEFT JOIN files f ON f.id = c.file_id"""
            )
        ).fetchall()
    if not rows or not query.strip():
        return []
    packed = [{"id": int(row["id"]), "text": row["text"]} for row in rows]
    ranked = await asyncio.to_thread(_rank, query, packed, faiss_path(project_id))
    paths = {int(row["id"]): row["path"] for row in rows}
    return [
        {"chunk_id": chunk_id, "text": text, "path": paths.get(chunk_id, "")}
        for chunk_id, text in ranked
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
