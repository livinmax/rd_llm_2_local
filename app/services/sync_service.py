"""Folder sync: hash, extract, OCR, chunk, FAISS. Pauses while the LLM runs."""

from __future__ import annotations

import asyncio
import hashlib
import re
import zipfile
import xml.etree.ElementTree as ET
from contextlib import contextmanager
from pathlib import Path

from app.config import MAX_FILE_BYTES
from app.db.database import new_id, project_db, registry, utc_now
from app.services.jobs import cpu_lock
from app.services.log_service import log_error
from app.services.ocr_service import OcrError, read_image
from app.services.rag_service import chunk_text, embed_texts, embeddings_ready, write_index

TEXT_EXT = {
    ".txt", ".md", ".py", ".java", ".abap", ".cds", ".xml", ".json", ".csv",
    ".yml", ".yaml", ".sql", ".js", ".ts", ".css", ".properties", ".tsv",
}
DATA_EXT = {".html", ".htm", ".xml", ".json", ".txt", ".csv", ".parquet"}
OFFICE_EXT = {
    ".doc", ".docx", ".docm", ".dotx", ".dotm", ".rtf",
    ".xls", ".xlsx", ".xlsm", ".xlsb", ".xltx", ".xltm",
    ".ppt", ".pptx", ".pptm", ".potx", ".potm",
    ".odt", ".ods", ".odp",
}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}
SOURCE_GROUPS = (
    ("ocr", ("jpeg", "png", "bmp", "tiff", "webp", "pdf")),
    ("office", ("doc", "docx", "rtf", "xls", "xlsx", "xlsb", "ppt", "pptx", "odt", "ods", "odp", "eml")),
    ("markup", ("html", "xml", "md", "json", "yaml")),
    ("notepad", ("txt", "csv", "properties", "parquet")),
    ("code", ("py", "java", "abap", "js", "sql", "css")),
)
FORMAT_SUFFIXES = {
    "jpeg": {".jpg", ".jpeg"},
    "png": {".png"},
    "bmp": {".bmp"},
    "tiff": {".tif", ".tiff"},
    "webp": {".webp"},
    "pdf": {".pdf"},
    "doc": {".doc"},
    "docx": {".docx", ".docm", ".dotx", ".dotm"},
    "rtf": {".rtf"},
    "xls": {".xls"},
    "xlsx": {".xlsx", ".xlsm", ".xltx", ".xltm"},
    "xlsb": {".xlsb"},
    "ppt": {".ppt"},
    "pptx": {".pptx", ".pptm", ".potx", ".potm"},
    "odt": {".odt"},
    "ods": {".ods"},
    "odp": {".odp"},
    "eml": {".eml"},
    "html": {".html", ".htm"},
    "xml": {".xml"},
    "md": {".md"},
    "json": {".json"},
    "yaml": {".yml", ".yaml"},
    "txt": {".txt"},
    "csv": {".csv", ".tsv"},
    "properties": {".properties"},
    "parquet": {".parquet"},
    "py": {".py"},
    "java": {".java"},
    "abap": {".abap", ".cds"},
    "js": {".js", ".ts"},
    "sql": {".sql"},
    "css": {".css"},
}
ALL_FORMATS = tuple(name for _, names in SOURCE_GROUPS for name in names)
OCR_IMAGE_NAMES = frozenset(dict(SOURCE_GROUPS)["ocr"])
LEGACY_OCR = frozenset({"jpeg", "png", "tiff", "webp", "pdf"})
OCR_FORMATS = {name: FORMAT_SUFFIXES[name] for name in OCR_IMAGE_NAMES}
DEFAULT_OCR_FORMATS = frozenset(ALL_FORMATS)

_observer = None


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _cell(value) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _rows_text(rows: list[list[str]], title: str) -> str:
    lines = []
    for cells in rows:
        if any(cells):
            lines.append(" | ".join(cells).strip(" |"))
    if not lines:
        return ""
    return f"# {title}\n" + "\n".join(lines)


