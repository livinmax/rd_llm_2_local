"""Start jobless from the editor. llm-home.exe and run.py stay as they are.

The editor may point at any Python, including .venv. This script switches to
the portable runtime, keeps the console, and stays in the foreground so Stop
in the editor ends the app.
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


def _same_python(left: Path, right: Path) -> bool:
    try:
        return left.resolve() == right.resolve()
    except OSError:
        return False


def _prepare(root: Path, python: Path) -> None:
    python_dir = python.parent
    files = list(python_dir.glob("python*._pth"))
    if not files:
        print("В переносном Python нет файла ._pth.", file=sys.stderr)
        raise SystemExit(1)
    files[0].write_text(_PTH, encoding="ascii")
    os.environ["PATH"] = str(python_dir) + os.pathsep + os.environ.get("PATH", "")
    os.environ.pop("PYTHONHOME", None)
    os.environ["PYTHONNOUSERSITE"] = "1"
    os.environ["LLM_HOME_CONSOLE"] = "1"
    tcl = python_dir / "tcl" / "tcl8.6"
    tk = python_dir / "tcl" / "tk8.6"
    if tcl.is_dir():
        os.environ["TCL_LIBRARY"] = str(tcl)
    if tk.is_dir():
        os.environ["TK_LIBRARY"] = str(tk)
    os.chdir(root)
    root_text = str(root)
    if root_text not in sys.path:
        sys.path.insert(0, root_text)


def _port() -> str:
    return os.environ.get("LLM_HOME_PORT", "8765")


def _up() -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{_port()}/api/runtime", timeout=1) as response:
            return response.status == 200
    except Exception:
        return False


def _reexec(python: Path) -> None:
    script = str(Path(__file__).resolve())
    command = [str(python), script, *sys.argv[1:]]
    try:
        raise SystemExit(subprocess.call(command, cwd=str(_root())))
    except KeyboardInterrupt:
        raise SystemExit(130)


def main() -> None:
    root = _root()
    python = _runtime_python(root)
    if not _same_python(Path(sys.executable), python):
        _reexec(python)
        return
    _prepare(root, python)
    if _up():
        print("jobless уже запущен. Откройте окно через значок у часов.", file=sys.stderr)
        raise SystemExit(1)
    from app.main import main as start

    start()


if __name__ == "__main__":
    main()
