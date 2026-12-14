@echo off
setlocal
cd /d "%~dp0"
where docker >nul 2>nul
if errorlevel 1 (
 echo Install Docker Desktop and enable its Linux container engine first.
 pause
 exit /b 1
)
docker info >nul 2>nul
if errorlevel 1 (
 echo Docker is unavailable. Check the Linux container engine.
 if exist ".venv\Scripts\python.exe" ".venv\Scripts\python.exe" -m scripts.meeting_preflight --health
 pause
 exit /b 1
)
echo OpenPresence includes a limited local HTTP client; the optional SDK is not mandatory.
echo Joinly runs locally using CPU-based Whisper and Kokoro. First run may download a large image.
echo The MCP endpoint has no authentication. It is bound to localhost only.
choice /c YN /m "Start local meeting engine"
if errorlevel 2 exit /b 0
docker run --rm --name openpresence-meetings -p 127.0.0.1:8000:8000 ghcr.io/joinly-ai/joinly@sha256:d19ca294eb24625d69d8069d0168cb5214af3652fbf721eb07480177eb4b9ea0 --stt whisper --tts kokoro
pause
