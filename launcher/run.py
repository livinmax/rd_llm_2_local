"""Start jobless from the editor. llm-home.exe and run.py stay as they are.

The editor may point at any Python, including .venv. This script writes the
portable ._pth first, then starts a new process that can import uvicorn.
The console stays attached.
"""

from __future__ import annotations

import os
import subprocess
import sys
import urllib.request
from pathlib import Path

_PTH = "python310.zip\r\n.\r\nLib\r\n..\\..\r\nLib\\site-packages\r\nimport site\r\n"
_PROBE = "import uvicorn, fastapi, aiosqlite, PIL"
_MISSING = (
    "Ни один Python не видит пакеты приложения, включая uvicorn.\n"
    "Системный Python редактора подходит только если в нём уже стоят зависимости.\n"
    "Иначе нужна папка runtime\\python из полной копии проекта.\n"
    "Пакеты заново не скачиваются."
)


def _root() -> Path:
    here = Path(__file__).resolve().parent
    for directory in (here, here.parent, Path.cwd(), *here.parents):
        if (directory / "app" / "main.py").is_file():
            return directory
    print("Не найден каталог проекта с app\\main.py.", file=sys.stderr)
    raise SystemExit(1)


def _write_pth(python: Path) -> None:
    files = list(python.parent.glob("python*._pth"))
    if not files:
        return
    files[0].write_text(_PTH, encoding="ascii")


def _runtime_env(python: Path) -> dict[str, str]:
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


def _plain_env() -> dict[str, str]:
    env = os.environ.copy()
    env.pop("PYTHONHOME", None)
    env["LLM_HOME_CONSOLE"] = "1"
    return env


def _port() -> str:
    return os.environ.get("LLM_HOME_PORT", "8765")


def _up() -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{_port()}/api/runtime", timeout=1) as response:
            return response.status == 200
    except Exception:
        return False


def _can_run(python: Path, root: Path, env: dict[str, str]) -> bool:
    probe = subprocess.run(
        [str(python), "-c", _PROBE],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
    )
    return probe.returncode == 0


def _choose(root: Path) -> tuple[Path, dict[str, str]]:
    checked: list[str] = []
    portable = root / "runtime" / "python" / "python.exe"
    if portable.is_file():
        _write_pth(portable)
        env = _runtime_env(portable)
        checked.append(str(portable))
        if _can_run(portable, root, env):
            return portable, env
    venv = root / ".venv" / "Scripts" / "python.exe"
    if venv.is_file():
        env = _plain_env()
        checked.append(str(venv))
        if _can_run(venv, root, env):
            return venv, env
    current = Path(sys.executable)
    env = _plain_env()
    checked.append(str(current))
    if current.is_file() and _can_run(current, root, env):
        return current, env
    print(_MISSING, file=sys.stderr)
    print("Проверены:", file=sys.stderr)
    for item in checked:
        print(item, file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    root = _root()
    os.chdir(root)
    if _up():
        print("jobless уже запущен. Откройте окно через значок у часов.", file=sys.stderr)
        raise SystemExit(1)
    python, env = _choose(root)
    print(f"jobless: {python}", flush=True)
    try:
        raise SystemExit(subprocess.call([str(python), "-m", "app.main"], cwd=root, env=env))
    except KeyboardInterrupt:
        raise SystemExit(130)


if __name__ == "__main__":
    main()
