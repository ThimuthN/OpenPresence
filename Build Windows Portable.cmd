@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run Start OpenPresence.cmd first.
 pause
 exit /b 1
)
set "STARTER_BUNDLE="
set "STUDIO_BUNDLE="
set "VARIANT="
if /i "%~1"=="starter" set "VARIANT=0.6b"
if /i "%~1"=="studio" set "VARIANT=4b"
if defined VARIANT (
 .venv\Scripts\python.exe scripts\pack_starter.py --archive "build\vulkan.zip" --model "build\qwen.gguf" --variant %VARIANT% --output "build\starter"
 if errorlevel 1 goto failed
 set STARTER_BUNDLE=--add-data "build/starter;starter"
) else (
 echo Models and optional meeting runtimes remain separate.
)
if exist "web\vendor\vrm.js" (
 .venv\Scripts\python.exe scripts\collect_avatar_notices.py
 if errorlevel 1 goto failed
) else (
 echo Building core-only. Run optional setup option 2 before building to include the full VRM renderer.
)
.venv\Scripts\python.exe -m pip install -r requirements-build.txt
if errorlevel 1 goto failed
if /i "%~1"=="studio" (
 .venv\Scripts\python.exe -m pip install -r requirements-studio.txt
 if errorlevel 1 goto failed
 .venv\Scripts\python.exe scripts\stage_voice.py
 if errorlevel 1 goto failed
 set STUDIO_BUNDLE=--collect-binaries onnxruntime --add-data "build/studio_voice;studio_voice"
 if /i "%~2"=="kitten" (
  .venv\Scripts\python.exe scripts\stage_kitten.py build\kitten_voice
  if errorlevel 1 goto failed
  set STUDIO_BUNDLE=--collect-binaries onnxruntime --add-data "build/studio_voice;studio_voice" --add-data "build/kitten_voice;kitten_voice"
 )
)
set "SAPI_BUNDLE="
call scripts\build_sapi.cmd
if errorlevel 1 (
 echo Native timing helper not built. System speech fallback remains available.
) else (
 set SAPI_BUNDLE=--add-binary "native/bin/op-sapi.exe;native/bin"
)
.venv\Scripts\python.exe scripts\collect_desktop_sources.py
if errorlevel 1 goto failed
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onedir --noconsole --name OpenPresence --add-data "web;web" --add-data "openpresence/qwen_worker.py;openpresence" --add-data "LICENSE;." --add-data "THIRD_PARTY_NOTICES.md;." %SAPI_BUNDLE% %STARTER_BUNDLE% %STUDIO_BUNDLE% --exclude-module pystray --add-data "build/desktop/pystray;pystray" --add-data "build/desktop/THIRD_PARTY_DESKTOP.txt;." --hidden-import six --collect-all webview --collect-submodules uvicorn --collect-submodules fastapi run.py
if errorlevel 1 goto failed
echo Portable folder: dist\OpenPresence. Double-click OpenPresence.exe inside it.
pause
exit /b 0
:failed
echo Build failed. See output above.
pause
exit /b 1
