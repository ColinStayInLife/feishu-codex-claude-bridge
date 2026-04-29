@echo off
setlocal

set "BRIDGE_ROOT=%~dp0."
set "RESTART_SCRIPT=%BRIDGE_ROOT%\scripts\restart_bridge.ps1"

if not exist "%RESTART_SCRIPT%" (
  echo Cannot find %RESTART_SCRIPT%
  pause
  exit /b 1
)

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%RESTART_SCRIPT%" -BridgeRoot "%BRIDGE_ROOT%"
set "EXIT_CODE=%ERRORLEVEL%"

if not "%EXIT_CODE%"=="0" (
  echo.
  echo Bridge restart failed. Exit code: %EXIT_CODE%
  echo Check .bridge-reports\bridge.stderr.log for details.
  pause
  exit /b %EXIT_CODE%
)

echo.
echo Done. You can send /health in Feishu after a few seconds.
pause
