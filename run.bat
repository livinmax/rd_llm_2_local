@echo off
cd /d "%~dp0"
set "PY=%~dp0runtime\python\python.exe"
set "PORTABLE=1"
if exist "%PY%" goto run
set "PY=%~dp0.venv\Scripts\python.exe"
set "PORTABLE="
if exist "%PY%" goto run
echo Neither runtime\python\python.exe nor a ready .venv was found.
echo The runtime folder is not in git. Create a .venv and install requirements.txt.
exit /b 1
:run
if defined PORTABLE (
  set "PATH=%~dp0runtime\python;%PATH%"
  set "PYTHONPATH="
  set "PYTHONHOME="
  set "PYTHONNOUSERSITE=1"
  set "TCL_LIBRARY=%~dp0runtime\python\tcl\tcl8.6"
  set "TK_LIBRARY=%~dp0runtime\python\tcl\tk8.6"
)
powershell -NoProfile -WindowStyle Hidden -Command "Start-Process -FilePath '%PY%' -ArgumentList '-m','app.main' -WorkingDirectory '%CD%' -WindowStyle Hidden"
