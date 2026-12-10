@echo off
rem MCS4-Twin - control the service on Windows: start, stop, restart, status, install, uninstall
rem Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
rem (C) 2026 Thomas Walloschke, secon trust consult
rem
rem The twin runs in the background without a window (pythonw), process ID in run\twin.pid.
rem "install" puts a starter into the user's Startup folder: starts at every logon,
rem without administrator rights. Port and address: set MCS4_PORT=4004 and set MCS4_BIND=127.0.0.1
rem
rem One port, one twin: "restart" (as build.cmd calls it) and "stop" end any twin on the
rem port, including one from another folder or an older release. First via
rem POST /shutdown (since P1V1R11), otherwise via the process list (PowerShell, part of Windows).
setlocal
set "HERE=%~dp0"
cd /d "%HERE%"
if not defined MCS4_PORT set MCS4_PORT=4004
if not defined MCS4_BIND set MCS4_BIND=127.0.0.1
set PY=
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY ( echo Python 3 not found. & exit /b 1 )
for /f "delims=" %%P in ('%PY% -c "import sys, os; print(os.path.join(os.path.dirname(sys.executable), 'pythonw.exe'))"') do set "PYW=%%P"
for /f "delims=" %%V in ('%PY% -c "import sys; sys.path.insert(0, 'py'); import mcs4; print(mcs4.VERSION)"') do set "VERSION=%%V"
set "PIDF=%HERE%run\twin.pid"
set "STARTER=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\MCS4-Twin.cmd"
set "CMD=%~1"
if "%CMD%"=="" set CMD=status
if /I "%CMD%"=="start" goto :start
if /I "%CMD%"=="stop" goto :stop
if /I "%CMD%"=="restart" goto :restart
if /I "%CMD%"=="status" goto :status
if /I "%CMD%"=="install" goto :install
if /I "%CMD%"=="uninstall" goto :uninstall
echo Usage: service.cmd start^|stop^|restart^|status^|install^|uninstall
exit /b 1

:probe
%PY% -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:%MCS4_PORT%/state', timeout=1)" >nul 2>nul
exit /b %errorlevel%

:info
set "INFO="
for /f "delims=" %%I in ('%PY% -c "import urllib.request, json; s = json.load(urllib.request.urlopen('http://127.0.0.1:%MCS4_PORT%/state', timeout=1)); print(s.get('version', 'older than P1V1R11'), 'from', s.get('dir', 'unknown folder'))" 2^>nul') do set "INFO=%%I"
exit /b 0

:urls
echo Twin:         http://127.0.0.1:%MCS4_PORT%/
echo Landing page: http://127.0.0.1:%MCS4_PORT%/landing/
exit /b 0

:waitgone
for /l %%i in (1,1,40) do (
    call :probe || exit /b 0
    %PY% -c "import time; time.sleep(0.1)"
)
call :probe || exit /b 0
exit /b 1

:stopany
rem end any twin on the port; returns 0 if the port is free afterwards
call :probe || ( del "%PIDF%" >nul 2>nul & exit /b 0 )
call :info
%PY% -c "import urllib.request; urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:%MCS4_PORT%/shutdown', data=b'{}', method='POST'), timeout=2)" >nul 2>nul
call :waitgone && goto :stopped
rem older release without /shutdown: end Python processes "twin_calc8.py --serve" on this port
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name like 'python%%'\" | Where-Object { $c = $_.CommandLine; $c -match 'twin_calc8\.py.*--serve' -and ((($c -match '--serve\s+(\d+)') -and ($Matches[1] -eq '%MCS4_PORT%')) -or (($c -notmatch '--serve\s+\d') -and ('%MCS4_PORT%' -eq '4004'))) } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" >nul 2>nul
call :waitgone && goto :stopped
echo The twin on port %MCS4_PORT% (%INFO%) cannot be stopped. Please end it in Task Manager.
exit /b 1
:stopped
del "%PIDF%" >nul 2>nul
if defined INFO echo Twin stopped: %INFO%
exit /b 0

:start
call :probe
if not errorlevel 1 (
    call :info
    goto :busy
)
if not exist run mkdir run
start "" "%PYW%" "%HERE%py\twin_calc8.py" --serve %MCS4_PORT% --bind %MCS4_BIND% --pidfile "%PIDF%"
for /l %%i in (1,1,20) do (
    call :probe && ( echo Twin %VERSION% started. & call :urls & exit /b 0 )
    %PY% -c "import time; time.sleep(0.25)"
)
echo Twin does not start. To see why, start it in the foreground:
echo   %PY% py\twin_calc8.py --serve %MCS4_PORT%
exit /b 1
:busy
echo A twin is already running on port %MCS4_PORT%: %INFO%
echo Take over with: service.cmd restart
call :urls
exit /b 0

:restart
rem Startup entry still points to another folder (older release): switch it to this one
if exist "%STARTER%" (
    %PY% -c "import sys; sys.exit(0 if sys.argv[2].lower() in open(sys.argv[1], encoding='utf-8', errors='replace').read().lower() else 1)" "%STARTER%" "%HERE%service.cmd" || ( call :writestarter & echo Startup entry switched to this folder: %HERE% )
)
call :stopany || exit /b 1
goto :start

:stop
call :probe
if errorlevel 1 ( del "%PIDF%" >nul 2>nul & echo No twin active on port %MCS4_PORT%. & exit /b 0 )
call :stopany
exit /b %errorlevel%

:status
call :probe
if errorlevel 1 ( echo not running ^(port %MCS4_PORT%^) & goto :statusend )
call :info
echo running on port %MCS4_PORT%: %INFO%
call :urls
:statusend
if exist "%STARTER%" echo Start at logon: installed
exit /b 0

:writestarter
> "%STARTER%" echo @echo off
>> "%STARTER%" echo rem MCS4-Twin %VERSION% - Startup entry, written by service.cmd
>> "%STARTER%" echo call "%HERE%service.cmd" start ^>nul
exit /b 0

:install
call :writestarter
echo Startup entry installed: %STARTER%
goto :restart

:uninstall
if exist "%STARTER%" ( del "%STARTER%" & echo Startup entry removed. ) else ( echo No Startup entry installed. )
goto :stop
