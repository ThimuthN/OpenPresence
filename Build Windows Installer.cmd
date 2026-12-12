@echo off
setlocal
cd /d "%~dp0"
if not exist "dist\OpenPresence\OpenPresence.exe" (
  echo First run Build Windows Portable.cmd, then run this script.
  pause
  exit /b 1
)
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (
  echo Install Inno Setup 6 from https://jrsoftware.org/isinfo.php and retry.
  pause
  exit /b 1
)
"%ISCC%" "packaging\OpenPresence.iss"
if errorlevel 1 goto failed
echo Installer available in dist. It is unsigned. Test it on a clean Windows machine before sharing.
pause
exit /b 0
:failed
echo Installer build failed. Review the output above.
pause
exit /b 1
