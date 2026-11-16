"""Local agents: Outlook inbox, open Edge/Chrome pages, a screen shot, and a site."""

from __future__ import annotations

import asyncio
import ctypes
import json
import os
import re
import subprocess
from ctypes import wintypes
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from app.config import ROOT
from app.db.database import new_id, registry, utc_now

LOCAL_KINDS = {"outlook", "browser", "screenshot", "open_url", "web"}
_BUILTIN = (
    ("outlook_mail", "open mail", "outlook_mail_assistant_prompt.md"),
    ("browser_page", "open pages", "browser_page_assistant_prompt.md"),
    ("screen_shot", "take screenshot", "screen_shot_assistant_prompt.md"),
    ("open_site", "open site", "open_site_assistant_prompt.md"),
    ("web_search", "search the web", "web_search_assistant_prompt.md"),
)
_URL = re.compile(r"https?://[^\s)>\]]+", re.I)
_HOST = re.compile(r"\b(?:[a-z0-9-]+\.)+[a-z]{2,}\b", re.I)
_FILE_SUFFIX = {"pdf", "png", "txt", "md", "py", "json", "xml", "jpg", "jpeg", "gif", "zip", "docx", "xlsx"}


def _powershell(script: str, timeout: int) -> str:
    completed = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True,
        timeout=timeout,
    )
    text = completed.stdout.decode("utf-8", errors="replace").strip()
    if completed.returncode != 0:
        error = completed.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(error or "The local command failed.")
    return text


async def _project_folder(project_id: str) -> Path:
    async with registry() as db:
        row = await (
            await db.execute("SELECT folder FROM projects WHERE id = ?", (project_id,))
        ).fetchone()
    if row is None or not row["folder"]:
        raise RuntimeError("Project folder not found.")
    folder = Path(row["folder"])
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _mail_script() -> str:
    return r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$outlook = New-Object -ComObject Outlook.Application