def _read_docx(path: Path) -> str:
    from docx import Document
    from docx.oxml.ns import qn
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    document = Document(str(path))
    blocks = []
    for child in document.element.body.iterchildren():
        if child.tag == qn("w:p"):
            text = Paragraph(child, document).text.strip()
            if text:
                blocks.append(text)
        elif child.tag == qn("w:tbl"):
            rows = []
            for row in Table(child, document).rows:
                cells = [cell.text.strip() for cell in row.cells]
                if any(cells):
                    rows.append(" | ".join(cells))
            if rows:
                blocks.append("\n".join(rows))
    return "\n\n".join(blocks)


def _read_rtf(path: Path) -> str:
    from striprtf.striprtf import rtf_to_text

    raw = path.read_bytes()
    try:
        source = raw.decode("utf-8")
    except UnicodeDecodeError:
        source = raw.decode("latin-1", errors="replace")
    return rtf_to_text(source)


def _read_xlsx(path: Path) -> str:
    from openpyxl import load_workbook

    book = load_workbook(path, read_only=True, data_only=True)
    parts = []
    try:
        for sheet in book.worksheets:
            rows = [[_cell(value) for value in row] for row in sheet.iter_rows(values_only=True)]
            text = _rows_text(rows, sheet.title)
            if text:
                parts.append(text)
    finally:
        book.close()
    return "\n\n".join(parts)


def _read_xls(path: Path) -> str:
    import xlrd

    book = xlrd.open_workbook(str(path))
    parts = []
    for sheet in book.sheets():
        rows = [
            [_cell(sheet.cell_value(row, col)) for col in range(sheet.ncols)]
            for row in range(sheet.nrows)
        ]
        text = _rows_text(rows, sheet.name)
        if text:
            parts.append(text)
    return "\n\n".join(parts)


def _read_xlsb(path: Path) -> str:
    from pyxlsb import open_workbook

    parts = []
    with open_workbook(str(path)) as book:
        for name in book.sheets:
            with book.get_sheet(name) as sheet:
                rows = [[_cell(item.v) for item in row] for row in sheet.rows()]
            text = _rows_text(rows, name)
            if text:
                parts.append(text)
    return "\n\n".join(parts)


def _pptx_shape_lines(shape) -> list[str]:
    lines = []
    if getattr(shape, "shape_type", None) == 6:
        for child in shape.shapes:
            lines.extend(_pptx_shape_lines(child))
        return lines
    if getattr(shape, "has_text_frame", False):
        text = shape.text_frame.text.strip()
        if text:
            lines.append(text)
    if getattr(shape, "has_table", False):
        for row in shape.table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            if any(cells):
                lines.append(" | ".join(cells))
    return lines


def _read_pptx(path: Path) -> str:
    from pptx import Presentation

    deck = Presentation(str(path))
    slides = []
    for index, slide in enumerate(deck.slides, 1):
        lines = []
        for shape in slide.shapes:
            lines.extend(_pptx_shape_lines(shape))
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                lines.append(notes)
        if lines:
            slides.append(f"# Slide {index}\n" + "\n".join(lines))
    return "\n\n".join(slides)


@contextmanager
def _office_app(prog_id: str):
    import pythoncom
    import win32com.client

    pythoncom.CoInitialize()
    app = win32com.client.DispatchEx(prog_id)
    try:
        app.Visible = False
    except Exception:
        pass
    try:
        app.DisplayAlerts = 0
    except Exception:
        pass
    try:
        yield app
    finally:
        for closer in (lambda: app.Quit(0), lambda: app.Quit()):
            try:
                closer()
                break
            except Exception:
                continue
        pythoncom.CoUninitialize()


