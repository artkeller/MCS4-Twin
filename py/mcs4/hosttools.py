# MCS4-Twin - the tools the build needs on this PC: a C++ compiler and Node.js - found, or installed
# Version: P1V3R22 | Magic: MCS4TWIN-P1V3R22-20261217 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult - MIT licence
"""Make sure the build can compare the twins (C++) and test the browser engines (Node.js).

    python3 py/mcs4/hosttools.py            find both; install what is missing
    python3 py/mcs4/hosttools.py --check    only report, install nothing

What is installed, and how - the script decides itself whether rights are needed:
  Windows  winget, for the current user where the package allows it:
             C++   LLVM-MinGW (MartinStorsjo.LLVM-MinGW.UCRT) - free clang toolchain, x64 and ARM64
             Node  Node.js LTS (OpenJS.NodeJS.LTS) - user scope first; the Node.js package has only a machine-wide
                   installer, so Windows asks once for administrator approval
           The Microsoft way works as well: Visual Studio Build Tools with "Desktop development with
           C++" (py/mcs4/cxx.py finds cl through vswhere) - see docs/CPP_COMPILER.md.
  Linux    the package manager (apt-get, dnf or pacman): g++ and nodejs. As root directly, otherwise
           through sudo - only when something is missing, and sudo asks for the password itself.
  macOS    clang comes with the Xcode Command Line Tools (xcode-select --install); Node with Homebrew.
Exit code 0: both there. 2: something missing (the build then says which part it skips and why).
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from mcs4 import cxx   # noqa: E402

WIN = os.name == "nt"


def _run(cmd, quiet=False):
    """Run an installer. quiet: keep its output (winget lists hundreds of aliases) and show only the end of it."""
    print("   $ " + " ".join(cmd))
    try:
        if not quiet:
            return subprocess.call(cmd) == 0
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        lines = [l for l in r.stdout.decode("utf-8", "replace").replace("\r", "\n").split("\n")
                 if l.strip() and "alias added" not in l and "\u2588" not in l]
        for l in (lines if r.returncode else lines[-4:]):
            print("   " + l.strip())
        return r.returncode == 0
    except OSError as e:
        print("   " + str(e))
        return False


def _winget(pkg, user_scope=True):
    if not shutil.which("winget"):
        print("   winget not found (Windows 10 1809 or newer with the App Installer from the Microsoft Store)")
        return False
    base = ["winget", "install", "--id", pkg, "-e", "--silent", "--accept-package-agreements", "--accept-source-agreements"]
    if user_scope and _run(base + ["--scope", "user"], quiet=True):
        return True
    if user_scope:
        print("   no installer for the current user alone - the normal installer follows (Windows may ask for administrator approval once)")
    return _run(base, quiet=True)


def _linux_install(packages):
    """Install with the package manager; sudo only if we are not root, and only now that it is needed."""
    pm = next(((n, c) for n, c in (("apt-get", ["apt-get", "install", "-y"]), ("dnf", ["dnf", "install", "-y"]),
                                    ("pacman", ["pacman", "-S", "--noconfirm"])) if shutil.which(n)), None)
    if not pm:
        print("   no known package manager (apt-get, dnf, pacman) - please install: " + " ".join(packages))
        return False
    root = hasattr(os, "geteuid") and os.geteuid() == 0
    pre = [] if root else (["sudo"] if shutil.which("sudo") else None)
    if pre is None:
        print("   not root and no sudo - please install as administrator: " + " ".join(packages))
        return False
    if pm[0] == "apt-get":
        _run(pre + ["apt-get", "update"])
    return _run(pre + pm[1] + packages)


def _refresh_path():
    """After winget: the new tools are on the user's PATH only for new windows - add the known places now."""
    if not WIN:
        return
    local = os.environ.get("LOCALAPPDATA", "")
    extra = [os.path.join(local, "Microsoft", "WinGet", "Links"), os.path.join(local, "Programs", "nodejs"),
             os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "nodejs")]
    os.environ["PATH"] = os.pathsep.join([p for p in extra if os.path.isdir(p)] + [os.environ.get("PATH", "")])


def node():
    _refresh_path()
    return shutil.which("node")


def ensure(install=True):
    ok = True
    c = cxx.find()
    if not c and install:
        print("C++ compiler missing - installing one (free, no administrator rights on Windows):")
        if WIN:
            _winget("MartinStorsjo.LLVM-MinGW.UCRT")
        elif sys.platform == "darwin":
            _run(["xcode-select", "--install"])
        else:
            _linux_install(["g++"])
        _refresh_path()
        c = cxx.find()
    print("C++ compiler: " + (c.label if c else cxx.HINT))
    ok = ok and bool(c)
    n = node()
    if not n and install:
        print("Node.js missing - installing the LTS version:")
        if WIN:
            _winget("OpenJS.NodeJS.LTS")
        elif sys.platform == "darwin":
            if shutil.which("brew"):
                _run(["brew", "install", "node"])
        else:
            _linux_install(["nodejs"])
        n = node()
    print("Node.js: " + (n or "missing - the browser engines are not tested (install Node.js LTS from nodejs.org)"))
    ok = ok and bool(n)
    return ok


if __name__ == "__main__":
    sys.exit(0 if ensure(install="--check" not in sys.argv) else 2)