$inbox = $outlook.GetNamespace('MAPI').GetDefaultFolder(6)
$items = $inbox.Items
$items.Sort('[ReceivedTime]', $true)
$rows = @()
$count = 0
foreach ($item in $items) {
  if ($item.Class -ne 43) { continue }
  $body = [string]$item.Body
  if ($body.Length -gt 800) { $body = $body.Substring(0, 800) }
  $rows += [ordered]@{
    sender = [string]$item.SenderName
    subject = [string]$item.Subject
    received = [string]$item.ReceivedTime
    body = $body
  }
  $count++
  if ($count -ge 12) { break }
}
$rows | ConvertTo-Json -Compress -Depth 3
"""


def _write_mail(folder: Path, rows: list[dict]) -> Path:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    target = folder / "agent-mail"
    target.mkdir(parents=True, exist_ok=True)
    path = target / f"inbox-{stamp}.md"
    lines = [f"# Mail {stamp}", ""]
    for row in rows:
        lines.extend(
            [
                f"## {row.get('subject') or 'no subject'}",
                f"From: {row.get('sender') or 'unknown'}",
                f"Date: {row.get('received') or ''}",
                "",
                (row.get("body") or "").strip(),
                "",
            ]
        )
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


async def read_outlook(project_id: str) -> str:
    raw = await asyncio.to_thread(_powershell, _mail_script(), 40)
    rows = json.loads(raw or "[]")
    if isinstance(rows, dict):
        rows = [rows]
    if not rows:
        return "The Outlook inbox has no messages."
    folder = await _project_folder(project_id)
    path = _write_mail(folder, rows)
    from app.services.sync_service import schedule_sync

    schedule_sync(project_id)
    lines = [f"Wrote {len(rows)} messages into project search: {path}", ""]
    for row in rows:
        preview = " ".join(str(row.get("body") or "").split())[:280]
        lines.append(
            f"- {row.get('received') or ''} | {row.get('sender') or ''} | {row.get('subject') or 'no subject'}"
        )
        if preview:
            lines.append(f"  {preview}")
    return "\n".join(lines)


def _browser_titles() -> list[dict]:
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowTextW.restype = ctypes.c_int
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.restype = wintypes.BOOL
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    kernel32.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE,
        wintypes.DWORD,
        wintypes.LPWSTR,
        ctypes.POINTER(wintypes.DWORD),
    ]
    kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
    found: list[dict] = []

    def process_name(pid: int) -> str:
        handle = kernel32.OpenProcess(0x1000, False, pid)
        if not handle:
            return ""
        buffer = ctypes.create_unicode_buffer(520)
        size = wintypes.DWORD(520)
        ok = kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size))
        kernel32.CloseHandle(handle)
        return Path(buffer.value).name.lower() if ok else ""

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd, _lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        title = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, title, length + 1)
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        name = process_name(pid.value)
        if name in {"msedge.exe", "chrome.exe"}:
            found.append(
                {
                    "app": "edge" if name == "msedge.exe" else "chrome",
                    "title": title.value,
                    "url": "",
                    "text": "",
                }
            )
        return True

    user32.EnumWindows(visit, 0)
    return found[:8]


def _page_script() -> str:
    return r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$root = [System.Windows.Automation.AutomationElement]::RootElement
$class = New-Object System.Windows.Automation.PropertyCondition(
  [System.Windows.Automation.AutomationElement]::ClassNameProperty, 'Chrome_WidgetWin_1')
$windows = $root.FindAll([System.Windows.Automation.TreeScope]::Children, $class)
$rows = @()
foreach ($window in $windows) {
  $proc = Get-Process -Id $window.Current.ProcessId -ErrorAction SilentlyContinue
  $name = [string]$proc.ProcessName
  if ($name -notin @('msedge', 'chrome')) { continue }
  $url = ''
  $text = ''
  $id = New-Object System.Windows.Automation.PropertyCondition(
    [System.Windows.Automation.AutomationElement]::AutomationIdProperty, 'addressEditBox')
  $box = $window.FindFirst([System.Windows.Automation.TreeScope]::Descendants, $id)
  if ($box) { $url = [string]$box.GetCurrentPropertyValue([System.Windows.Automation.ValuePattern]::ValueProperty) }
  $docType = New-Object System.Windows.Automation.PropertyCondition(
    [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
    [System.Windows.Automation.ControlType]::Document)
  $doc = $window.FindFirst([System.Windows.Automation.TreeScope]::Descendants, $docType)
  if ($doc) {
    $pattern = $null
    if ($doc.TryGetCurrentPattern([System.Windows.Automation.TextPattern]::Pattern, [ref]$pattern)) {
      $text = [string]$pattern.DocumentRange.GetText(2500)
    }
  }
  $rows += [ordered]@{
    app = $(if ($name -eq 'msedge') { 'edge' } else { 'chrome' })
    title = [string]$window.Current.Name
    url = $url
    text = $text
  }
  if ($rows.Count -ge 4) { break }
}
$rows | ConvertTo-Json -Compress -Depth 3
"""


def _merge_pages(titles: list[dict], extra: list[dict]) -> list[dict]:
    if not extra:
        return titles
    used = set()
    merged = []
    for page in extra:
        merged.append(page)
        used.add((page.get("app"), page.get("title")))
    for page in titles:
        if (page.get("app"), page.get("title")) not in used:
            merged.append(page)
    return merged[:8]


async def read_browser() -> str:
    titles = await asyncio.to_thread(_browser_titles)
    extra: list[dict] = []
    try:
        raw = await asyncio.to_thread(_powershell, _page_script(), 18)
        parsed = json.loads(raw or "[]")
        extra = [parsed] if isinstance(parsed, dict) else list(parsed or [])
    except (subprocess.TimeoutExpired, OSError, json.JSONDecodeError, RuntimeError):
        extra = []
    pages = _merge_pages(titles, extra)
    if not pages:
        return "No open Edge or Chrome windows were found."
    lines = []
    for page in pages:
        lines.append(f"{page.get('app')}: {page.get('title') or 'no title'}")
        if page.get("url"):
            lines.append(str(page["url"]))
        text = " ".join(str(page.get("text") or "").split())[:1200]
        if text:
            lines.append(text)
        lines.append("")
    return "\n".join(lines).strip()


