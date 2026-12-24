# MCS4-Twin - find and use a C++ compiler on the host (for the twin comparison and the sketch tests)
# Version: P1V3R70 | Magic: MCS4TWIN-P1V3R70-20261220 | ID: P=MCS4TWIN O=SECON-TC
# (C) 2026 Thomas Walloschke, secon trust consult - Apache License 2.0
"""Find a host C++ compiler and compile with it - GCC-like (g++, clang++, LLVM-MinGW) or MSVC (cl).

Order: $CXX, g++, clang++, LLVM-MinGW from winget (also when its bin folder is not on PATH),
cl on PATH (Developer Command Prompt), cl found through vswhere (Visual Studio Build Tools).

Note: the ESP-IDF compiler (xtensa-esp32s3-elf-g++) is a cross compiler; it makes code for the
ESP32, not programs for this PC, so it does not count.

Command line: python py/mcs4/cxx.py   -> prints the compiler found, or how to install one.
"""
import glob
import os
import platform
import shutil
import subprocess
import sys

WIN = os.name == "nt"
HINT = ("no C++ compiler for this PC - install one once: free: "
        "winget install MartinStorsjo.LLVM-MinGW.UCRT ; Microsoft: Visual Studio Build Tools "
        "with 'Desktop development with C++' (see docs/CPP_COMPILER.md)")


class Compiler:
    def __init__(self, kind, path, env=None, label=None):
        self.kind = kind            # "gcc" (g++/clang++ style options) or "msvc" (cl)
        self.path = path
        self.env = env              # environment for cl from vcvarsall, else None
        self.label = label or path

    def exe(self, base):
        return base + ".exe" if WIN and not base.endswith(".exe") else base

    def compile(self, sources, out, includes=(), warnings=False, cwd=None):
        """Compile the sources to the program out (with .exe on Windows); returns its path."""
        out = self.exe(out)
        if self.kind == "msvc":
            objdir = os.path.dirname(os.path.abspath(out)) + os.sep
            cmd = [self.path, "/nologo", "/EHsc", "/O2", "/std:c++14", "/W3" if warnings else "/W1",
                   "/Fe" + out, "/Fo" + objdir]
            cmd += ["/I" + i for i in includes] + ["/Tp" + s for s in sources]
        else:
            cmd = [self.path, "-std=c++11", "-O2"] + (["-Wall", "-Wextra"] if warnings else [])
            cmd += ["-I" + i for i in includes] + ["-x", "c++"] + list(sources) + ["-o", out]
            if WIN:
                cmd.append("-static")      # MinGW runtime inside: runs without its DLLs on PATH
        subprocess.check_call(cmd, env=self.env, cwd=cwd,
                              stdout=subprocess.DEVNULL if self.kind == "msvc" else None)
        return out


def _llvm_mingw():
    """LLVM-MinGW as winget installs it: a folder below %LOCALAPPDATA%\\Microsoft\\WinGet."""
    roots = [os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Packages"),
             os.path.join(os.environ.get("ProgramFiles", ""), "WinGet", "Packages")]
    for root in roots:
        hits = sorted(glob.glob(os.path.join(root, "MartinStorsjo.LLVM-MinGW*", "*", "bin", "clang++.exe")))
        if hits:
            return hits[-1]
    link = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Links", "clang++.exe")
    return link if os.path.exists(link) else None


def _vs_cl():
    """cl from Visual Studio (Build Tools) via vswhere and vcvarsall, for this PC's architecture."""
    vswhere = os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                           "Microsoft Visual Studio", "Installer", "vswhere.exe")
    if not os.path.exists(vswhere):
        return None
    try:
        inst = subprocess.check_output([vswhere, "-latest", "-products", "*", "-property", "installationPath",
                                        "-requires", "Microsoft.VisualStudio.Component.VC.Tools.ARM64",
                                        "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-requiresAny"],
                                       text=True).strip().splitlines()
    except (OSError, subprocess.CalledProcessError):
        return None
    if not inst:
        return None
    vcvars = os.path.join(inst[0], "VC", "Auxiliary", "Build", "vcvarsall.bat")
    if not os.path.exists(vcvars):
        return None
    arch = "arm64" if platform.machine().upper() in ("ARM64", "AARCH64") else "x64"
    try:
        out = subprocess.check_output('call "%s" %s >nul && set' % (vcvars, arch), shell=True, text=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    env = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)
    cl = shutil.which("cl", path=env.get("Path") or env.get("PATH"))
    return Compiler("msvc", cl, env, "cl (Visual Studio, %s)" % arch) if cl else None


def find():
    """The first compiler found, or None."""
    env = os.environ.get("CXX")
    if env and shutil.which(env):
        p = shutil.which(env)
        name = os.path.splitext(os.path.basename(p))[0].lower()
        return Compiler("msvc" if name in ("cl", "clang-cl") else "gcc", p)
    for name in ("g++", "clang++"):
        p = shutil.which(name)
        if p:
            return Compiler("gcc", p)
    if WIN:
        p = _llvm_mingw()
        if p:
            return Compiler("gcc", p, label="LLVM-MinGW " + p)
        p = shutil.which("cl")
        if p:
            return Compiler("msvc", p, label="cl " + p)
        return _vs_cl()
    return None


if __name__ == "__main__":
    c = find()
    print("C++ compiler: " + c.label if c else "C++ compiler: " + HINT)
    sys.exit(0 if c else 2)
