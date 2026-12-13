@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run Start OpenPresence.cmd first.
 pause
 exit /b 1
)
echo Models and optional meeting runtimes remain separate.
if exist "web\vendor\vrm.js" (
 .venv\Scripts\python.exe scripts\collect_avatar_notices.py
 if errorlevel 1 goto failed
) else (
 echo Building core-only. Run optional setup option 2 before building to include the full VRM renderer.
)
.venv\Scripts\python.exe -m pip install -r requirements-build.txt
if errorlevel 1 goto failed
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onedir --name OpenPresence --add-data "web;web" --collect-all webview --collect-submodules uvicorn --collect-submodules fastapi run.py
if errorlevel 1 goto failed
echo Portable folder: dist\OpenPresence. Double-click OpenPresence.exe inside it.
pause
exit /b 0
:failed
echo Build failed. See output above.
pause
exit /b 1