def _read_doc(path: Path) -> str:
    with _office_app("Word.Application") as app:
        document = app.Documents.Open(str(path.resolve()), ReadOnly=True, AddToRecentFiles=False)
        try:
            return str(document.Content.Text)
        finally:
            document.Close(False)


def _read_ppt(path: Path) -> str:
    with _office_app("PowerPoint.Application") as app:
        presentation = app.Presentations.Open(str(path.resolve()), True, False, False)
        try:
            slides = []
            for index in range(1, presentation.Slides.Count + 1):
                slide = presentation.Slides(index)
                lines = []
                for shape_index in range(1, slide.Shapes.Count + 1):
                    shape = slide.Shapes(shape_index)
                    if shape.HasTextFrame and shape.TextFrame.HasText:
                        text = str(shape.TextFrame.TextRange.Text).strip()
                        if text:
                            lines.append(text)
                if lines:
                    slides.append(f"# Slide {index}\n" + "\n".join(lines))
            return "\n\n".join(slides)
        finally:
            presentation.Close()


def _xml_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _inline_text(node: ET.Element) -> str:
    chunks = [node.text or ""]
    for child in list(node):
        if _xml_name(child.tag) not in {"p", "h"}:
            chunks.append(_inline_text(child))
        chunks.append(child.tail or "")
    return "\n".join(chunks).strip()


def _read_odf(path: Path, kind: str) -> str:
    with zipfile.ZipFile(path) as package:
        root = ET.fromstring(package.read("content.xml"))
    if kind == "sheet":
        parts = []
        for table in root.iter():
            if _xml_name(table.tag) != "table":
                continue
            title = "Sheet"
            for key, value in table.attrib.items():
                if key.endswith("}name") and value:
                    title = value
            rows = []
            for row in list(table):
                if _xml_name(row.tag) != "table-row":
                    continue
                cells = []
                for cell in list(row):
                    if _xml_name(cell.tag) not in {"table-cell", "covered-table-cell"}:
                        continue
                    repeat = 1
                    for key, value in cell.attrib.items():
                        if key.endswith("}number-columns-repeated"):
                            repeat = min(int(value or "1"), 32)
                    pieces = [
                        _inline_text(child)
                        for child in cell.iter()
                        if _xml_name(child.tag) in {"p", "h"}
                    ]
                    cells.extend([" ".join(piece for piece in pieces if piece)] * repeat)
                if any(cells):
                    rows.append(" | ".join(cells).strip(" |"))
            if rows:
                parts.append(f"# {title}\n" + "\n".join(rows))
        return "\n\n".join(parts)
    if kind == "show":
        slides = []
        index = 0
        for page in root.iter():
            if _xml_name(page.tag) != "page":
                continue
            index += 1
            lines = [
                _inline_text(node)
                for node in page.iter()
                if _xml_name(node.tag) in {"p", "h"}
            ]
            lines = [line for line in lines if line]
            if lines:
                slides.append(f"# Slide {index}\n" + "\n".join(lines))
        return "\n\n".join(slides)
    lines = [
        _inline_text(node)
        for node in root.iter()
        if _xml_name(node.tag) in {"p", "h"}
    ]
    return "\n".join(line for line in lines if line)


def _read_parquet(path: Path) -> str:
    import pyarrow.parquet as pq

    table = pq.read_table(path)
    names = list(table.column_names)
    columns = [table.column(name).to_pylist() for name in names]
    rows = []
    for index in range(table.num_rows):
        cells = [_cell(column[index]) for column in columns]
        if any(cells):
            rows.append(cells)
    return _rows_text(rows, "parquet")


def _header(value: str | None) -> str:
    from email.header import decode_header

    if not value:
        return ""
    parts = []
    for text, encoding in decode_header(value):
        if isinstance(text, bytes):
            parts.append(text.decode(encoding or "utf-8", errors="replace"))
        else:
            parts.append(text)
    return " ".join(parts).strip()


