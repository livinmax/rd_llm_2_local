"""Start jobless. llm-home.exe is left as it is.

Portable runtime is used when runtime\\python\\python.exe exists.
Otherwise the local .venv is created and used.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNTIME_PYTHON = ROOT / "runtime" / "python" / "python.exe"
VENV_PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"
_PTH = "python310.zip\r\n.\r\nLib\r\n..\\..\r\nLib\\site-packages\r\nimport site\r\n"


def _fail(message: str) -> None:
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, message, "jobless", 0x10)
    print(message, file=sys.stderr)
    raise SystemExit(1)


def _write_pth(python_dir: Path) -> None:
    files = list(python_dir.glob("python*._pth"))
    if not files:
        _fail("В переносном Python нет файла ._pth.")
    files[0].write_text(_PTH, encoding="ascii")


def _runtime_env(python_dir: Path) -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = str(python_dir) + os.pathsep + env.get("PATH", "")
    tcl = python_dir / "tcl" / "tcl8.6"
    tk = python_dir / "tcl" / "tk8.6"
    if tcl.is_dir():
        env["TCL_LIBRARY"] = str(tcl)
    if tk.is_dir():
        env["TK_LIBRARY"] = str(tk)
    return env


def _venv_python() -> Path:
    if VENV_PYTHON.is_file():
        return VENV_PYTHON
    subprocess.check_call([sys.executable, "-m", "venv", str(ROOT / ".venv")])
    subprocess.check_call([str(VENV_PYTHON), "-m", "pip", "install", "--upgrade", "pip"])
    subprocess.check_call([str(VENV_PYTHON), "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")])
    return VENV_PYTHON


def _start(python: Path, env: dict[str, str]) -> None:
    flags = 0
    if sys.platform == "win32":
        flags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
    subprocess.Popen(
        [str(python), "-m", "app.main"],
        cwd=ROOT,
        env=env,
        creationflags=flags,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def main() -> None:
    os.chdir(ROOT)
    if RUNTIME_PYTHON.is_file():
        python_dir = RUNTIME_PYTHON.parent
        _write_pth(python_dir)
        _start(RUNTIME_PYTHON, _runtime_env(python_dir))
        return
    try:
        _start(_venv_python(), os.environ.copy())
    except Exception as exc:
        _fail(str(exc))


if __name__ == "__main__":
    main()
