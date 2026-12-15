@echo off
rem Sets Maestro up after cloning: installs Python and Node.js if they are missing,
rem then the Python environment, all packages, and desktop shortcuts.
rem Safe to run again at any time.
cd /d "%~dp0"
echo.
echo === Maestro setup ===
echo.

rem --- 1. Python 3.10 - 3.12 (bleak needs 3.10+, this mediapipe needs 3.12 or older)
call :find_python
if not defined PYEXE (
  echo [1/5] Python 3.10-3.12 not found. Installing Python 3.12, this takes a few minutes...
  call :winget Python.Python.3.12 --scope user
  call :find_python
)
if not defined PYEXE (
  echo Python could not be installed automatically.
  echo Install Python 3.12 from https://www.python.org/downloads/ and run setup.bat again.
  goto fail
)
echo [1/5] Python: %PYEXE%

rem --- 2. Node.js 18+ for the web app
call :find_node
if errorlevel 1 (
  echo [2/5] Node.js 18+ not found. Installing Node.js LTS, Windows may ask for permission...
  call :winget OpenJS.NodeJS.LTS
  call :find_node
)
if errorlevel 1 (
  echo Node.js could not be installed automatically.
  echo Install the LTS version from https://nodejs.org/ and run setup.bat again.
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
echo [3/5] Installing Python packages (the first time this downloads about 1 GB)...
rem Phase IV: PyTorch (CPU build) for YOLO, then everything else, then Ultralytics without its deps.
.venv\Scripts\python.exe -m pip install --disable-pip-version-check -q torch torchvision --index-url https://download.pytorch.org/whl/cpu || goto fail
.venv\Scripts\python.exe -m pip install --disable-pip-version-check -q -r requirements.txt || goto fail
.venv\Scripts\python.exe -m pip install --disable-pip-version-check -q --no-deps -r requirements-nodeps.txt || goto fail
.venv\Scripts\python.exe -c "import mediapipe, cv2, dollarpy, bleak, websockets, ultralytics, fastapi, pingouin" || goto fail
echo       Downloading the camera models (YOLO, face, emotion; about 170 MB)...
.venv\Scripts\python.exe scripts\get_models.py || echo       Some models failed to download: run "python scripts\get_models.py" again later.

rem --- 4. Web app packages, exactly as locked in ui\package-lock.json
echo [4/5] Installing web app packages...
call npm --prefix ui ci --no-audit --no-fund --loglevel=error || goto fail

rem --- 5. Desktop shortcuts to start-maestro.bat and stop-maestro.bat
powershell -NoProfile -Command "$s = New-Object -ComObject WScript.Shell; $d = [Environment]::GetFolderPath('Desktop'); $r = '%~dp0'; foreach ($n in @('Maestro|start-maestro.bat', 'Stop Maestro|stop-maestro.bat')) { $name, $bat = $n.Split('|'); $l = $s.CreateShortcut((Join-Path $d ($name + '.lnk'))); $l.TargetPath = $r + $bat; $l.WorkingDirectory = $r; $l.IconLocation = $r + 'ui\public\maestro.ico,0'; $l.WindowStyle = 7; $l.Save() }"
echo [5/5] Desktop shortcuts: Maestro and Stop Maestro

echo.
echo Setup finished. From now on, start Maestro with the "Maestro" icon on the desktop.
echo Sign in with your phone: see "Set up your phone for sign-in" in TASKS.md.
echo.
echo Press any key to start Maestro now, or close this window to start it later.
pause >nul
call "%~dp0start-maestro.bat"
exit /b 0

:fail
echo.
echo Setup did not finish. Read the message above, fix it, and run setup.bat again.
echo.
pause
exit /b 1


rem Sets PYEXE to a supported Python, or leaves it empty. A Python installed a
rem moment ago is not on PATH in this window yet, so its folder is checked too.
:find_python
set "PYEXE="
for %%v in (3.12 3.11 3.10) do (
  if not defined PYEXE (
    py -%%v -c "import sys" >nul 2>&1 && set "PYEXE=py -%%v"
  )
)
if not defined PYEXE (
  python -c "import sys; sys.exit(0 if (3, 10) <= sys.version_info[:2] <= (3, 12) else 1)" >nul 2>&1 && set "PYEXE=python"
)
for %%v in (312 311 310) do (
  if not defined PYEXE (
    if exist "%LOCALAPPDATA%\Programs\Python\Python%%v\python.exe" set PYEXE="%LOCALAPPDATA%\Programs\Python\Python%%v\python.exe"
  )
)
exit /b 0

rem Errorlevel 0 when Node.js 18+ works. Adds the default install folder to PATH,
rem for a Node.js installed a moment ago.
:find_node
if exist "%ProgramFiles%\nodejs\node.exe" set "PATH=%ProgramFiles%\nodejs;%PATH%"
node -e "process.exit(+process.versions.node.split('.')[0] >= 18 ? 0 : 1)" >nul 2>&1
exit /b %errorlevel%

rem Installs a package with winget (built into Windows 10 and 11). Success is
rem checked afterwards by looking for the program, not by winget's exit code.
:winget
where winget >nul 2>&1
if errorlevel 1 (
  echo winget is not available on this computer, so %1 cannot be installed automatically.
  exit /b 1
)
winget install -e --id %1 %2 %3 --accept-package-agreements --accept-source-agreements --disable-interactivity
exit /b 0
