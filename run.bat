@echo off
cd /d "%~dp0"
if exist "runtime\python\python.exe" (
  set "PATH=%~dp0runtime\python;%PATH%"
  set "TCL_LIBRARY=%~dp0runtime\python\tcl\tcl8.6"
  set "TK_LIBRARY=%~dp0runtime\python\tcl\tk8.6"
  powershell -NoProfile -WindowStyle Hidden -Command "Start-Process -FilePath '%~dp0runtime\python\python.exe' -ArgumentList '-m','app.main' -WorkingDirectory '%CD%' -WindowStyle Hidden"
  exit /b
)
py -3 -c "import encodings" 1>nul 2>nul
if errorlevel 1 (
  set "PY=py -3.10"
) else (
  set "PY=py -3"
)
if not exist ".venv\Scripts\python.exe" (
  %PY% -m venv .venv
  if errorlevel 1 exit /b 1
  call ".venv\Scripts\python.exe" -m pip install --upgrade pip
  call ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)
powershell -NoProfile -WindowStyle Hidden -Command "Start-Process -FilePath '%CD%\.venv\Scripts\python.exe' -ArgumentList '-m','app.main' -WorkingDirectory '%CD%' -WindowStyle Hidden"
