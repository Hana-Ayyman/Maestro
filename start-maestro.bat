@echo off
rem Starts Maestro: every module in its own minimised window, then the app in Chrome.
rem Stop it with stop-maestro.bat. First time on this computer: run setup.bat.
cd /d "%~dp0"
set "PY=%~dp0.venv\Scripts\python.exe"
rem A Node.js that setup.bat just installed may not be on PATH until the next sign-in.
if exist "%ProgramFiles%\nodejs\node.exe" set "PATH=%ProgramFiles%\nodejs;%PATH%"

if not exist "%PY%" goto needsetup
if not exist "ui\node_modules" goto needsetup

rem A second copy would fight the first one for the camera and the ports.
call "%~dp0stop-maestro.bat" quiet

start "Maestro - server" /min cmd /k ""%PY%" server\server.py -v"
start "Maestro - backend" /min cmd /k ""%PY%" -m backend.app"
timeout /t 1 /nobreak >nul
start "Maestro - context" /min cmd /k ""%PY%" context\context_module.py"
start "Maestro - Bluetooth" /min cmd /k ""%PY%" bluetooth\bluetooth_module.py --verbose"
start "Maestro - UI bridge" /min cmd /k ""%PY%" ui\bridge\ui_bridge.py"
rem The gesture module also runs the Phase IV camera features (objects, face, emotion, gaze).
rem --no-ar: the AR is the Unity / Vuforia scene (unity\README.md), not the old floating record.
start "Maestro - gesture camera" /min cmd /k ""%PY%" gesture\gesture_module.py --no-ar"
rem The AR scene (unity\README.md): Unity + Vuforia, started already playing. It sends its objects
rem to the camera card in the app, so its window only has to stay open behind the app (not minimised).
rem Skipped when Unity or the Vuforia package is not installed, or a Unity editor is already open.
set "UNITY=%ProgramFiles%\Unity 6000.0.63f1\Editor\Unity.exe"
if exist "%UNITY%" if exist "unity\MaestroAR\Packages\com.ptc.vuforia.engine-11.4.4.tgz" (
  rem Unity gets its licence from Unity Hub, and only while Hub is running: open Hub first.
  powershell -NoProfile -Command "if (-not (Get-Process 'Unity Hub' -ErrorAction SilentlyContinue)) { $a = Get-StartApps 'Unity Hub' | Select-Object -First 1; if ($a) { Start-Process ('shell:AppsFolder\' + $a.AppID); for ($i = 0; $i -lt 20 -and -not (Get-Process Unity.Licensing.Client -ErrorAction SilentlyContinue); $i++) { Start-Sleep 1 }; Start-Sleep 3 } }"
  tasklist /fi "imagename eq Unity.exe" 2>nul | find /i "Unity.exe" >nul || start "" "%UNITY%" -projectPath "%~dp0unity\MaestroAR" -executeMethod MaestroSceneSetup.Play
)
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
exit /b 0

:needsetup
echo Maestro is not set up on this computer yet. Run setup.bat first.
pause
exit /b 1
