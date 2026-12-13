@echo off
setlocal
cd /d "%~dp0"
title OpenPresence optional setup
if not exist ".venv\Scripts\python.exe" (
  echo Run Start OpenPresence.cmd first.
  pause
  exit /b 1
)
echo 1. Local microphone transcription (downloads model on first use)
echo 2. 3D VRM avatars (requires Node.js and npm)
echo 3. Optional meeting SDK client (built-in HTTP client is included)
echo 4. Pull local Ollama model (requires Ollama installed and running)
echo 5. PDF and DOCX knowledge import
echo 6. Local neural voice (Kokoro, CPU; first use downloads weights)
echo 7. Native desktop window (requires Windows WebView2)
echo 8. Local semantic search model (optional; requires running Ollama)
echo 9. Experimental avatar virtual camera (requires compatible driver separately)
choice /c 123456789 /m "Choose an optional component"
if errorlevel 9 goto camera
if errorlevel 8 goto embeddings
if errorlevel 7 goto desktop
if errorlevel 6 goto neural
if errorlevel 5 goto documents
if errorlevel 4 goto ollama
if errorlevel 3 goto meeting
if errorlevel 2 goto avatar
.venv\Scripts\python.exe -m pip install -r requirements-voice.txt
goto finish
:avatar
where npm >nul 2>nul
if errorlevel 1 goto missingnode
call npm install --ignore-scripts
if errorlevel 1 goto finish
call npm run vendor
if errorlevel 1 goto finish
.venv\Scripts\python.exe scripts\collect_avatar_notices.py
goto finish
:missingnode
echo Install Node.js LTS from https://nodejs.org/ and retry.
goto finish
:meeting
.venv\Scripts\python.exe -m pip install -r requirements-meetings.txt
goto finish
:neural
.venv\Scripts\python.exe -m pip install -r requirements-neural-voice.txt
goto finish
:desktop
.venv\Scripts\python.exe -m pip install -r requirements-desktop.txt
goto finish
:documents
.venv\Scripts\python.exe -m pip install -r requirements-documents.txt
goto finish
:ollama
where ollama >nul 2>nul
if errorlevel 1 (
 echo Install Ollama from https://ollama.com/download and retry.
 goto finish
)
ollama pull qwen3:4b
goto finish
:embeddings
where ollama >nul 2>nul
if errorlevel 1 (
 echo Install Ollama from https://ollama.com/download and retry.
 goto finish
)
ollama pull nomic-embed-text
goto finish
:camera
echo Install a compatible virtual camera driver separately, such as OBS Virtual Camera.
.venv\Scripts\python.exe -m pip install -r requirements-camera.txt
:finish
if errorlevel 1 echo Setup reported an error. See the output above.
echo Close and restart OpenPresence to detect newly installed components.
pause
