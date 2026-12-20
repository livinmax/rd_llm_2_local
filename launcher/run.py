"""Start jobless from the editor. llm-home.exe and run.py stay as they are.

The editor may point at any Python, including .venv. This script writes the
portable ._pth first, then starts a new runtime process so site-packages,
including uvicorn, is visible. The console stays attached.
"""

from __future__ import annotations

import os
import subprocess
import sys
import urllib.request
from pathlib import Path

_PTH = "python310.zip\r\n.\r\nLib\r\n..\\..\r\nLib\\site-packages\r\nimport site\r\n"
_MISSING = (
    "Рядом нет runtime\\python\\python.exe.\n"
    "Папка runtime в git не входит. Скопируйте её вместе с проектом.\n"
    "Пакеты заново не скачиваются."
)


def _root() -> Path:
    here = Path(__file__).resolve().parent
    for directory in (here, here.parent, Path.cwd(), *here.parents):
        if (directory / "app" / "main.py").is_file():
            return directory
    print("Не найден каталог проекта с app\\main.py.", file=sys.stderr)
    raise SystemExit(1)


def _runtime_python(root: Path) -> Path:
    python = root / "runtime" / "python" / "python.exe"
    if python.is_file():
        return python
    print(_MISSING, file=sys.stderr)
    raise SystemExit(1)


def _write_pth(python: Path) -> None:
    files = list(python.parent.glob("python*._pth"))
    if not files:
        print("В переносном Python нет файла ._pth.", file=sys.stderr)
        raise SystemExit(1)
    files[0].write_text(_PTH, encoding="ascii")


def _env(python: Path) -> dict[str, str]:
    python_dir = python.parent
    env = os.environ.copy()
    env["PATH"] = str(python_dir) + os.pathsep + env.get("PATH", "")
    env.pop("PYTHONHOME", None)
    env["PYTHONNOUSERSITE"] = "1"
    env["LLM_HOME_CONSOLE"] = "1"
    tcl = python_dir / "tcl" / "tcl8.6"
    tk = python_dir / "tcl" / "tk8.6"
    if tcl.is_dir():
        env["TCL_LIBRARY"] = str(tcl)
    if tk.is_dir():
        env["TK_LIBRARY"] = str(tk)
    return env


def _port() -> str:
    return os.environ.get("LLM_HOME_PORT", "8765")


def _up() -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{_port()}/api/runtime", timeout=1) as response:
            return response.status == 200
    except Exception:
        return False


def _has_uvicorn(python: Path, root: Path, env: dict[str, str]) -> bool:
    probe = subprocess.run(
        [str(python), "-c", "import uvicorn"],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
    )
    return probe.returncode == 0


def main() -> None:
    root = _root()
    python = _runtime_python(root)
    _write_pth(python)
    env = _env(python)
    os.chdir(root)
    if _up():
        print("jobless уже запущен. Откройте окно через значок у часов.", file=sys.stderr)
        raise SystemExit(1)
    if not _has_uvicorn(python, root, env):
        print(
            "Переносной Python не видит uvicorn.\n"
            f"Интерпретатор: {python}\n"
            "Пакет должен лежать в runtime\\python\\Lib\\site-packages.",
            file=sys.stderr,
        )
        raise SystemExit(1)
    try:
        raise SystemExit(subprocess.call([str(python), "-m", "app.main"], cwd=root, env=env))
    except KeyboardInterrupt:
        raise SystemExit(130)


if __name__ == "__main__":
    main()
