"""Start jobless. llm-home.exe is left as it is.

Uses the portable runtime when it is in the project folder.
If that folder was not copied, an already created .venv is used.
The editor interpreter is used only when it can import the app packages.
Nothing is downloaded.

A normal start hides the console. A start from the editor keeps this
process in the foreground so the traceback stays in the editor.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

_PTH = "python310.zip\r\n.\r\nLib\r\n..\\..\r\nLib\\site-packages\r\nimport site\r\n"
_PROBE = "import uvicorn, fastapi, aiosqlite, PIL"
_MISSING = (
    "Ни один Python не видит пакеты приложения, включая uvicorn.\n"
    "Пакет в системном Python редактора сюда не подходит: нужен runtime\\python\n"
    "из полной копии проекта или .venv, куда уже поставлены зависимости.\n"
    "Папка runtime в git не входит. Пакеты заново не скачиваются."
)


def _fail(message: str) -> None:
    if sys.platform == "win32" and not _from_editor():
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, message, "jobless", 0x10)
    print(message, file=sys.stderr)
    raise SystemExit(1)


def _from_editor() -> bool:
    if any("debugpy" in str(arg) for arg in sys.argv):
        return True
    if os.environ.get("VSCODE_PID") or os.environ.get("PYCHARM_HOSTED") == "1":
        return True
    return os.environ.get("TERM_PROGRAM") == "vscode"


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


def _root() -> Path:
    for directory in _dirs():
        if (directory / "app" / "main.py").is_file():
            return directory
    _fail("Не найден каталог проекта с app\\main.py.")
    raise AssertionError


def _prepare_runtime(python: Path) -> dict[str, str]:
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


def _plain_env() -> dict[str, str]:
    env = os.environ.copy()
    env.pop("PYTHONHOME", None)
    return env


def _can_run(python: Path, root: Path, env: dict[str, str]) -> bool:
    probe = subprocess.run(
        [str(python), "-c", _PROBE],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
    )
    return probe.returncode == 0


def _candidates(root: Path) -> list[tuple[Path, bool]]:
    found: list[tuple[Path, bool]] = []
    portable = root / "runtime" / "python" / "python.exe"
    if portable.is_file():
        found.append((portable, True))
    venv = root / ".venv" / "Scripts" / "python.exe"
    if venv.is_file():
        found.append((venv, False))
    current = Path(sys.executable)
    if current.is_file() and all(current.resolve() != item.resolve() for item, _ in found):
        found.append((current, "runtime" in current.resolve().parts))
    return found


def _find() -> tuple[Path, Path, bool, dict[str, str]]:
    """Return project root, python executable, portable flag, and environment."""
    root = _root()
    checked: list[str] = []
    for python, portable in _candidates(root):
        env = _prepare_runtime(python) if portable else _plain_env()
        checked.append(str(python))
        if _can_run(python, root, env):
            return root, python, portable, env
    editor = Path(sys.executable)
    detail = "Проверены:\n" + "\n".join(checked)
    if editor.is_file():
        detail += f"\nРедактор запустил: {editor}"
    _fail(_MISSING + "\n" + detail)
    raise AssertionError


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


def _run_editor(python: Path, root: Path, env: dict[str, str]) -> None:
    env = env.copy()
    env["LLM_HOME_CONSOLE"] = "1"
    print(f"jobless: {python}", flush=True)
    try:
        raise SystemExit(subprocess.call([str(python), "-m", "app.main"], cwd=root, env=env))
    except KeyboardInterrupt:
        raise SystemExit(130)


def main() -> None:
    root, python, portable, env = _find()
    os.chdir(root)
    port = env.get("LLM_HOME_PORT", "8765")
    if _up(port):
        _fail("jobless уже запущен. Откройте окно через значок у часов.")
    if _from_editor():
        _run_editor(python, root, env)
        return
    log_path = root / "data" / "launch.log"
    process = _launch(_pythonw(python) if portable else python, root, env, log_path)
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