def _read_eml(path: Path) -> str:
    import email

    message = email.message_from_bytes(path.read_bytes())
    lines = [
        f"From: {_header(message.get('from'))}",
        f"To: {_header(message.get('to'))}",
        f"Subject: {_header(message.get('subject'))}",
        "",
    ]
    plain = ""
    html_body = ""
    parts = message.walk() if message.is_multipart() else [message]
    for part in parts:
        if part.get_content_maintype() == "multipart":
            continue
        payload = part.get_payload(decode=True) or b""
        charset = part.get_content_charset() or "utf-8"
        body = payload.decode(charset, errors="replace").strip()
        if not body:
            continue
        kind = part.get_content_type()
        if kind == "text/plain" and not plain:
            plain = body
        elif kind == "text/html" and not html_body:
            html_body = re.sub(r"<[^>]+>", " ", body)
            html_body = re.sub(r"\s+", " ", html_body).strip()
    lines.append(plain or html_body)
    return "\n".join(lines).strip()


def parse_source_formats(source: str | None, legacy: str | None) -> list[str]:
    """Enabled format names. A missing list means every reader. An old OCR list keeps office and text on."""
    known = set(ALL_FORMATS)
    if source is not None:
        picked = {part.strip() for part in source.split(",") if part.strip() in known}
        return [name for name in ALL_FORMATS if name in picked]
    if legacy is None or not str(legacy).strip():
        return list(ALL_FORMATS)
    picked = {part.strip() for part in str(legacy).split(",") if part.strip() in known}
    if "png" in picked:
        picked.add("bmp")
    images = picked & (LEGACY_OCR | {"bmp"})
    rest = {name for name in ALL_FORMATS if name not in LEGACY_OCR and name != "bmp"}
    return [name for name in ALL_FORMATS if name in images or name in rest]


def _read_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".eml":
        return _read_eml(path)
    if suffix == ".parquet":
        return _read_parquet(path)
    if suffix in TEXT_EXT or suffix in DATA_EXT:
        return path.read_text(encoding="utf-8", errors="replace")
    if suffix in {".docx", ".docm", ".dotx", ".dotm"}:
        return _read_docx(path)
    if suffix == ".doc":
        return _read_doc(path)
    if suffix == ".rtf":
        return _read_rtf(path)
    if suffix in {".xlsx", ".xlsm", ".xltx", ".xltm"}:
        return _read_xlsx(path)
    if suffix == ".xls":
        return _read_xls(path)
    if suffix == ".xlsb":
        return _read_xlsb(path)
    if suffix in {".pptx", ".pptm", ".potx", ".potm"}:
        return _read_pptx(path)
    if suffix == ".ppt":
        return _read_ppt(path)
    if suffix == ".odt":
        return _read_odf(path, "text")
    if suffix == ".ods":
        return _read_odf(path, "sheet")
    if suffix == ".odp":
        return _read_odf(path, "show")
    if suffix == ".pdf":
        import fitz

        parts = []
        with fitz.open(path) as doc:
            for page in doc:
                text = page.get_text("text").strip()
                if len(text) >= 40:
                    parts.append(text)
                    continue
                pix = page.get_pixmap(dpi=120)
                image = Path(str(path) + f".page{page.number}.png")
                pix.save(str(image))
                try:
                    parts.append(read_image(image))
                finally:
                    image.unlink(missing_ok=True)
        return "\n".join(parts)
    if suffix in IMAGE_EXT:
        return read_image(path)
    return ""


def _suffixes(formats: set[str]) -> set[str]:
    allowed = set()
    for name, suffixes in FORMAT_SUFFIXES.items():
        if name in formats:
            allowed |= suffixes
    return allowed


def _is_drawing_xml(path: Path) -> bool:
    if path.suffix.lower() != ".xml":
        return False
    low = str(path).replace("\\", "/").lower()
    return "/drawings/" in low or "drawing" in path.name.lower()


