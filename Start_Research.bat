@echo off
cd /d "%~dp0platform2"
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv || goto failed
)
if not exist ".venv\installed" (
  .venv\Scripts\python.exe -m pip install -r requirements.txt || goto failed
  echo ok>.venv\installed
)
.venv\Scripts\python.exe app.py
:failed
pause
