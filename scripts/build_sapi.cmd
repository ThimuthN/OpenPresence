@echo off
setlocal
cd /d "%~dp0.."
if not exist "%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" exit /b 1
for /f "usebackq delims=" %%i in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VSROOT=%%i"
if not defined VSROOT exit /b 1
call "%VSROOT%\Common7\Tools\VsDevCmd.bat" -arch=x64 -host_arch=x64
if errorlevel 1 exit /b 1
if not exist native\bin mkdir native\bin
cl /nologo /std:c++17 /EHsc /O2 /MT /W4 /DUNICODE /D_UNICODE native\sapi_worker.cpp /Fo:native\bin\sapi_worker.obj /Fe:native\bin\op-sapi.exe /link sapi.lib ole32.lib uuid.lib
if errorlevel 1 exit /b 1
exit /b 0