_CORE_NAME = re.compile(
    r"(?i)(?:(?:^|[^A-Z0-9])CORE(?:[^A-Z0-9]|$))"
)
_CORE_SCORE = re.compile(r"(?i)EH")
_CORE_SCORE_WORD = re.compile(r"(?i)score|scoring|скор")
_CORE_JOBS = re.compile(r"(?i)(?:jobs?|джоб)")


def _core_dirs(case_folder: Path) -> list[Path]:
    """Core texts live in a sibling folder, not inside the case directory."""
    found = []
    parent = case_folder.parent
    for name in ("core", "Core", "CORE"):
        path = parent / name
        if path.is_dir() and path not in found:
            found.append(path)
    return found


def _core_file(path: Path) -> bool:
    name = path.name
    if _CORE_NAME.search(name) or _CORE_JOBS.search(name):
        return True
    return _CORE_SCORE.search(name) is not None and _CORE_SCORE_WORD.search(name) is not None


def _expected_files(folder: Path, formats: set[str]) -> list[Path]:
    """Files the index is supposed to hold: the case folder plus the named core specs."""
    found = _iter_files(folder, formats)
    for core in _core_dirs(folder):
        found.extend(path for path in _iter_files(core, formats) if _core_file(path))
    return found


def _shot(path: Path) -> bool:
    return path.suffix.lower() in IMAGE_EXT or path.suffix.lower() == ".pdf"


def _iter_files(folder: Path, formats: set[str]) -> list[Path]:
    allowed = _suffixes(formats)
    found = []
    for path in folder.rglob("*"):
        if not path.is_file() or path.name.startswith("~$") or path.name.startswith("."):
            continue
        if _is_drawing_xml(path):
            continue
        try:
            size = path.stat().st_size
        except OSError:
            continue
        if size > MAX_FILE_BYTES:
            continue
        if path.suffix.lower() in allowed:
            found.append(path)
    return found


async def _ocr_formats(project_id: str) -> set[str]:
    source = await _setting(project_id, "source_formats")
    legacy = None if source is not None else await _setting(project_id, "ocr_formats")
    return set(parse_source_formats(source, legacy))


async def _setting(project_id: str, key: str) -> str | None:
    async with project_db(project_id) as db:
        row = await (await db.execute("SELECT value FROM settings WHERE key = ?", (key,))).fetchone()
    if row is None:
        return None
    return str(row["value"])


async def _put_setting(project_id: str, key: str, value: str) -> None:
    async with project_db(project_id) as db:
        await db.execute(
            """INSERT INTO settings(key, value) VALUES (?, ?)
               ON CONFLICT(key) DO UPDATE SET value = excluded.value""",
            (key, value),
        )


async def index_status(project_id: str) -> dict:
    """ready means every indexed file is in the database and the vector index exists."""
    state = await _setting(project_id, "index_state")
    error = await _setting(project_id, "index_error") or ""
    if state not in {"pending", "running", "ready", "error"}:
        state = "ready"
    return {"index_state": state, "index_error": error}


async def run_ready(project_id: str) -> str:
    """Empty string when a run may start. Zero-byte files and a short index block it."""
    status = await index_status(project_id)
    if status["index_state"] != "ready":
        return status["index_error"] or "The project is still indexing."
    async with registry() as db:
        row = await (
            await db.execute("SELECT folder FROM projects WHERE id = ?", (project_id,))
        ).fetchone()
    if row is None:
        return "Project not found."
    folder = Path(row["folder"])
    if not folder.is_dir():
        return "Project folder not found."
    formats = await _ocr_formats(project_id)
    expected = 0
    for path in _expected_files(folder, formats):
        try:
            size = path.stat().st_size
        except OSError:
            return "The project folder cannot be read. The run did not start."
        if size > 0:
            expected += 1
    async with project_db(project_id) as db:
        reading = await (
            await db.execute("SELECT COUNT(*) AS n FROM files WHERE status = 'reading'")
        ).fetchone()
        done = await (
            await db.execute(
                "SELECT COUNT(*) AS n FROM files WHERE IFNULL(bytes, 0) > 0 AND status IN ('ready', 'empty')"
            )
        ).fetchone()
    if int(reading["n"] or 0) > 0:
        return "The project is still indexing."
    finished = int(done["n"] or 0)
    if finished != expected:
        return f"{finished} files are ready, {expected} are in the folder. The run did not start."
    return ""


