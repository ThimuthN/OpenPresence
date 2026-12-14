@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run Start OpenPresence.cmd once to set up the app.
  exit /b 1
)
echo Voice Design is an experimental English speech add-on for an NVIDIA GPU.
echo Requires Python 3.11 x64 and a CUDA 13.2 capable driver. Allow 16 GB free.
echo Downloads about 7 GB. The model stays on your PC.
set "OPENPRESENCE_QWEN_TTS_DIR=%CD%\build\voice-design"
set "OPENPRESENCE_QWEN_QUICK_START=1"
if exist "%OPENPRESENCE_QWEN_TTS_DIR%\verified.txt" goto run
echo Setup checks all model hashes. Repeat launches reuse verified NTFS weight file identities.
echo The GPU worker stays warm for up to 30 minutes of inactivity. Closing the app releases it.
choice /m "Set up the Voice Design environment on this drive"
if not "%errorlevel%"=="1" exit /b 0
if not exist "%OPENPRESENCE_QWEN_TTS_DIR%\temp" mkdir "%OPENPRESENCE_QWEN_TTS_DIR%\temp"
if errorlevel 1 goto failed
set "TEMP=%OPENPRESENCE_QWEN_TTS_DIR%\temp"
set "TMP=%TEMP%"
py -3.11 -m venv "%OPENPRESENCE_QWEN_TTS_DIR%\venv"
if errorlevel 1 goto failed
"%OPENPRESENCE_QWEN_TTS_DIR%\venv\Scripts\python.exe" -m pip --isolated install --no-cache-dir --no-deps --only-binary=:all: --require-hashes -r requirements-qwen-windows.txt
if errorlevel 1 goto failed
.venv\Scripts\python.exe -m scripts.stage_qwen "%OPENPRESENCE_QWEN_TTS_DIR%"
if errorlevel 1 goto failed
.venv\Scripts\python.exe -m scripts.check_voice_design "%OPENPRESENCE_QWEN_TTS_DIR%"
if errorlevel 1 goto failed
>"%OPENPRESENCE_QWEN_TTS_DIR%\verified.txt" echo 0.32
:run
set "OPENPRESENCE_QWEN_PRELOAD=1"
.venv\Scripts\python.exe run.py --browser
if errorlevel 1 goto failed
exit /b 0
:failed
echo Voice Design could not start. Review docs\VOICE_DESIGN.md or use Start OpenPresence.cmd.
pause
exit /b 1