def _desktop() -> Path:
    import ctypes
    from ctypes import wintypes

    class GUID(ctypes.Structure):
        _fields_ = [
            ("Data1", wintypes.DWORD),
            ("Data2", wintypes.WORD),
            ("Data3", wintypes.WORD),
            ("Data4", wintypes.BYTE * 8),
        ]

    folder_id = GUID(
        0xB4BFCC3A,
        0xDB2C,
        0x424C,
        (wintypes.BYTE * 8)(0xB0, 0x29, 0x7F, 0xE9, 0x9A, 0x87, 0xC6, 0x41),
    )
    shell32 = ctypes.windll.shell32
    ole32 = ctypes.windll.ole32
    shell32.SHGetKnownFolderPath.argtypes = [
        ctypes.POINTER(GUID),
        wintypes.DWORD,
        wintypes.HANDLE,
        ctypes.POINTER(ctypes.c_wchar_p),
    ]
    shell32.SHGetKnownFolderPath.restype = ctypes.HRESULT
    ole32.CoTaskMemFree.argtypes = [ctypes.c_wchar_p]
    found = ctypes.c_wchar_p()
    if shell32.SHGetKnownFolderPath(ctypes.byref(folder_id), 0, None, ctypes.byref(found)) == 0 and found.value:
        path = Path(found.value)
        ole32.CoTaskMemFree(found)
        return path
    return Path.home() / "Desktop"


def _capture() -> Path:
    from PIL import ImageGrab

    try:
        image = ImageGrab.grab(all_screens=True)
    except TypeError:
        image = ImageGrab.grab()
    target = _desktop()
    target.mkdir(parents=True, exist_ok=True)
    path = target / f"shot-{datetime.now().strftime('%Y%m%d-%H%M%S')}.png"
    image.save(path, format="PNG")
    return path


async def take_screenshot(project_id: str) -> str:
    del project_id
    path = await asyncio.to_thread(_capture)
    return f"Screenshot saved to the desktop: {path}"


def site_url(question: str, agent_url: str = "") -> str:
    """Address from the question, otherwise the address written in the agent file."""
    match = _URL.search(question or "")
    if match:
        return _http_url(match.group(0).rstrip(".,;"))
    for host in _HOST.findall(question or ""):
        if host.rsplit(".", 1)[-1].lower() in _FILE_SUFFIX:
            continue
        return _http_url("https://" + host)
    if agent_url:
        return _http_url(agent_url)
    raise RuntimeError("The question has no site address. Write one, for example https://www.youtube.com")


def _http_url(value: str) -> str:
    parsed = urlparse(value.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise RuntimeError("An http or https address is required.")
    return value.strip()


def _launch(url: str) -> None:
    os.startfile(url)


async def open_site(question: str, agent_url: str = "") -> str:
    url = site_url(question, agent_url)
    await asyncio.to_thread(_launch, url)
    return f"Opened in the browser: {url}"


async def ensure_local_agents() -> None:
    folder = ROOT / "agents"
    async with registry() as db:
        projects = await (await db.execute("SELECT id FROM projects")).fetchall()
        for name, role, filename in _BUILTIN:
            path = str(folder / filename)
            known = await (
                await db.execute("SELECT id, name, role FROM agents WHERE file_path = ?", (path,))
            ).fetchone()
            if known:
                if known["name"] != name or known["role"] != role:
                    await db.execute(
                        "UPDATE agents SET name = ?, role = ?, updated_at = ? WHERE id = ?",
                        (name, role, utc_now(), known["id"]),
                    )
                continue
            agent_id = new_id()
            now = utc_now()
            await db.execute(
                """INSERT INTO agents(id, name, role, file_path, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (agent_id, name, role, path, now, now),
            )
            for project in projects:
                await db.execute(
                    "INSERT OR IGNORE INTO project_agents(project_id, agent_id) VALUES (?, ?)",
                    (project["id"], agent_id),
                )
