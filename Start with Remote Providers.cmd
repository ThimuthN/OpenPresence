@echo off
setlocal
cd /d "%~dp0"
echo Remote providers will receive prompts and approved meeting context when selected. Usage may be billed by your provider.
choice /c YN /m "Enable HTTPS remote inference for this session"
if errorlevel 2 exit /b 0
set OPENPRESENCE_ALLOW_REMOTE=1
call "Start OpenPresence.cmd"
