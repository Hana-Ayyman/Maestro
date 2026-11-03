@echo off
rem Sets Maestro up after cloning: Python environment, Python packages, web app
rem packages, and desktop shortcuts. Safe to run again at any time.
cd /d "%~dp0"
echo.
echo === Maestro setup ===
echo.

rem --- 1. Python 3.10 - 3.12 (bleak needs 3.10+, this mediapipe needs 3.12 or older)
set "PYEXE="
for %%v in (3.12 3.11 3.10) do (
  if not defined PYEXE (
    py -%%v -c "import sys" >nul 2>&1 && set "PYEXE=py -%%v"
  )
)
if not defined PYEXE (
  python -c "import sys; sys.exit(0 if (3, 10) <= sys.version_info[:2] <= (3, 12) else 1)" >nul 2>&1 && set "PYEXE=python"
)
if not defined PYEXE (
  echo Python 3.10, 3.11 or 3.12 is needed and was not found.
  echo Install it, for example:  winget install Python.Python.3.12
  echo then run setup.bat again.
  goto fail
)
echo [1/5] Python found: %PYEXE%

rem --- 2. Node.js 18+ for the web app
node -e "process.exit(+process.versions.node.split('.')[0] >= 18 ? 0 : 1)" >nul 2>&1
if errorlevel 1 (
  echo Node.js 18 or newer is needed and was not found.
  echo Install it, for example:  winget install OpenJS.NodeJS.LTS
  echo then open a new terminal and run setup.bat again.
  goto fail
)
echo [2/5] Node.js found

rem --- 3. Python environment in .venv (recreated if it uses an unsupported Python)
if exist ".venv\Scripts\python.exe" (
  .venv\Scripts\python.exe -c "import sys; sys.exit(0 if (3, 10) <= sys.version_info[:2] <= (3, 12) else 1)" >nul 2>&1
  if errorlevel 1 (
    echo The existing .venv uses an unsupported Python. Recreating it...
    rmdir /s /q .venv
  )
)
if not exist ".venv\Scripts\python.exe" (
  %PYEXE% -m venv .venv || goto fail
)
echo [3/5] Installing Python packages (the first time this downloads a few hundred MB)...
.venv\Scripts\python.exe -m pip install --disable-pip-version-check -q -r requirements.txt || goto fail
.venv\Scripts\python.exe -c "import mediapipe, cv2, dollarpy, bleak, websockets" || goto fail

rem --- 4. Web app packages, exactly as locked in ui\package-lock.json
echo [4/5] Installing web app packages...
call npm --prefix ui ci --no-audit --no-fund --loglevel=error || goto fail

rem --- 5. Desktop shortcuts to start-maestro.bat and stop-maestro.bat
powershell -NoProfile -Command "$s = New-Object -ComObject WScript.Shell; $d = [Environment]::GetFolderPath('Desktop'); $r = '%~dp0'; foreach ($n in @('Maestro|start-maestro.bat', 'Stop Maestro|stop-maestro.bat')) { $name, $bat = $n.Split('|'); $l = $s.CreateShortcut((Join-Path $d ($name + '.lnk'))); $l.TargetPath = $r + $bat; $l.WorkingDirectory = $r; $l.IconLocation = $r + 'ui\public\maestro.ico,0'; $l.WindowStyle = 7; $l.Save() }"
echo [5/5] Desktop shortcuts: Maestro and Stop Maestro

echo.
echo Done. Double-click "Maestro" on the desktop (or start-maestro.bat) to run it.
echo Sign in with your phone: see "Set up your phone for sign-in" in TASKS.md.
echo.
pause
exit /b 0

:fail
echo.
echo Setup did not finish. Read the message above, fix it, and run setup.bat again.
echo.
pause
exit /b 1
