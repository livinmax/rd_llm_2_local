"""Start jobless from the portable runtime. llm-home.exe is left as it is.

Nothing is downloaded. Libraries already live in runtime\\python.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNTIME_DIR = ROOT / "runtime" / "python"
RUNTIME_PYTHON = RUNTIME_DIR / "python.exe"
_PTH = "python310.zip\r\n.\r\nLib\r\n..\\..\r\nLib\\site-packages\r\nimport site\r\n"
_MISSING = (
    "В папке нет переносного Python (runtime\\python).\n"
    "Копируйте всю папку проекта, не один скрипт. "
    "На новом компьютере ничего ставить и скачивать не нужно."
)


def _fail(message: str) -> None:
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, message, "jobless", 0x10)
    print(message, file=sys.stderr)
    raise SystemExit(1)


def _write_pth() -> None:
    files = list(RUNTIME_DIR.glob("python*._pth"))
    if not files:
        _fail("В переносном Python нет файла ._pth.")
    files[0].write_text(_PTH, encoding="ascii")


def _env() -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = str(RUNTIME_DIR) + os.pathsep + env.get("PATH", "")
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    tcl = RUNTIME_DIR / "tcl" / "tcl8.6"
    tk = RUNTIME_DIR / "tcl" / "tk8.6"
    if tcl.is_dir():
        env["TCL_LIBRARY"] = str(tcl)
    if tk.is_dir():
        env["TK_LIBRARY"] = str(tk)
    return env


def main() -> None:
    os.chdir(ROOT)
    if not RUNTIME_PYTHON.is_file():
        _fail(_MISSING)
    _write_pth()
    flags = 0
    if sys.platform == "win32":
        flags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
    subprocess.Popen(
        [str(RUNTIME_PYTHON), "-m", "app.main"],
        cwd=ROOT,
        env=_env(),
        creationflags=flags,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


if __name__ == "__main__":
    main()
