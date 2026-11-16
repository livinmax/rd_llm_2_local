"""FastAPI on localhost, tray icon, and the chat window."""

from __future__ import annotations

import asyncio
import os
import site
import sys
import threading
import time
import urllib.request
from contextlib import asynccontextmanager
from pathlib import Path


def _add_portable_site() -> None:
    """Embeddable Python hides site-packages until ._pth is rewritten and the process starts again."""
    exe_dir = Path(sys.executable).resolve().parent
    site_packages = exe_dir / "Lib" / "site-packages"
    if site_packages.is_dir():
        site.addsitedir(str(site_packages))
    root = str(Path(__file__).resolve().parents[1])
    if root not in sys.path:
        sys.path.insert(0, root)


_add_portable_site()

try:
    import uvicorn
except ModuleNotFoundError:
    print(f"uvicorn is missing in {sys.executable}", file=sys.stderr)
    print("\n".join(sys.path), file=sys.stderr)
    raise
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageDraw

from app.api import router
from app.config import HOST, PORT, UI_DIR
from app.db.database import init_registry
from app.services.agent_service import dedupe_catalog_agents, migrate_legacy_agents, mirror_linked_agents
from app.services.log_service import purge_old_logs
from app.services.sync_service import start_watcher, stop_watcher

_window = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_registry()
    await migrate_legacy_agents()
    from app.services.local_agents import ensure_local_agents

    await ensure_local_agents()
    await dedupe_catalog_agents()
    await mirror_linked_agents()
    await purge_old_logs()
    await start_watcher()
    task = asyncio.create_task(_retention())
    yield
    task.cancel()
    stop_watcher()


async def _retention() -> None:
    while True:
        await asyncio.sleep(12 * 60 * 60)
        await purge_old_logs()


app = FastAPI(title="llm-home", lifespan=lifespan)
app.include_router(router)
app.mount("/static", StaticFiles(directory=UI_DIR), name="static")


def _icon() -> Image.Image:
    image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((4, 4, 60, 60), fill=(20, 101, 108, 255))
    draw.ellipse((16, 16, 48, 48), fill=(231, 246, 244, 255))
    draw.ellipse((26, 26, 38, 38), fill=(15, 124, 132, 255))
    return image


class WindowApi:
    def minimize(self) -> None:
        if _window is not None:
            _window.hide()

    def hide_window(self) -> None:
        if _window is not None:
            _window.hide()

    def quit_app(self) -> None:
        if _window is not None:
            _window.destroy()

    def open_url(self, url: str) -> bool:
        from urllib.parse import urlparse

        parsed = urlparse(str(url or "").strip())
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            return False
        target = parsed.geturl()
        if os.name == "nt":
            os.startfile(target)  # noqa: S606
            return True
        import webbrowser

        return webbrowser.open(target)

    def copy_text(self, text: str) -> bool:
        import ctypes

        if os.name != "nt":
            return False
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        kernel32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
        kernel32.GlobalAlloc.restype = ctypes.c_void_p
        kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
        kernel32.GlobalLock.restype = ctypes.c_void_p
        kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
        kernel32.GlobalFree.argtypes = [ctypes.c_void_p]
        user32.OpenClipboard.argtypes = [ctypes.c_void_p]
        user32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
        user32.SetClipboardData.restype = ctypes.c_void_p
        if not user32.OpenClipboard(None):
            return False
        try:
            user32.EmptyClipboard()
            data = str(text).encode("utf-16-le") + b"\0\0"
            handle = kernel32.GlobalAlloc(0x0002, len(data))
            if not handle:
                return False
            locked = kernel32.GlobalLock(handle)
            ctypes.memmove(locked, data, len(data))
            kernel32.GlobalUnlock(handle)
            if not user32.SetClipboardData(13, handle):
                kernel32.GlobalFree(handle)
                return False
            return True
        finally:
            user32.CloseClipboard()

    def save_dialog(self, filename: str, fmt: str) -> str:
        if _window is None:
            return ""
        from webview import FileDialog

        kinds = {
            "pdf": ("PDF (*.pdf)",),
            "docx": ("Word (*.docx)",),
            "txt": ("Text (*.txt)",),
        }
        chosen = _window.create_file_dialog(
            FileDialog.SAVE,
            save_filename=filename,
            file_types=kinds.get(fmt, ("Text (*.txt)",)),
        )
        if not chosen:
            return ""
        return chosen[0]


def _detach_console() -> None:
    if os.environ.get("LLM_HOME_CONSOLE") == "1" or os.name != "nt":
        return
    import ctypes

    kernel = ctypes.windll.kernel32
    if kernel.GetConsoleWindow():
        kernel.FreeConsole()
    if sys.stdout is None or sys.stderr is None:
        sink = open(os.devnull, "w", encoding="utf-8")
        if sys.stdout is None:
            sys.stdout = sink
        if sys.stderr is None:
            sys.stderr = sink


def _serve() -> None:
    uvicorn.run(app, host=HOST, port=PORT, log_level="warning", access_log=False)


def _wait_until_up() -> None:
    url = f"http://{HOST}:{PORT}/api/runtime"
    for _ in range(50):
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except Exception:
            time.sleep(0.2)
    raise RuntimeError("The server did not start.")


def _tray(show) -> None:
    import pystray

    def open_window(icon, item):
        show()

    def quit_app(icon, item):
        icon.stop()
        if _window is not None:
            _window.destroy()

    icon = pystray.Icon(
        "llm-home",
        _icon(),
        "jobless",
        menu=pystray.Menu(
            pystray.MenuItem("Open", open_window, default=True),
            pystray.MenuItem("Quit", quit_app),
        ),
    )
    icon.run()


def main() -> None:
    global _window
    _detach_console()
    threading.Thread(target=_serve, name="api", daemon=True).start()
    _wait_until_up()
    if os.environ.get("LLM_HOME_HEADLESS") == "1":
        threading.Event().wait()
        return

    import webview

    def show() -> None:
        if _window is not None:
            _window.show()

    threading.Thread(target=_tray, args=(show,), name="tray", daemon=True).start()
    _window = webview.create_window(
        "jobless",
        f"http://{HOST}:{PORT}",
        js_api=WindowApi(),
        width=1100,
        height=760,
        min_size=(720, 520),
        hidden=False,
        background_color="#e7f6f4",
    )
    webview.start()


if __name__ == "__main__":
    main()