async def mark_index(project_id: str, state: str, error: str = "") -> None:
    await _put_setting(project_id, "index_state", state)
    await _put_setting(project_id, "index_error", error[:500])


async def _rebuild_index(project_id: str) -> str:
    """Return an empty string when chunks are stored and vectors are written."""
    async with project_db(project_id) as db:
        rows = await (await db.execute("SELECT id, text FROM chunks ORDER BY id")).fetchall()
        failed = await (
            await db.execute("SELECT COUNT(*) AS n FROM files WHERE status = 'error'")
        ).fetchone()
    if failed and int(failed["n"]) > 0:
        return "Not every file made it into the database."
    if not rows:
        write_index(project_id, [], __import__("numpy").zeros((0, 1), dtype="float32"))
        return ""
    if not embeddings_ready():
        return "The embedding model is missing, so the files were not vectorized."
    async with cpu_lock:
        vectors = await asyncio.to_thread(
            embed_texts, [row["text"] for row in rows], "passage: "
        )
        await asyncio.to_thread(write_index, project_id, [row["id"] for row in rows], vectors)
    return ""


async def sync_project(project_id: str) -> dict:
    async with registry() as db:
        row = await (await db.execute("SELECT folder FROM projects WHERE id = ?", (project_id,))).fetchone()
    if row is None:
        raise FileNotFoundError("Project not found.")
    folder = Path(row["folder"])
    if not folder.is_dir():
        raise FileNotFoundError("Project folder not found.")

    first = (await index_status(project_id))["index_state"] != "ready"
    if first:
        await mark_index(project_id, "running")

    formats = await _ocr_formats(project_id)
    changed = 0
    try:
        changed = await _read_folder(project_id, folder, formats)
        reason = await _rebuild_index(project_id)
        if not reason:
            from app.services.case_record import rebuild_record

            await rebuild_record(project_id)
    except Exception as exc:
        if first:
            text = str(exc).strip() or exc.__class__.__name__
            await mark_index(project_id, "error", text)
        raise
    if first:
        if reason:
            await mark_index(project_id, "error", reason)
        else:
            await mark_index(project_id, "ready")
    return {"changed": changed, "ready": not reason if first else True}


async def _read_folder(project_id: str, folder: Path, formats: set[str]) -> int:
    changed = await _ingest_tree(project_id, folder, formats, "")
    for core in _core_dirs(folder):
        changed += await _ingest_tree(project_id, core, formats, "core", core_only=True)
    return changed


