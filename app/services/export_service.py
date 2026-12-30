"""Save a chat as txt, docx, or pdf."""

from __future__ import annotations

from pathlib import Path

from app.db.database import project_db


async def message_rows(project_id: str, chat_id: str) -> tuple[str, list]:
    async with project_db(project_id) as db:
        chat = await (await db.execute("SELECT name FROM chats WHERE id = ?", (chat_id,))).fetchone()
        if chat is None:
            raise FileNotFoundError("Chat not found.")
        rows = await (
            await db.execute(
                "SELECT role, content FROM messages WHERE chat_id = ? ORDER BY created_at",
                (chat_id,),
            )
        ).fetchall()
    return chat["name"], rows


def _plain(name: str, rows: list) -> str:
    lines = [name, ""]
    for row in rows:
        speaker = "You" if row["role"] == "user" else "Assistant"
        lines.append(f"{speaker}\n{row['content']}\n")
    return "\n".join(lines)


def to_txt(name: str, rows: list, dest: Path) -> None:
    dest.write_text(_plain(name, rows), encoding="utf-8")


def to_docx(name: str, rows: list, dest: Path) -> None:
    from docx import Document

    document = Document()
    document.add_heading(name, level=1)
    for row in rows:
        speaker = "You" if row["role"] == "user" else "Assistant"
        document.add_paragraph(speaker, style="Heading 2")
        document.add_paragraph(row["content"])
    document.save(dest)


def to_pdf(name: str, rows: list, dest: Path) -> None:
    from fpdf import FPDF

    pdf = FPDF()
    pdf.add_font("Arial", "", r"C:\Windows\Fonts\arial.ttf")
    pdf.set_font("Arial", size=12)
    pdf.add_page()
    pdf.multi_cell(0, 8, _plain(name, rows))
    pdf.output(str(dest))
