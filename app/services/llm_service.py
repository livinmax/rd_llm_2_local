"""Qwen2.5-Coder-7B Q4_K_M through llama.cpp. Tokens can be reported while they generate."""

from __future__ import annotations

import re
import threading

from app.config import (
    GGUF_NAME,
    LLM_CONTEXT,
    MODELS_DIR,
    gguf_file,
    gguf_file_small,
    load_manifest,
    physical_cores,
)

_lock = threading.Lock()
_LINE_NO = re.compile(r"^(?:\d+[\.\)]\s*|[-*]\s*)")


def cut_repeated_lines(text: str) -> str:
    """Drop a loop where the same sentence comes back under a new number."""
    finished = text.endswith("\n")
    lines = text.splitlines()
    pending = None if finished or not lines else lines.pop()
    kept: list[str] = []
    seen: set[str] = set()
    previous = ""
    for line in lines:
        key = _LINE_NO.sub("", " ".join(line.split())).lower()
        repeated = bool(key) and (key == previous or (len(key) >= 40 and key in seen))
        if repeated:
            pending = None
            break
        kept.append(line)
        if key:
            seen.add(key)
            previous = key
    if pending is not None:
        kept.append(pending)
    return "\n".join(kept).rstrip()
_engines: dict[str, "LlmEngine"] = {}
_load_error: str | None = None


def runtime_status() -> dict:
    manifest = load_manifest()["llm"]
    path = gguf_file()
    bundled = path is not None and path.parent == MODELS_DIR
    return {
        "ready": path is not None,
        "bundled": bundled,
        "source_ready": path is not None and not bundled,
        "repo": manifest["repo"],
        "file": manifest.get("file", GGUF_NAME),
        "download_dir": str(MODELS_DIR),
        "model_path": str(path) if path else "",
        "load_error": _load_error,
    }


class LlmEngine:
    def __init__(self, model_path: str):
        from llama_cpp import Llama

        cores = physical_cores()
        self.llm = Llama(
            model_path=model_path,
            n_ctx=LLM_CONTEXT,
            n_threads=cores,
            n_threads_batch=cores,
            n_gpu_layers=0,
            n_batch=512,
            use_mmap=True,
            use_mlock=False,
            verbose=False,
        )
        self._arm_cache()

    def _arm_cache(self) -> None:
        """Keep the system prompt and repeated excerpts in the KV cache."""
        try:
            from llama_cpp import LlamaRAMCache

            cache = LlamaRAMCache(capacity_bytes=256 * 1024 * 1024)
            setter = getattr(self.llm, "set_cache", None)
            if setter:
                setter(cache)
            else:
                self.llm.cache = cache
        except Exception:
            return

    def generate(
        self,
        prompt: str,
        max_new: int,
        temperature: float,
        top_p: float,
        top_k: int,
        context: int,
        on_text=None,
    ) -> tuple[str, bool, int, int]:
        limit = min(max(512, context), self.llm.n_ctx())
        token_ids = self.llm.tokenize(prompt.encode("utf-8"), add_bos=False, special=True)
        max_new = max(1, min(max_new, limit - 8))
        if len(token_ids) + max_new >= limit:
            token_ids = token_ids[-(limit - max_new - 8) :]
        parts: list[str] = []
        produced = 0
        truncated = False
        shown = ""

        def emit(text: str) -> None:
            nonlocal shown
            if on_text is None or text == shown:
                return
            shown = text
            on_text(text)

        stream = self.llm.create_completion(
            prompt=token_ids,
            max_tokens=max_new,
            temperature=max(0.0, min(1.5, temperature)),
            top_p=top_p,
            top_k=max(1, top_k),
            repeat_penalty=1.15,
            frequency_penalty=0.2,
            stop=["<|im_end|>", "<|endoftext|>"],
            stream=True,
        )
        try:
            for chunk in stream:
                choice = chunk["choices"][0]
                parts.append(choice.get("text") or "")
                produced += 1
                reason = choice.get("finish_reason")
                raw = "".join(parts)
                if reason:
                    if reason == "length":
                        truncated = True
                    break
                if produced % 8 == 0:
                    cut = cut_repeated_lines(raw)
                    if cut != raw.rstrip():
                        parts[:] = [cut]
                        break
                emit(raw)
        finally:
            close = getattr(stream, "close", None)
            if close:
                close()
        final = cut_repeated_lines("".join(parts))
        emit(final)
        return final, truncated, len(token_ids), produced


def answer_model(compare: bool) -> str:
    """3B writes the factual reply. 7B is only for comparing variants."""
    small = gguf_file_small()
    full = gguf_file()
    chosen = full if compare and full is not None else small or full
    if chosen is None:
        raise FileNotFoundError(
            "Нет файла models_cache\\"
            + GGUF_NAME
            + ". Скачайте один официальный GGUF Qwen2.5-Coder-7B-Instruct-GGUF и положите его в папку проекта."
        )
    return str(chosen)


def get_engine(model_path: str | None = None) -> LlmEngine:
    global _load_error
    path = model_path or (str(gguf_file()) if gguf_file() is not None else "")
    if not path:
        raise FileNotFoundError(
            "Нет файла models_cache\\"
            + GGUF_NAME
            + ". Скачайте один официальный GGUF Qwen2.5-Coder-7B-Instruct-GGUF и положите его в папку проекта."
        )
    with _lock:
        engine = _engines.get(path)
        if engine is None:
            try:
                engine = LlmEngine(path)
                _engines[path] = engine
                _load_error = None
            except ImportError as exc:
                _load_error = str(exc)
                raise RuntimeError(
                    "В переносном Python нет llama-cpp-python. Папка runtime собрана не полностью."
                ) from exc
            except Exception as exc:
                _load_error = str(exc)
                raise
        return engine