async def _ingest_tree(
    project_id: str,
    folder: Path,
    formats: set[str],
    prefix: str,
    core_only: bool = False,
) -> int:
    changed = 0
    for path in _iter_files(folder, formats):
        if core_only and not _core_file(path):
            continue
        async with cpu_lock:
            digest = await asyncio.to_thread(_sha256, path)
            rel = str(path.relative_to(folder))
            if prefix:
                rel = str(Path(prefix) / rel)
            async with project_db(project_id) as db:
                current = await (
                    await db.execute("SELECT id, sha256, status FROM files WHERE path = ?", (rel,))
                ).fetchone()
                file_id = current["id"] if current else new_id()
                if current and current["sha256"] == digest and current["status"] in {"ready", "empty"}:
                    if current["status"] != "ready" or not _shot(path):
                        continue
                    counted = await (
                        await db.execute("SELECT COUNT(*) AS n FROM chunks WHERE file_id = ?", (file_id,))
                    ).fetchone()
                    if int(counted["n"] or 0) > 0:
                        continue
                await db.execute(
                    """INSERT INTO files(id, path, sha256, bytes, status, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?)
                       ON CONFLICT(path) DO UPDATE SET
                         sha256 = excluded.sha256,
                         bytes = excluded.bytes,
                         status = excluded.status,
                         updated_at = excluded.updated_at""",
                    (file_id, rel, digest, path.stat().st_size, "reading", utc_now()),
                )
                await db.execute("DELETE FROM chunks WHERE file_id = ?", (file_id,))
            try:
                text = await asyncio.to_thread(_read_text, path)
            except OcrError as exc:
                await log_error(project_id, "sync_service", rel, str(exc))
                async with project_db(project_id) as db:
                    await db.execute("UPDATE files SET status = ? WHERE id = ?", ("ocr", file_id))
                continue
            except Exception as exc:
                await log_error(project_id, "sync_service", rel, str(exc))
                async with project_db(project_id) as db:
                    await db.execute("UPDATE files SET status = ? WHERE id = ?", ("error", file_id))
                continue
            pieces = chunk_text(text, path.suffix.lower())
            if not pieces:
                status = "empty"
                async with project_db(project_id) as db:
                    await db.execute("UPDATE files SET status = ? WHERE id = ?", (status, file_id))
                changed += 1
                continue
            async with project_db(project_id) as db:
                for ordinal, piece in enumerate(pieces):
                    await db.execute(
                        "INSERT INTO chunks(file_id, ordinal, text) VALUES (?, ?, ?)",
                        (file_id, ordinal, piece),
                    )
                await db.execute(
                    "UPDATE files SET status = ? WHERE id = ?",
                    ("ready", file_id),
                )
            changed += 1
    return changed


_pending: dict[str, asyncio.Task] = {}


def schedule_sync(project_id: str) -> None:
    existing = _pending.get(project_id)
    if existing:
        existing.cancel()

    async def run() -> None:
        try:
            await asyncio.sleep(2)
            await sync_project(project_id)
        except asyncio.CancelledError:
            return
        except Exception as exc:
            await log_error(project_id, "sync_service", "", str(exc))

    _pending[project_id] = asyncio.get_running_loop().create_task(run())


async def start_watcher() -> None:
    global _observer
    from watchdog.events import FileSystemEventHandler
    from watchdog.observers import Observer

    loop = asyncio.get_running_loop()

    class Handler(FileSystemEventHandler):
        def __init__(self, project_id: str):
            self.project_id = project_id

        def on_any_event(self, event):
            if event.is_directory:
                return
            loop.call_soon_threadsafe(schedule_sync, self.project_id)

    observer = Observer()
    async with registry() as db:
        rows = await (await db.execute("SELECT id, folder FROM projects")).fetchall()
    for row in rows:
        folder = Path(row["folder"])
        if folder.is_dir():
            observer.schedule(Handler(row["id"]), str(folder), recursive=True)
            for core in _core_dirs(folder):
                observer.schedule(Handler(row["id"]), str(core), recursive=True)
        if (await index_status(row["id"]))["index_state"] != "ready":
            schedule_sync(row["id"])
    observer.start()
    _observer = observer


def watch_folder(project_id: str, folder: str) -> None:
    if _observer is None or not Path(folder).is_dir():
        return
    from watchdog.events import FileSystemEventHandler

    loop = asyncio.get_running_loop()

    class Handler(FileSystemEventHandler):
        def on_any_event(self, event):
            if event.is_directory:
                return
            loop.call_soon_threadsafe(schedule_sync, project_id)

    _observer.schedule(Handler(), folder, recursive=True)
    for core in _core_dirs(Path(folder)):
        _observer.schedule(Handler(), str(core), recursive=True)


def stop_watcher() -> None:
    if _observer is not None:
        _observer.stop()
