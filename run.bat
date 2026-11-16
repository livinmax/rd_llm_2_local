@echo off
cd /d "%~dp0"
if not exist "runtime\python\python.exe" (
  echo В папке нет переносного Python ^(runtime\python^).
  echo Копируйте всю папку проекта. Ничего скачивать не нужно.
  exit /b 1
)
set "PATH=%~dp0runtime\python;%PATH%"
set "PYTHONPATH="
set "PYTHONHOME="
set "TCL_LIBRARY=%~dp0runtime\python\tcl\tcl8.6"
set "TK_LIBRARY=%~dp0runtime\python\tcl\tk8.6"
powershell -NoProfile -WindowStyle Hidden -Command "Start-Process -FilePath '%~dp0runtime\python\python.exe' -ArgumentList '-m','app.main' -WorkingDirectory '%CD%' -WindowStyle Hidden"
