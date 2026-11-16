"""Start jobless. llm-home.exe is left as it is.

Uses the portable runtime when it is in the project folder.
If that folder was not copied, an already created .venv is used.
Nothing is downloaded.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

_PTH = "python310.zip\r\n.\r\nLib\r\n..\\..\r\nLib\\site-packages\r\nimport site\r\n"
_MISSING = (
    "Рядом со скриптом нет runtime\\python\\python.exe и нет готового .venv.\n"
    "Папка runtime в git не входит. Скопируйте её вместе с проектом.\n"
    "Пакеты заново не скачиваются."
)


def _fail(message: str) -> None:
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, message, "jobless", 0x10)
    print(message, file=sys.stderr)
    raise SystemExit(1)


def _dirs() -> list[Path]:
    seeds = [Path(__file__).resolve().parent, Path.cwd()]
    if sys.argv and sys.argv[0]:
        seeds.append(Path(sys.argv[0]).resolve().parent)
    found: list[Path] = []
    for seed in seeds:
        for directory in [seed, *list(seed.parents)[:4]]:
            if directory not in found:
                found.append(directory)
    return found


def _find() -> tuple[Path, Path, bool]:
    """Return project root, python executable, and whether it is the portable runtime."""
    for directory in _dirs():
        portable = directory / "runtime" / "python" / "python.exe"
        if portable.is_file() and (directory / "app" / "main.py").is_file():
            return directory, portable, True
    for directory in _dirs():
        venv = directory / ".venv" / "Scripts" / "python.exe"
        if venv.is_file() and (directory / "app" / "main.py").is_file():
            return directory, venv, False
    current = Path(sys.executable).resolve()
    for directory in _dirs():
        if not (directory / "app" / "main.py").is_file():
            continue
        try:
            current.relative_to(directory)
        except ValueError:
            continue
        return directory, current, "runtime" in current.parts
    _fail(_MISSING)


def _prepare_runtime(root: Path, python: Path) -> dict[str, str]:
    python_dir = python.parent
    files = list(python_dir.glob("python*._pth"))
    if not files:
        _fail("В переносном Python нет файла ._pth.")
    files[0].write_text(_PTH, encoding="ascii")
    env = os.environ.copy()
    env["PATH"] = str(python_dir) + os.pathsep + env.get("PATH", "")
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    tcl = python_dir / "tcl" / "tcl8.6"
    tk = python_dir / "tcl" / "tk8.6"
    if tcl.is_dir():
        env["TCL_LIBRARY"] = str(tcl)
    if tk.is_dir():
        env["TK_LIBRARY"] = str(tk)
    env["PYTHONNOUSERSITE"] = "1"
    return env


def _pythonw(python: Path) -> Path:
    windows = python.with_name("pythonw.exe")
    return windows if windows.is_file() else python


def _launch(python: Path, root: Path, env: dict[str, str], log_path: Path) -> subprocess.Popen:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log = log_path.open("w", encoding="utf-8")
    flags = 0
    if sys.platform == "win32":
        flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS | subprocess.CREATE_BREAKAWAY_FROM_JOB
    try:
        try:
            return subprocess.Popen(
                [str(python), "-m", "app.main"],
                cwd=root,
                env=env,
                creationflags=flags,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
            )
        except OSError:
            if sys.platform != "win32":
                raise
            return subprocess.Popen(
                [str(python), "-m", "app.main"],
                cwd=root,
                env=env,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
            )
    finally:
        log.close()


def _up(port: str) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/runtime", timeout=1) as response:
            return response.status == 200
    except Exception:
        return False


def main() -> None:
    root, python, portable = _find()
    os.chdir(root)
    env = _prepare_runtime(root, python) if portable else os.environ.copy()
    port = env.get("LLM_HOME_PORT", "8765")
    if _up(port):
        _fail("jobless уже запущен. Откройте окно через значок у часов.")
    log_path = root / "data" / "launch.log"
    process = _launch(_pythonw(python), root, env, log_path)
    for _ in range(40):
        if process.poll() is not None:
            text = log_path.read_text(encoding="utf-8", errors="replace").strip() if log_path.is_file() else ""
            _fail(text or "jobless закрылся сразу после запуска.")
        if _up(port):
            return
        time.sleep(0.25)
    _fail("Сервер jobless не поднялся. Подробности в data\\launch.log.")


if __name__ == "__main__":
    main()
