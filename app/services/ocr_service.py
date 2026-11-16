"""RapidOCR for photos and scanned pages. Font files are skipped."""

from __future__ import annotations

from pathlib import Path

class OcrError(RuntimeError):
    """The OCR engine failed. The image itself is not a corrupt file."""


_engine = None


def _get_engine():
    global _engine
    if _engine is None:
        try:
            from rapidocr_onnxruntime import RapidOCR
        except ImportError:
            from rapidocr import RapidOCR
        _engine = RapidOCR()
    return _engine


def read_image(path: Path) -> str:
    """Return the words as the engine read them. Program names stay as on the screen."""
    if path.suffix.lower() == ".ttf":
        return ""
    try:
        result, _elapsed = _get_engine()(str(path))
    except Exception as exc:
        raise OcrError(str(exc)) from exc
    if not result:
        return ""
    lines = []
    for item in result:
        if len(item) > 1 and item[1]:
            lines.append(str(item[1]))
    return "\n".join(lines)
