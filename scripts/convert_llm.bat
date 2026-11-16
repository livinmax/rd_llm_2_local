@echo off
cd /d "%~dp0.."
py -3.10 -c "import encodings" 1>nul 2>nul
if errorlevel 1 (
  echo Нужен Python 3.10 только чтобы проверить файл. Само приложение запускается через llm-home.exe.
  exit /b 1
)
py -3.10 scripts\convert_llm.py
