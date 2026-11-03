@echo off
rem Starts Maestro: every module in its own minimised window, then the app in Chrome.
rem Stop it with stop-maestro.bat. Setup and details: "How to run" in TASKS.md.
cd /d "%~dp0"
set "PY=%~dp0.venv\Scripts\python.exe"

if not exist "%PY%" (
  echo The Python environment is missing. In this folder, run once:
  echo   python -m venv .venv
  echo   .venv\Scripts\pip install -r requirements.txt
  pause
  exit /b 1
)
if not exist "ui\node_modules" (
  echo Installing the web app packages, first run only...
  call npm --prefix ui install
)

rem A second copy would fight the first one for the camera and the ports.
call "%~dp0stop-maestro.bat" quiet

start "Maestro - server" /min cmd /k ""%PY%" server\server.py -v"
timeout /t 1 /nobreak >nul
start "Maestro - context" /min cmd /k ""%PY%" context\context_module.py"
start "Maestro - Bluetooth" /min cmd /k ""%PY%" bluetooth\bluetooth_module.py --verbose"
start "Maestro - UI bridge" /min cmd /k ""%PY%" ui\bridge\ui_bridge.py"
start "Maestro - gesture camera" /min cmd /k ""%PY%" gesture\gesture_module.py"
start "Maestro - web app" /min cmd /k "cd /d "%~dp0ui" && npm run dev"

echo Starting Maestro...
for /l %%i in (1,1,40) do (
  curl -s -o nul http://localhost:5173 && goto open
  timeout /t 1 /nobreak >nul
)
:open

rem Its own Chrome profile, so the autoplay flag applies even if Chrome is already open.
set "CHROME=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if exist "%CHROME%" (
  start "" "%CHROME%" --user-data-dir="%LOCALAPPDATA%\Maestro\chrome" --no-first-run --no-default-browser-check --autoplay-policy=no-user-gesture-required --start-maximized --app=http://localhost:5173
) else (
  start "" http://localhost:5173
)
