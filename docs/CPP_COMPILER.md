# A C++ compiler for the twin comparison

Version: P1V3R8 | Magic: MCS4TWIN-P1V3R8-20261215 | ID: P=MCS4TWIN O=SECON-TC

(C) 2026 Thomas Walloschke, secon trust consult · [Deutsch](#deutsch)

The build compares the Python twin with the C++ twin (`tests/test_twins.py`: 312 key sequences on
three firmwares and two CPU models, plus the Busicom 141-PF) and runs the ESP sketches on the PC
(`tests/test_sketch_host.py`). Both need a C++ compiler **for this PC**. Without one the build
still passes and says so in one line.

**Why not the ESP-IDF compiler?** ESP-IDF brings `xtensa-esp32s3-elf-g++`, a cross compiler: it
makes code for the ESP32, not programs that run on Windows or Linux. It cannot run the comparison.

`py/mcs4/cxx.py` looks, in this order, for: `%CXX%`/`$CXX`, `g++`, `clang++`, LLVM-MinGW as winget
installs it (also when its folder is not on PATH), `cl` on PATH, and `cl` from Visual Studio found
through `vswhere` (for ARM64 or x64, as the PC is). `python py/mcs4/cxx.py` shows what it finds.

## Linux (the ATOM)

`g++` comes with the system tools (`sudo apt install g++` if it is missing). Nothing else to do.

## Windows - free: LLVM-MinGW

Self-contained clang/LLVM with the MinGW runtime, native for ARM64 (ProArt) and x64:

```
winget install MartinStorsjo.LLVM-MinGW.UCRT
```

Open a new terminal (or not even that: `cxx.py` finds it in the winget folder) and run `build.cmd`.

## Windows - Microsoft: Visual Studio Build Tools

Install "Build Tools for Visual Studio" with the workload "Desktop development with C++" (on an ARM64
PC with the ARM64 build tools):

```
winget install Microsoft.VisualStudio.2022.BuildTools --override "--add Microsoft.VisualStudio.Workload.VCTools --includeRecommended --passive"
```

`cxx.py` finds `cl` through `vswhere` and loads its environment itself; no Developer Command Prompt needed.

## Trademarks

Windows, Visual Studio and Microsoft are trademarks of Microsoft Corporation. LLVM is a trademark of
the LLVM Foundation. ESP32 and ESP-IDF are trademarks of Espressif Systems. Used only to name the
products; no endorsement is implied.

---

## Deutsch

Der Build vergleicht den Python- mit dem C++-Zwilling und lässt die ESP-Sketche auf dem PC laufen.
Dafür braucht er einen C++-Compiler **für diesen PC**. Der Compiler aus ESP-IDF
(`xtensa-esp32s3-elf-g++`) ist ein Cross-Compiler für den ESP32 und hilft hier nicht.

- **Linux:** `g++` (meist vorhanden).
- **Windows, frei:** `winget install MartinStorsjo.LLVM-MinGW.UCRT` (läuft nativ auf ARM64).
- **Windows, Microsoft:** Build Tools für Visual Studio mit „Desktopentwicklung mit C++“ (Befehl oben);
  `cxx.py` findet `cl` über `vswhere` selbst.

`python py/mcs4/cxx.py` zeigt, welcher Compiler gefunden wird.
