@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run Start OpenPresence.cmd first.
 pause
 exit /b 1
)
echo Builds the core Windows executable. Models and optional meeting/VRM features remain separate.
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
