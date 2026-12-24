@echo off
rem MCS4-Twin - build and test on Windows: stop the twin running on the port (also one from another
rem folder or an older release), build, test, write the SBOM and its report, then start the twin
rem of this folder.
rem Version: P1V3R70 | Magic: MCS4TWIN-P1V3R70-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
rem (C) 2026 Thomas Walloschke, secon trust consult
rem
rem Options:  --no-start   neither stop nor start the twin (e.g. in CI)
rem           --no-report  write the SBOM, but no HTML report
rem           --offline    report only from the local cache of the web libraries
rem           --relock     download the web libraries of the report again and rewrite the lock
rem Needs Python 3 (python.org or Microsoft Store; the "py" launcher is preferred).
rem The twin comparison needs a C++ compiler for this PC and the browser test needs Node.js: if one is
rem missing, py\mcs4\hosttools.py installs it with winget for the current user - free LLVM-MinGW
rem (x64 and ARM64) and Node.js LTS. Microsoft's Build Tools work as well (docs\CPP_COMPILER.md).
rem Writes into this folder and the user's own programs; only the Node.js installer asks once for administrator approval.
setlocal
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set NOSTART=0
set NOREPORT=0
set REPORTOPT=
:args
if "%~1"=="" goto :argsdone
if /I "%~1"=="--no-start" ( set "NOSTART=1" & shift & goto :args )
if /I "%~1"=="--no-report" ( set "NOREPORT=1" & shift & goto :args )
if /I "%~1"=="--offline" ( set "REPORTOPT=%REPORTOPT% --offline" & shift & goto :args )
if /I "%~1"=="--relock" ( set "REPORTOPT=%REPORTOPT% --relock" & shift & goto :args )
echo Unknown option: %~1 (known: --no-start --no-report --offline --relock)
exit /b 2
:argsdone
set PY=
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
    echo Python 3 not found. Please install it from https://www.python.org/
    exit /b 1
)

if "%NOSTART%"=="0" call "%~dp0service.cmd" stop

echo == assemble the firmwares
pushd py
for %%F in (calc8 calc8s calc7 calc10e) do (
    %PY% -m mcs4.asm ..\asm\%%F.asm -o ..\build --board ..\boards\%%F.board.json || (popd & goto :fail)
)
%PY% -m mcs4.asm ..\asm\calc10e_s.asm -o ..\build --board ..\boards\calc10e.board.json || (popd & goto :fail)
%PY% -m mcs4.asm ..\asm\calc10e_sp.asm -o ..\build --board ..\boards\calc10e.board.json || (popd & goto :fail)
%PY% ..\packaging\make_sc_asm.py || (popd & goto :fail)
%PY% -m mcs4.asm ..\asm\calc10sc.asm -o ..\build --board ..\boards\calc10sc.board.json || (popd & goto :fail)
popd
copy /Y build\calc8_rom.h cpp\ >nul
copy /Y build\calc8s_rom.h cpp\ >nul
copy /Y build\calc7_rom.h cpp\ >nul
copy /Y build\calc10e_rom.h cpp\ >nul
copy /Y build\calc10e_s_rom.h cpp\ >nul
copy /Y build\calc10e_sp_rom.h cpp\ >nul
copy /Y build\calc10sc_rom.h cpp\ >nul
copy /Y build\calc8_rom.h esp32\mcs4_calc8_serial\ >nul
copy /Y cpp\mcs4.hpp esp32\mcs4_calc8_serial\ >nul
copy /Y cpp\calc8_board.hpp esp32\mcs4_calc8_serial\ >nul
copy /Y build\calc8_rom.h esp32\mcs4_twin_serial\ >nul
copy /Y build\calc8s_rom.h esp32\mcs4_twin_serial\ >nul
copy /Y build\calc7_rom.h esp32\mcs4_twin_serial\ >nul
copy /Y cpp\mcs4.hpp esp32\mcs4_twin_serial\ >nul
copy /Y cpp\calc8_board.hpp esp32\mcs4_twin_serial\ >nul
copy /Y cpp\calc7_board.hpp esp32\mcs4_twin_serial\ >nul

