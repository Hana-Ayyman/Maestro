@echo off
rem Stops Maestro: closes every module window that start-maestro.bat opened,
rem and the Maestro Chrome window (its own profile, so other Chrome windows stay open).
powershell -NoProfile -Command "$root = '%~dp0'.TrimEnd('\'); Get-CimInstance Win32_Process | Where-Object { ($_.Name -in 'cmd.exe','python.exe','node.exe' -and $_.CommandLine -and $_.CommandLine.Contains($root) -and $_.CommandLine -notmatch 'maestro\.bat') -or ($_.Name -eq 'chrome.exe' -and $_.CommandLine -match 'Maestro\\chrome') -or ($_.Name -eq 'Unity.exe' -and $_.CommandLine -match 'MaestroSceneSetup\.Play') } | ForEach-Object { taskkill /pid $_.ProcessId /t /f 2>&1 | Out-Null }"
if /i not "%~1"=="quiet" echo Maestro stopped.
