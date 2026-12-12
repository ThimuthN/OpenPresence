@echo off
setlocal
cd /d "%~dp0"
title OpenPresence
if not exist ".venv\Scripts\python.exe" (
  echo First launch: creating the local Python environment.
  where py >nul 2>nul
  if errorlevel 1 (
    where python >nul 2>nul
    if errorlevel 1 (
      echo Python 3.11 or 3.12 is required. Install from https://www.python.org/downloads/windows/ and retry.
      pause
      exit /b 1
    )
    python -m venv .venv
  ) else (
    py -3 -m venv .venv
  )
  if errorlevel 1 goto failed
)
if not exist ".venv\openpresence-core.ready" (
  echo First launch: downloading the core Python dependencies. Internet is required.
  .venv\Scripts\python.exe -m pip install -r requirements.txt
  if errorlevel 1 goto failed
  type nul > ".venv\openpresence-core.ready"
)
.venv\Scripts\python.exe run.py --native
if errorlevel 1 goto failed
exit /b 0
:failed
echo OpenPresence could not start. Review the error above, or see README.md.
pause
exit /b 1
