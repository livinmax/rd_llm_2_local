"""Paths, CPU threads, and the response budget for the local assistant."""

from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
PROJECTS_DIR = DATA_DIR / "projects"
REGISTRY_PATH = DATA_DIR / "registry.sqlite"
UI_DIR = ROOT / "app" / "ui"
MODELS_DIR = ROOT / "models_cache"
MANIFEST_PATH = MODELS_DIR / "manifest.json"

HOST = "127.0.0.1"
PORT = int(os.environ.get("LLM_HOME_PORT", "8765"))

# One reply is one generation. The cap stops a long answer; the model can stop earlier.
DEFAULT_MAX_NEW_TOKENS = 768
DEFAULT_CONTEXT = 4096
DEFAULT_TOP_P = 0.9
DEFAULT_TOP_K = 20
TEMPERATURE = 0.6
RAG_CHUNKS = 5
RAG_CANDIDATES = 20
RAG_RERANK = 30
CHUNK_TARGET = 1000
CHUNK_MAX = 1200
CHUNK_OVERLAP = 80
MAX_FILE_BYTES = 20 * 1024 * 1024
LOG_RETENTION_HOURS = 12
GGUF_NAME = "qwen2.5-coder-7b-instruct-q4_k_m.gguf"
LLM_CONTEXT = 8192
_MIN_GGUF_BYTES = 4_600_000_000

SYSTEM_PROMPTS = {
    "ru": (
        "Ты jobless, ассистент по коду и документам одного проекта. "
        "Сначала отвечай по фрагментам проекта. Не выдумывай содержимое файлов. "
        "Не проси прислать текст, скрины или файлы из папки проекта: они уже в индексе. "
        "Если во внешнем тексте есть ссылки, сохрани их в ответе. "
        "Недавние реплики чата показывают, о чём уже говорили. "
        "Отвечай по-русски, код оставляй как код."
    ),
    "en": (
        "You are jobless, an assistant for the code and documents of one project. "
        "Answer from the project excerpts first. Do not invent file contents. "
        "Do not ask the user to paste text, screenshots, or files from the project folder: they are already indexed. "
        "Keep links from the external text in the reply. "
        "Recent chat lines show what was already discussed. "
        "Answer in English and leave code as code."
    ),
    "same": (
        "You are jobless, an assistant for the code and documents of one project. "
        "Answer from the project excerpts first. Do not invent file contents. "
        "Do not ask the user to paste text, screenshots, or files from the project folder: they are already indexed. "
        "Keep links from the external text in the reply. "
        "Recent chat lines show what was already discussed. "
        "Answer in the same language as the user question and leave code as code."
    ),
}
SYSTEM_PROMPT = SYSTEM_PROMPTS["ru"]


def load_manifest() -> dict:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def weights_dir() -> Path:
    pointer = MODELS_DIR / "weights.path"
    if pointer.is_file():
        raw = pointer.read_text(encoding="utf-8").strip().strip('"')
        if raw:
            return Path(raw)
    return Path(r"models_cache")


def llm_dirs() -> tuple[Path, Path]:
    """Download folder from weights.path, and the project models folder."""
    return weights_dir(), MODELS_DIR


def _usable_gguf(path: Path) -> bool:
    name = path.name.lower()
    if path.suffix.lower() != ".gguf" or "of-000" in name:
        return False
    try:
        return path.is_file() and path.stat().st_size >= _MIN_GGUF_BYTES
    except OSError:
        return False


def _first_gguf(folder: Path) -> Path | None:
    if not folder.is_dir():
        return None
    files = [path for path in folder.glob("*.gguf") if _usable_gguf(path)]
    preferred = [path for path in files if path.name.lower() == GGUF_NAME]
    if preferred:
        return preferred[0]
    q4 = [path for path in files if "q4_k_m" in path.name.lower()]
    return (q4 or files)[0] if (q4 or files) else None


def gguf_file() -> Path | None:
    """Official GGUF inside the project folder, then the folder from weights.path."""
    bundled = MODELS_DIR / GGUF_NAME
    if _usable_gguf(bundled):
        return bundled
    local = _first_gguf(MODELS_DIR)
    if local is not None:
        return local
    pointer = weights_dir()
    if _usable_gguf(pointer):
        return pointer
    return _first_gguf(pointer)


def physical_cores() -> int:
    try:
        import psutil

        count = psutil.cpu_count(logical=False)
    except Exception:
        count = None
    if not count:
        logical = os.cpu_count() or 4
        count = max(1, logical // 2)
    return max(1, count)
