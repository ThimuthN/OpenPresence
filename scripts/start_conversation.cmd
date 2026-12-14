@echo off
setlocal
cd /d "%~dp0"
if not exist "OpenPresence\_internal\native\bin\op-text.exe" goto missing
if not exist "OpenPresence\_internal\starter\qwen.gguf" goto missing
set "OPENPRESENCE_KEEP_MODEL=gpu"
set "OPENPRESENCE_WARM_RECOGNITION=1"
set "OPENPRESENCE_QWEN_QUICK_START=1"
set "OPENPRESENCE_QWEN_PRELOAD="
set "OPENPRESENCE_QWEN_TTS_DIR="
start "" "%~dp0OpenPresence\OpenPresence.exe" --browser
exit /b 0
:missing
echo This launch mode requires the optional Windows text worker and bundled model.
pause
exit /b 1