echo == documents
%PY% py\make_schematic.py docs || goto :fail
copy /Y web\lab.gif assets\lab.gif >nul
copy /Y web\dna.gif assets\dna.gif >nul
%PY% packaging\make_site.py || goto :fail
%PY% -c "import sys; sys.path.insert(0, 'py'); from mcs4 import content as c, MAGIC, VERSION; [open('docs/' + n, 'w', encoding='utf-8', newline='\n').write(c.design_markdown(VERSION + ' | Magic ' + MAGIC, l)) for l, n in (('en', 'DESIGN_STUDY.md'), ('de', 'DESIGN_STUDY.de.md'), ('ja', 'DESIGN_STUDY.ja.md'))]; print('written: docs/DESIGN_STUDY.md, .de.md, .ja.md')" || goto :fail

echo == tools: C++ compiler and Node.js ^(installed for this user if missing^)
%PY% py\mcs4\hosttools.py || echo Some tools are still missing - the parts that need them are reported below.

echo == tests
rem the boards in the order of their evolution: studies CALC8/CALC8S, the CALC7 line, the 141-PF
%PY% tests\test_calc8.py || goto :fail
%PY% tests\test_calc7.py || goto :fail
%PY% tests\test_calc10e.py || goto :fail
%PY% tests\test_141pf.py || goto :fail
%PY% tests\test_demo141.py || goto :fail
rem the twin as a whole
%PY% tests\test_twin_server.py || goto :fail
%PY% tests\test_boards.py || goto :fail
%PY% tests\test_designer.py || goto :fail
%PY% tests\test_bench.py || goto :fail
%PY% tests\test_load.py || goto :fail
%PY% tests\test_fonts.py || goto :fail
%PY% tests\test_disasm.py || goto :fail
%PY% tests\test_intel_lst.py || goto :fail
%PY% tests\test_soroban_asm.py || goto :fail
%PY% tests\test_soroban.py || goto :fail
%PY% tests\test_sbplus.py || goto :fail
%PY% tests\test_sc_core.py || goto :fail
%PY% tests\test_sc_func.py || goto :fail
%PY% tests\test_sc_keys.py || goto :fail
%PY% tests\test_sc_source.py || goto :fail
%PY% tests\test_141_dark.py || goto :fail
%PY% py\mcs4_analyze.py --all || goto :fail
rem Python and C++ twins compared, ESP sketches run on the PC: needs the C++ compiler for this PC
rem (installed above if it was missing). py\mcs4\cxx.py finds g++, clang++, LLVM-MinGW (also without
rem PATH) or cl (Visual Studio Build Tools, via vswhere). The ESP-IDF compiler is a cross compiler.
%PY% py\mcs4\cxx.py
if errorlevel 1 (
    echo The twin comparison needs a C++ compiler and none could be installed - see above.
    goto :fail
) else (
    %PY% tests\test_twins.py || goto :fail
    %PY% tests\test_sketch_host.py || goto :fail
    %PY% tests\test_board_guard.py || goto :fail
)

echo == SBOM
%PY% packaging\sbom.py || goto :fail
if "%NOREPORT%"=="0" (
    rem the report is a convenience: if it cannot be made ^(e.g. no network^), the build still passes
    %PY% packaging\report.py %REPORTOPT% || echo SBOM report not written ^(see above^); the SBOM itself is complete
)

echo.
echo == Build and all tests passed.
if "%NOSTART%"=="1" (
    echo Twin not started ^(--no-start^). Start: service.cmd start
    call :hold
    exit /b 0
)
call "%~dp0service.cmd" restart
set RC=%errorlevel%
call :hold
exit /b %RC%

:fail
echo FAILED in build and test - see the messages above.
call :hold
exit /b 1

rem started by a double click (cmd /c): keep the window open, so the messages can be read;
rem not on a CI runner (CI is set there), which starts scripts with cmd /c as well
:hold
if defined CI exit /b 0
echo %cmdcmdline% | findstr /i /c:" /c " >nul && pause
exit /b 0
