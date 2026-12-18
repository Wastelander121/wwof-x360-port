"""
Wanted: Weapons of Fate (Xbox 360) - PC recompilation installer.
Adapted from the 007: Quantum of Solace port's installer (0.2.8: disc editions, the one-screen install), cut to
one program.

Builds the game on the player's own PC from their own disc image:
  1. reads the Xbox 360 ISO (XDVDFS) and extracts the game files, or copies them from a folder the player
     already extracted the disc into
  2. checks default.xex is the right game (title ID 575207DA)
  3. finds or installs Visual Studio Build Tools (C++, Clang, CMake); on Linux, checks for Clang, CMake, Ninja and
     the development libraries and says which packages to install
  4. downloads the ReXGlue SDK
  5. copies in the bundled project files and builds wwof.exe
  6. creates a desktop shortcut

No game code or data ships with this installer.
Only the Python standard library is used, so it packages with PyInstaller.
"""

import ctypes
import hashlib
import json
import os
import queue
import re
import filecmp
import shutil
import stat
import struct
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import traceback
import urllib.request
import zipfile
from pathlib import Path

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import editions
from launcher_text import english, tr

APP_NAME = "Wanted: Weapons of Fate"
TITLE_ID = 0x575207DA
SDK_VERSION = "0.10.1"
SDK_REPO = "rexglue/rexglue-sdk"
VS_BOOTSTRAPPER = "https://aka.ms/vs/17/release/vs_buildtools.exe"
IS_WINDOWS = os.name == "nt"
PRESET = "win-amd64-relwithdebinfo" if IS_WINDOWS else "linux-amd64-relwithdebinfo"
MIN_FREE_GB = 25
LAUNCHER_EXE_NAME = "WantedWeaponsOfFate"
# Program name: wwof.exe on Windows, wwof on Linux.
EXE_SUFFIX = ".exe" if IS_WINDOWS else ""


def data_home() -> Path:
    """Linux's per-user data folder (XDG_DATA_HOME, else ~/.local/share): where ReXGlue keeps a game's user data
    there (rex::filesystem::GetUserFolder), and where the launcher keeps its own."""
    xdg = os.environ.get("XDG_DATA_HOME")
    return Path(xdg) if xdg else Path.home() / ".local" / "share"


DEFAULT_DIR = (Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) if IS_WINDOWS else data_home()) / "WantedWeaponsOfFatePC"


def exe_name(stem: str) -> str:
    return stem + EXE_SUFFIX


def plugin_glob(name: str) -> str:
    """A GPU plugin's file name pattern: rexgpu-<name>[rd].dll on Windows, librexgpu-<name>[rd].so on Linux."""
    return f"rexgpu-{name}*.dll" if IS_WINDOWS else f"librexgpu-{name}*.so"


def open_path(path) -> None:
    """Opens a folder or file in the desktop's file manager / default program. Raises OSError when it can't."""
    if IS_WINDOWS:
        os.startfile(str(path))
        return
    opener = shutil.which("xdg-open") or shutil.which("gio")
    if not opener:
        raise OSError("xdg-open not found")
    cmd = [opener, "open", str(path)] if opener.endswith("gio") else [opener, str(path)]
    subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True, env=clean_env())


def desktop_dir() -> Path:
    """The desktop folder: Windows' (OneDrive can move it), or Linux's XDG desktop (xdg-user-dir DESKTOP)."""
    if IS_WINDOWS:
        desktop = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop"
        try:
            buf = ctypes.create_unicode_buffer(260)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf) == 0 and Path(buf.value).is_dir():
                desktop = Path(buf.value)  # CSIDL_DESKTOPDIRECTORY
        except (AttributeError, OSError):
            pass
        return desktop
    try:
        out = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True, timeout=5).stdout.strip()
        if out and Path(out).is_dir() and Path(out) != Path.home():
            return Path(out)
    except (OSError, subprocess.SubprocessError):
        pass
    return Path.home() / "Desktop"


def clean_env(extra=None) -> dict:
    """This process's environment without what a PyInstaller one-file program adds for itself, for programs it
    starts (the game, a file manager): on Linux its LD_LIBRARY_PATH points at the temporary _MEI folder, whose
    libraries (an older libstdc++, Tcl/Tk) the game and the desktop's tools must not load."""
    env = dict(os.environ)
    env.update(extra or {})
    mei = getattr(sys, "_MEIPASS", None)
    if mei:
        env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
        for k in ("TCL_LIBRARY", "TK_LIBRARY", "_MEIPASS2", "_PYI_APPLICATION_HOME_DIR",
                  "_PYI_ARCHIVE_FILE", "_PYI_PARENT_PROCESS_LEVEL", "_PYI_SPLASH_IPC"):
            env.pop(k, None)
        env["PATH"] = os.pathsep.join(p for p in env.get("PATH", "").split(os.pathsep)
                                      if p and not p.lower().startswith(mei.lower()))
        if not IS_WINDOWS:
            for var in ("LD_LIBRARY_PATH", "DYLD_LIBRARY_PATH"):
                orig = env.pop(var + "_ORIG", None)
                if orig is not None:
                    env[var] = orig
                else:
                    env.pop(var, None)
    return env

VS_COMPONENTS = [
    "Microsoft.VisualStudio.Workload.VCTools",
    "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
    "Microsoft.VisualStudio.Component.VC.Llvm.Clang",
    "Microsoft.VisualStudio.Component.VC.Llvm.ClangToolset",
    "Microsoft.VisualStudio.Component.VC.CMake.Project",
]
# Required on an existing install for us to reuse it.
VS_REQUIRED = [
    "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
    "Microsoft.VisualStudio.Component.VC.Llvm.Clang",
    "Microsoft.VisualStudio.Component.VC.CMake.Project",
]

NO_WINDOW = 0x08000000 if os.name == "nt" else 0


class InstallError(Exception):
    """An error with a message meant for the player."""


def shortcut_name() -> str:
    """APP_NAME as a file name: Windows doesn't allow : \\ / * ? " < > | in names."""
    name = APP_NAME.replace(": ", " - ")
    return "".join(c for c in name if c not in ':\\/*?"<>|').strip() or "Wanted - Weapons of Fate"


def resource_dir() -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


def payload_dir() -> Path:
    return resource_dir() / "payload"


# --------------------------------------------------------------------------
# XDVDFS (Xbox disc filesystem) reader
# --------------------------------------------------------------------------

SECTOR = 2048
XDVDFS_MAGIC = b"MICROSOFT*XBOX*MEDIA"
# Where the game partition starts inside an ISO: plain/rebuilt, XGD2, XGD3, XGD1.
PARTITION_OFFSETS = [0, 0xFD90000, 0x2080000, 0x18300000]


class XisoReader:
    def __init__(self, path: Path):
        self.f = open(path, "rb")
        self.base = None
        for off in PARTITION_OFFSETS:
            self.f.seek(off + 32 * SECTOR)
            if self.f.read(20) == XDVDFS_MAGIC:
                self.base = off
                root_sector, root_size = struct.unpack("<II", self.f.read(8))
                self.root = (root_sector, root_size)
                break
        if self.base is None:
            self.f.close()
            raise InstallError(
                "This doesn't look like an Xbox 360 disc image.\n"
                "Choose the .iso file you made from your game disc.")

    def close(self):
        self.f.close()

    def _read(self, sector: int, size: int) -> bytes:
        self.f.seek(self.base + sector * SECTOR)
        return self.f.read(size)

    def walk(self, sector=None, size=None, prefix=""):
        """Yield (relative_path, is_dir, start_sector, file_size)."""
        if sector is None:
            sector, size = self.root
        if size == 0:
            return
        table = self._read(sector, size)
        seen = set()
        stack = [0]
        out = []
        while stack:
            off = stack.pop()
            if off in seen or off + 14 > len(table):
                continue
            seen.add(off)
            left, right, start, fsize, attr, nlen = struct.unpack_from("<HHIIBB", table, off)
            if left == 0xFFFF and right == 0xFFFF:
                continue  # padding
            name = table[off + 14: off + 14 + nlen].decode("latin-1")
            out.append((name, attr, start, fsize))
            if left:
                stack.append(left * 4)
            if right:
                stack.append(right * 4)
        for name, attr, start, fsize in sorted(out):
            rel = f"{prefix}{name}"
            if attr & 0x10:
                yield rel, True, start, fsize
                yield from self.walk(start, fsize, rel + "/")
            else:
                yield rel, False, start, fsize

    def read_file(self, name: str):
        """A file at the disc's root (name in any case), whole, or None."""
        for rel, is_dir, start, size in self.walk():
            if "/" in rel:
                continue
            if not is_dir and rel.lower() == name.lower():
                return self._read(start, size)
        return None

    def extract(self, dest: Path, progress, skip=("$SystemUpdate",), only=None):
        """Extract the disc (or, with `only`, just those relative paths) into dest."""
        entries = [e for e in self.walk() if e[0].split("/")[0] not in skip]
        if only is not None:
            entries = [e for e in entries if e[0] in only]
        total = sum(e[3] for e in entries if not e[1]) or 1
        done = 0
        for rel, is_dir, start, size in entries:
            target = dest / rel
            if is_dir:
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            self.f.seek(self.base + start * SECTOR)
            with open(target, "wb") as out:
                left = size
                while left:
                    chunk = self.f.read(min(left, 8 << 20))
                    if not chunk:
                        raise InstallError(tr("The disc image ends early while reading {file}.\n"
                                              "It may be incomplete or damaged.", file=rel))
                    out.write(chunk)
                    left -= len(chunk)
                    done += len(chunk)
                    progress(done / total, rel)
        return len(entries)


class FolderSource:
    """An already-extracted game folder (default.xex, bundles\\, LinearFile\\...), read like XisoReader: walk()
    lists it, extract() copies from it. For players who extracted their disc before. (From Bourne 0.3.8.)"""

    def __init__(self, path: Path):
        self.path = path

    def close(self):
        pass

    def walk(self):
        """Yield (relative_path, is_dir, None, file_size), parents before their contents."""
        for here, dirs, files in os.walk(self.path):
            dirs.sort()
            rel_dir = Path(here).relative_to(self.path).as_posix()
            prefix = "" if rel_dir == "." else rel_dir + "/"
            for d in dirs:
                yield prefix + d, True, None, 0
            for f in sorted(files):
                yield prefix + f, False, None, (Path(here) / f).stat().st_size

    def read_file(self, name: str):
        """A file at the folder's root (name in any case), whole, or None."""
        try:
            match = next((f for f in self.path.iterdir() if f.is_file() and f.name.lower() == name.lower()), None)
            return match.read_bytes() if match else None
        except OSError:
            return None

    def extract(self, dest: Path, progress, skip=("$SystemUpdate",), only=None):
        """Copy the folder (or, with `only`, just those relative paths) into dest."""
        entries = [e for e in self.walk() if e[0].split("/")[0] not in skip]
        if only is not None:
            entries = [e for e in entries if e[0] in only]
        total = sum(e[3] for e in entries if not e[1]) or 1
        done = 0
        for rel, is_dir, _start, size in entries:
            target = dest / rel
            if is_dir:
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path / rel, "rb") as src, open(target, "wb") as out:
                while True:
                    chunk = src.read(8 << 20)
                    if not chunk:
                        break
                    out.write(chunk)
                    done += len(chunk)
                    progress(done / total, rel)
            if target.stat().st_size != size:
                raise InstallError(tr("Couldn't copy {file} from the game folder.", file=rel))
        return len(entries)


def game_folder(path: Path):
    """The extracted game folder a chosen path means: the folder itself when it holds default.xex, the folder of a
    chosen default.xex, or the one subfolder holding default.xex (a folder the game was extracted into). None when
    there's none."""
    if path.is_file():
        return path.parent if path.name.lower() == "default.xex" else None
    if not path.is_dir():
        return None
    if (path / "default.xex").is_file():
        return path
    try:
        inner = [d for d in path.iterdir() if d.is_dir() and (d / "default.xex").is_file()]
    except OSError:
        return None
    return inner[0] if len(inner) == 1 else None


def open_source(path: Path):
    """The game's source: a disc image (XisoReader) or an extracted game folder (FolderSource)."""
    folder = game_folder(path)
    if folder is not None:
        return FolderSource(folder)
    return XisoReader(path)


def editions_dirs():
    """Where the supported discs are listed: the installer's payload, else (run from the repository) editions/."""
    return [payload_dir() / "project" / "editions", Path(__file__).resolve().parent.parent / "editions"]


def supported_editions():
    return editions.load(editions_dirs())


def read_disc(path: Path):
    """Which disc a chosen disc image or game folder is (editions.Disc), read from its default.xex without
    extracting anything (WWOF has no default_mp.xex). Raises InstallError when it isn't an Xbox 360 game at all."""
    reader = open_source(path)
    try:
        sp = reader.read_file("default.xex")
        if sp is None:
            raise InstallError(tr("This disc image has no default.xex. Is it an Xbox 360 game disc?"))
        if sp[:4] != b"XEX2":
            raise InstallError(tr("default.xex on this disc isn't a valid Xbox 360 executable."))
        tid = xex_title_id_bytes(sp)
        if tid != TITLE_ID:
            raise InstallError(tr("This disc image is a different game (title ID {id}).\nThis installer needs Wanted: "
                                  "Weapons of Fate (title ID 575207DA).", id=f"{tid:08X}"))
        return editions.identify(supported_editions(), sp)
    finally:
        reader.close()


def unsupported_message(disc) -> str:
    return tr("This disc isn't supported yet (media ID {id}). The port's fixes are made for each disc's exact game "
              "files, so it can't install this one. Send us its media ID so it can be added.", id=disc.media_id or "?")


def sdk_codegen(sdk: Path):
    """The SDK's code generator: bin\\rexglue(.exe) from a Release build (the stock SDK), or bin\\rexgluerd(.exe)
    from the RelWithDebInfo-only builds (this port's, tools\\sdk-patches\\0035). None if neither."""
    ext = ".exe" if IS_WINDOWS else ""
    for name in ("rexglue", "rexgluerd"):
        exe = sdk / "bin" / (name + ext)
        if exe.is_file():
            return exe
    return None


def xex_title_id(path: Path) -> int:
    with open(path, "rb") as f:
        return xex_title_id_bytes(f.read(0x8000))


def xex_title_id_bytes(head: bytes) -> int:
    if head[:4] != b"XEX2":
        raise InstallError(tr("default.xex on this disc isn't a valid Xbox 360 executable."))
    count = struct.unpack(">I", head[0x14:0x18])[0]
    for i in range(count):
        key, val = struct.unpack(">II", head[24 + i * 8: 32 + i * 8])
        if key == 0x40006:
            return struct.unpack(">I", head[val + 12: val + 16])[0]
    raise InstallError(tr("Couldn't read the title ID from default.xex."))


# --------------------------------------------------------------------------
# Tools: Visual Studio Build Tools, ReXGlue SDK
# --------------------------------------------------------------------------

def vswhere() -> Path:
    return Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / \
        "Microsoft Visual Studio" / "Installer" / "vswhere.exe"


# Visual Studio 2022 (17) and newer: 2019's Clang is too old for the SDK.
VS_VERSIONS = "[17.0,"


def _vswhere_paths(*extra):
    exe = vswhere()
    if not exe.exists():
        return []
    args = [str(exe), "-products", "*", "-version", VS_VERSIONS, "-sort", "-property", "installationPath", *extra]
    try:
        out = subprocess.run(args, capture_output=True, text=True, creationflags=NO_WINDOW).stdout
    except OSError:
        return []
    return [Path(line.strip()) for line in out.splitlines() if line.strip()]


def find_vs():
    # Every instance with all the parts, newest first (-latest would only look at the newest one, and miss a
    # complete Build Tools next to a newer Visual Studio without Clang).
    for path in _vswhere_paths("-requires", *VS_REQUIRED):
        vcvars = path / "VC" / "Auxiliary" / "Build" / "vcvars64.bat"
        if vcvars.exists():
            return vcvars
    return None


def find_vs_incomplete():
    """A Visual Studio 2022+ install (Build Tools, Community, ...) that has the C++ build tools' basics but not
    every part we need: the parts are added to it (setup.exe modify) instead of installing Build Tools beside it.
    Running the Build Tools bootstrapper with --add where Build Tools is already installed doesn't change that
    install, which left people with "finished installing but couldn't be found"."""
    paths = _vswhere_paths()
    with_msvc = set(_vswhere_paths("-requires", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64"))
    for path in paths:
        if path in with_msvc:
            return path
    return paths[0] if paths else None


def http_get(url: str, accept="application/octet-stream") -> urllib.request.addinfourl:
    req = urllib.request.Request(url, headers={"User-Agent": "wwof-recomp-installer", "Accept": accept})
    return urllib.request.urlopen(req, timeout=60)


def download(url: str, dest: Path, progress):
    with http_get(url) as r:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        with open(dest, "wb") as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
                done += len(chunk)
                if total:
                    progress(done / total)


def find_sdk_asset():
    api = f"https://api.github.com/repos/{SDK_REPO}/releases"
    releases = []
    for tag in (f"v{SDK_VERSION}", SDK_VERSION):
        try:
            with http_get(f"{api}/tags/{tag}", "application/vnd.github+json") as r:
                releases = [json.load(r)]
                break
        except Exception:
            continue
    if not releases:
        with http_get(f"{api}?per_page=100", "application/vnd.github+json") as r:
            releases = [x for x in json.load(r) if SDK_VERSION in (x.get("tag_name", "") + x.get("name", ""))]
    for rel in releases:
        for a in rel.get("assets", []):
            n = a["name"].lower()
            if n.endswith(".zip") and "win" in n and ("amd64" in n or "x64" in n):
                return a["browser_download_url"], a["name"]
    raise InstallError(tr("Couldn't find the ReXGlue SDK {version} for Windows on GitHub.", version=SDK_VERSION))


def bundled_sdk():
    """The SDK packed into this installer by build_installer.bat / build_installer.sh, if any: our own build with
    AMD FidelityFX (FSR/CAS) and Skullburglar's performance patches (tools/build_sdk.bat, tools/build_sdk.sh). A zip
    on Windows, a .tar.gz on Linux."""
    folder = payload_dir() / "sdk"
    zips = (sorted(folder.glob("*.zip")) + sorted(folder.glob("*.tar.gz"))) if folder.is_dir() else []
    return zips[0] if zips else None


# Linux: the player's own build tools. The installer can't install them (that needs root), so it checks what's there
# and names the packages for the distro's package manager.
LINUX_MIN_CLANG = 18
LINUX_MIN_CMAKE = (3, 25)
LINUX_PKG_MODULES = ["x11-xcb", "wayland-client"]  # what the SDK's rexui links (src/ui/CMakeLists.txt)
LINUX_PACKAGES = {
    "apt-get": "sudo apt install clang cmake ninja-build pkg-config libx11-xcb-dev libwayland-dev",
    "dnf": "sudo dnf install clang cmake ninja-build pkgconf-pkg-config libX11-devel libxcb-devel wayland-devel",
    "pacman": "sudo pacman -S --needed clang cmake ninja pkgconf libx11 libxcb wayland",
    "zypper": "sudo zypper install clang cmake ninja pkg-config libX11-devel libxcb-devel wayland-devel",
}


def _tool_version(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", out)
    return tuple(int(x) for x in m.groups() if x is not None) if m else None


def find_linux_clang():
    """(clang, clang++, major version) of the newest Clang >= LINUX_MIN_CLANG on PATH, or None."""
    best = None
    for suffix in [f"-{v}" for v in range(24, LINUX_MIN_CLANG - 1, -1)] + [""]:
        cxx = shutil.which(f"clang++{suffix}")
        cc = shutil.which(f"clang{suffix}")
        if not cxx or not cc:
            continue
        v = _tool_version([cxx, "--version"])
        if v and v[0] >= LINUX_MIN_CLANG and (not best or v[0] > best[2]):
            best = (cc, cxx, v[0])
    return best


def linux_cxx23_ok(cxx) -> bool:
    """Whether this compiler and the system's C++ library build C++23 code with <format> (libstdc++ 13 or newer)."""
    src = "#include <format>\n#include <expected>\nint main() { return int(std::format(\"{}\", 7).size()) - 1; }\n"
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "t.cpp"
        f.write_text(src, encoding="utf-8")
        try:
            r = subprocess.run([cxx, "-std=c++23", str(f), "-o", str(Path(d) / "t")], capture_output=True, timeout=120)
        except (OSError, subprocess.SubprocessError):
            return False
        return r.returncode == 0


def linux_install_command() -> str:
    for manager, cmd in LINUX_PACKAGES.items():
        if shutil.which(manager):
            return cmd
    return LINUX_PACKAGES["apt-get"]


def find_sdk_root(folder: Path):
    for cfg in folder.rglob("rexglue-config.cmake"):
        # .../<root>/lib/cmake/rexglue/rexglue-config.cmake
        return cfg.parents[3]
    for cfg in folder.rglob("rexglueConfig.cmake"):
        return cfg.parents[3]
    return None


# --------------------------------------------------------------------------
# The install job (runs on a worker thread)
# --------------------------------------------------------------------------

def hardware_summary() -> str:
    """The CPU (name, cores, threads) and RAM, for install.log (the game logs the same at start): a report from a slow
    PC then answers that without asking (from Bourne 0.3.10)."""
    name, cores, ram = "unknown", 0, 0.0
    threads = os.cpu_count() or 0
    try:
        if IS_WINDOWS:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
                name = str(winreg.QueryValueEx(k, "ProcessorNameString")[0]).strip()
            size = ctypes.c_ulong(0)
            kernel32 = ctypes.windll.kernel32
            kernel32.GetLogicalProcessorInformationEx(0, None, ctypes.byref(size))  # 0: RelationProcessorCore
            buf = ctypes.create_string_buffer(size.value)
            if size.value and kernel32.GetLogicalProcessorInformationEx(0, buf, ctypes.byref(size)):
                offset = 0
                while offset + 8 <= size.value:
                    relationship, entry = struct.unpack_from("<II", buf.raw, offset)
                    if entry == 0:
                        break
                    cores += relationship == 0
                    offset += entry

            class MemoryStatus(ctypes.Structure):
                _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong),
                            ("avail", ctypes.c_ulonglong), ("page_total", ctypes.c_ulonglong),
                            ("page_avail", ctypes.c_ulonglong), ("virtual_total", ctypes.c_ulonglong),
                            ("virtual_avail", ctypes.c_ulonglong), ("extended", ctypes.c_ulonglong)]
            status = MemoryStatus()
            status.length = ctypes.sizeof(MemoryStatus)
            if kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                ram = status.total / 2 ** 30
        else:
            pairs, package = set(), ""
            for line in Path("/proc/cpuinfo").read_text(errors="replace").splitlines():
                key, _, value = (part.strip() for part in line.partition(":"))
                if key == "model name" and name == "unknown":
                    name = value
                elif key == "physical id":
                    package = value
                elif key == "core id":
                    pairs.add((package, value))
            cores = len(pairs)
            ram = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2 ** 30
    except Exception:  # only for the log: never stop an install over it
        pass
    return f"{name}, {cores or '?'} cores, {threads} threads; RAM {ram:.1f} GB"


# The deepest path the Windows build writes under the install location (an object file of the recompiled code),
# beyond the location itself: CMake warns from 250 characters, and a longer path can fail the build (Bourne's
# GitHub issue 24: a location of 125 characters got to 240).
BUILD_PATH_EXTRA = len(r"\project\out\build\win-amd64-relwithdebinfo\CMakeFiles\wwof_recomp.dir\generated"
                       r"\default\wwof_recomp.123.cpp.obj")
MAX_BUILD_PATH = 225  # with some margin


def enclosing_install(root: Path):
    """An earlier install or build folder that `root` would be inside (Bourne's GitHub issue 24: an install into
    another install's build folder put the new exe deep inside it, next to the old one), or None. `root` itself being
    an install is a reinstall: fine."""
    parts = [p.lower() for p in root.parts]
    for i in range(len(parts) - 1):
        if parts[i] == "out" and parts[i + 1] == "build":
            return Path(*root.parts[:i])
    for folder in root.parents:
        try:
            if (folder / exe_name("wwof")).is_file() or ((folder / "install.log").is_file() and
                                                         (folder / "project").is_dir()):
                return folder
        except OSError:
            continue
    return None


class Installer:
    def __init__(self, iso: Path, root: Path, ui, game_language=None):
        # Missing components (Visual Studio Build Tools, the SDK when it isn't bundled) are always
        # downloaded and installed: the install screen says so before Install is clicked, and
        # Windows asks for administrator permission for the Build Tools itself.
        self.iso, self.root, self.ui = iso, root, ui
        self.game_language = game_language  # the game's language chosen in the installer (English/French disc)
        self.disc = None  # editions.Disc, read in extract_game
        self.game = root / "game"
        self.project = root / "project"
        self.sdk_dir = root / "rexglue-sdk"
        self.log_path = root / "install.log"
        self.exe = self.project / "out" / "build" / PRESET / exe_name("wwof")

    # helpers ------------------------------------------------------------
    def log(self, msg):
        line = time.strftime("[%H:%M:%S] ") + msg
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        self.ui.put(("log", line))

    def status(self, msg, frac=None):
        self.ui.put(("status", msg, frac))

    def stage(self, start, end):
        return lambda f, *a: self.ui.put(("progress", start + (end - start) * max(0.0, min(1.0, f))))

    def run_logged(self, cmd, progress=None, cwd=None):
        self.log("> " + cmd)
        env = dict(os.environ)
        env.pop("REXSDK_DIR", None)
        # Tool folders go first on PATH here, in the environment the command starts with, never as
        # `set "PATH=...;%PATH%"` in the command: cmd expands %PATH% when it reads the whole line,
        # before vcvars64.bat has run, so a second such `set` in the line threw the first away
        # (which is how CMake went missing). vcvars64.bat then adds its own in front.
        if getattr(self, "path_first", None):
            env["PATH"] = os.pathsep.join(self.path_first + [env.get("PATH", "")])
        p = subprocess.Popen(cmd, shell=True, cwd=cwd, env=env, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, errors="replace",
                             creationflags=NO_WINDOW)
        tail = []
        for line in p.stdout:
            line = line.rstrip()
            if not line:
                continue
            self.log(line)
            tail = (tail + [line])[-25:]
            m = re.match(r"\[(\d+)/(\d+)\]", line)
            if m and progress:
                progress(int(m.group(1)) / int(m.group(2)))
        if p.wait() != 0:
            raise InstallError(tr("A build step failed. Click \"Open log\" for details.\n\nLast output:\n{output}",
                                  output="\n".join(tail[-8:])))

    # steps --------------------------------------------------------------
    def check_space(self):
        self.root.mkdir(parents=True, exist_ok=True)
        free = shutil.disk_usage(self.root).free / 1e9
        self.log(f"Free space at install location: {free:.1f} GB")
        if free < MIN_FREE_GB:
            raise InstallError(tr("Not enough free space. The install needs about {needed} GB, and the chosen drive "
                                  "has {free} GB free.", needed=MIN_FREE_GB, free=f"{free:.0f}"))

    # Files the launcher edits (settings live in the packed engine config, and the table of
    # contents records its size and MD5): checked for presence only, never restored from the disc.
    EDITED_FILES = set()  # the launcher edits none of the game's files

    def verify_game(self, reader):
        """Check the extracted game against the disc: every folder present (empty ones too: a
        missing game\\Engine crashed the game at startup with "Failed to enumerate directory"),
        every file present at the disc's size. Missing folders are created and missing or
        wrong-sized files extracted again; anything still wrong stops the install."""
        self.status(tr("Checking game files..."))
        entries = [e for e in reader.walk() if e[0].split("/")[0] != "$SystemUpdate"]
        bad, made = [], 0
        for rel, is_dir, _start, size in entries:
            target = self.game / rel
            if is_dir:
                if not target.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    made += 1
                    self.log(f"Created missing folder {rel}")
                continue
            if not target.is_file():
                bad.append(rel)
            elif rel.lower() not in self.EDITED_FILES and target.stat().st_size != size:
                bad.append(rel)
        if bad:
            self.log(f"{len(bad)} game file(s) missing or the wrong size, extracting them again: "
                     + ", ".join(bad[:10]) + (" ..." if len(bad) > 10 else ""))
            reader.extract(self.game, lambda frac, name: None, only=set(bad))
            still = [r for r in bad if not (self.game / r).is_file()]
            if still:
                raise InstallError(tr("Some game files couldn't be extracted from the disc image:\n{files}\nThe image "
                                      "may be incomplete or damaged.", files="\n".join(still[:10])))
        files = sum(1 for e in entries if not e[1])
        self.log(f"Game files checked: {files} files, {len(entries) - files} folders"
                 f" ({made} folder(s) created, {len(bad)} file(s) restored)")

    def source_is_install(self) -> bool:
        """Whether the chosen source is the install's own game folder (or inside it): then it must never be deleted
        and extracted again over itself."""
        folder = game_folder(self.iso)
        if folder is None:
            return False
        try:
            folder, game = folder.resolve(), self.game.resolve()
        except OSError:
            return False
        return folder == game or game in folder.parents

    def check_disc(self):
        """The chosen disc must be a supported one: a listed media ID with that disc's exact default.xex
        (editions.py)."""
        self.disc = read_disc(self.iso)
        if self.disc.edition is None:
            self.log(f"Disc not supported: media ID {self.disc.media_id}")
            raise InstallError(unsupported_message(self.disc))
        e = self.disc.edition
        self.log(f"Disc: {e.name} (media ID {e.media_id}), edition {e.id}, languages {', '.join(e.languages)}")

    def installed_xex_matches(self) -> bool:
        """Whether the install's game folder already holds this disc's default.xex (same edition, unchanged)."""
        xex = self.game / "default.xex"
        try:
            return editions.sha256(xex.read_bytes()) == self.disc.edition.hashes.get("default.xex")
        except OSError:
            return False

    def extract_game(self):
        xex = self.game / "default.xex"
        self.check_disc()
        if xex.exists():
            if self.installed_xex_matches():
                self.log("Game files already extracted, skipping.")
                if self.source_is_install():
                    return  # the install's own game folder chosen as the source: nothing to compare it with
                reader = open_source(self.iso)
                try:
                    self.verify_game(reader)
                finally:
                    reader.close()
                return
            if not self.source_is_install():
                self.log("The install's game files are from another disc (or changed): extracting this disc again.")
        if self.source_is_install():
            raise InstallError(tr("The chosen game folder is the install's own game folder, and it's incomplete. "
                                  "Choose your disc image or another copy of the game."))
        self.status(tr("Reading your disc image..."))
        reader = open_source(self.iso)
        folder = isinstance(reader, FolderSource)
        try:
            names = {e[0].lower() for e in reader.walk() if "/" not in e[0]}
            if "default.xex" not in names:
                raise InstallError(tr("This disc image has no default.xex. Is it an Xbox 360 game disc?"))
            if folder:
                # Check before copying gigabytes.
                tid = xex_title_id(reader.path / "default.xex")
                if tid != TITLE_ID:
                    raise InstallError(tr("This disc image is a different game (title ID {id}).\nThis installer "
                                          "needs Wanted: Weapons of Fate (title ID 575207DA).", id=f"{tid:08X}"))
            # The game's data: bundles\ (quick.bundle, stream.bundle) and LinearFile\ (the levels).
            for need in ("bundles", "linearfile"):
                if need not in names:
                    raise InstallError(tr("This game folder or disc image has no {folder} folder. Is it the whole "
                                          "Wanted: Weapons of Fate disc?", folder=need.replace("linearfile",
                                                                                              "LinearFile")))
            if self.game.exists():
                shutil.rmtree(self.game)
            self.status(tr("Copying game files...") if folder else tr("Extracting game files..."))
            prog = self.stage(0.02, 0.30)
            last = [0.0]

            def p(frac, name):
                if frac - last[0] > 0.002:
                    last[0] = frac
                    prog(frac)
                    self.status(tr("Copying game files... {percent}%", percent=f"{frac * 100:.0f}") if folder else
                                tr("Extracting game files... {percent}%", percent=f"{frac * 100:.0f}"))
            n = reader.extract(self.game, p)
            self.log(f"Extracted {n} entries to {self.game}")
            self.verify_game(reader)
        finally:
            reader.close()
        tid = xex_title_id(xex)
        if tid != TITLE_ID:
            raise InstallError(tr("This disc image is a different game (title ID {id}).\nThis installer "
                                  "needs Wanted: Weapons of Fate (title ID 575207DA).", id=f"{tid:08X}"))
        self.log("Title ID OK: 575207DA")

    def ensure_linux_tools(self):
        """Linux: Clang, CMake, Ninja, pkg-config and the libraries the build links. Returns the compilers."""
        self.status(tr("Looking for C++ build tools..."))
        missing = []
        clang = find_linux_clang()
        if clang:
            self.log(f"Using Clang {clang[2]}: {clang[1]}")
            if not linux_cxx23_ok(clang[1]):
                missing.append(tr("a C++ library with C++23 <format> (libstdc++ 13 or newer: e.g. the g++-13 or "
                                  "libstdc++-13-dev package)"))
        else:
            missing.append(tr("Clang {version} or newer", version=LINUX_MIN_CLANG))
        cmake_v = _tool_version(["cmake", "--version"]) if shutil.which("cmake") else None
        if not cmake_v or cmake_v[:2] < LINUX_MIN_CMAKE:
            missing.append(tr("CMake {version} or newer", version=".".join(map(str, LINUX_MIN_CMAKE))))
        else:
            self.log(f"Using CMake {'.'.join(map(str, cmake_v))}: {shutil.which('cmake')}")
        if not shutil.which("ninja"):
            missing.append("Ninja")
        if not shutil.which("pkg-config"):
            missing.append("pkg-config")
        else:
            for mod in LINUX_PKG_MODULES:
                if subprocess.run(["pkg-config", "--exists", mod]).returncode != 0:
                    missing.append(tr("the {module} development files", module=mod))
        if missing:
            raise InstallError(tr("Some build tools are missing: {missing}.\n\nInstall them, for example with:\n"
                                  "{command}\n\nthen click Install again.", missing=", ".join(missing),
                                  command=linux_install_command()))
        return {"cc": clang[0], "cxx": clang[1]}

    def ensure_vs(self):
        self.status(tr("Looking for C++ build tools..."))
        vcvars = find_vs()
        if vcvars:
            self.log(f"Using build tools: {vcvars}")
            return vcvars
        existing = find_vs_incomplete()
        if existing:
            vcvars = self.complete_vs(existing)
            if vcvars:
                return vcvars
        self.status(tr("Downloading Visual Studio Build Tools installer..."))
        boot = self.root / "vs_buildtools.exe"
        download(VS_BOOTSTRAPPER, boot, self.stage(0.30, 0.31))
        self.status(tr("Installing Visual Studio Build Tools (several GB, this can take 10-30 minutes)..."))
        self.log("Windows will ask for administrator permission.")
        args = ["--quiet", "--wait", "--norestart", "--nocache", "--includeRecommended"]
        for c in VS_COMPONENTS:
            args += ["--add", c]
        ps = ("$p = Start-Process -FilePath '{}' -ArgumentList '{}' -Verb RunAs -Wait -PassThru; exit $p.ExitCode"
              .format(str(boot).replace("'", "''"), " ".join(args)))
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], creationflags=NO_WINDOW)
        self.log(f"Build Tools installer exit code: {r.returncode}")
        if r.returncode not in (0, 3010):
            raise InstallError(tr("Installing Visual Studio Build Tools failed or was cancelled (code {code}).",
                                  code=r.returncode))
        vcvars = find_vs()
        if not vcvars:
            raise InstallError(tr("Build Tools finished installing but couldn't be found. Restart your PC and run "
                                  "the installer again."))
        return vcvars

    def complete_vs(self, path: Path):
        """Adds the missing parts to the Visual Studio install at `path`. None if that didn't work out (the caller
        then installs Build Tools on its own)."""
        setup = vswhere().parent / "setup.exe"
        self.log(f"Visual Studio at {path} is missing parts we need (C++ build tools, Clang, CMake).")
        if not setup.exists():
            self.log("Visual Studio Installer (setup.exe) not found; installing Build Tools instead.")
            return None
        self.status(tr("Adding the missing C++ parts to your Visual Studio (this can take 10-30 minutes)..."))
        self.log("Windows will ask for administrator permission.")
        args = ["modify", "--installPath", f'"{path}"', "--quiet", "--norestart", "--includeRecommended"]
        for c in VS_COMPONENTS:
            args += ["--add", c]
        ps = ("$p = Start-Process -FilePath '{}' -ArgumentList '{}' -Verb RunAs -Wait -PassThru; exit $p.ExitCode"
              .format(str(setup).replace("'", "''"), " ".join(args).replace("'", "''")))
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], creationflags=NO_WINDOW)
        self.log(f"Visual Studio Installer (modify) exit code: {r.returncode}")
        vcvars = find_vs()
        if vcvars:
            self.log(f"Using build tools: {vcvars}")
            return vcvars
        if r.returncode in (0, 3010):
            self.log("The parts were added but the build tools still weren't found; installing Build Tools instead.")
        return None

    def ensure_sdk(self):
        root = find_sdk_root(self.sdk_dir) if self.sdk_dir.exists() else None
        bundled = bundled_sdk()
        if bundled:
            # Use the SDK packed into this installer. An install made with a different SDK
            # (the stock download, or an older bundle) is replaced; the marker file says which.
            marker = self.sdk_dir / ".wwof-sdk"
            current = marker.read_text(encoding="utf-8").strip() if marker.exists() else ""
            # Also unpacked again when its code generator is missing (an interrupted unpack).
            if root and current == bundled.name and sdk_codegen(root):
                self.log(f"ReXGlue SDK already present: {root} ({bundled.name})")
                return root
            self.status(tr("Unpacking the ReXGlue SDK..."))
            self.log(f"Unpacking bundled SDK {bundled.name}")
            if self.sdk_dir.exists():
                shutil.rmtree(self.sdk_dir)
            self.sdk_dir.mkdir(parents=True)
            if bundled.name.endswith((".tar.gz", ".tgz", ".tar.xz")):
                # Linux bundles are tar files: a zip keeps neither the programs' execute bits nor symbolic links.
                with tarfile.open(bundled) as tf:
                    try:
                        tf.extractall(self.sdk_dir, filter="data")
                    except TypeError:  # Python before 3.12 has no extraction filters
                        tf.extractall(self.sdk_dir)
            else:
                with zipfile.ZipFile(bundled) as zf:
                    zf.extractall(self.sdk_dir)
            marker.write_text(bundled.name, encoding="utf-8")
            root = find_sdk_root(self.sdk_dir)
            if not root:
                raise InstallError(tr("The bundled ReXGlue SDK doesn't have the expected layout."))
            self.log(f"ReXGlue SDK: {root}")
            return root
        if root:
            self.log(f"ReXGlue SDK already present: {root}")
            return root
        self.status(tr("Downloading ReXGlue SDK {version}...", version=SDK_VERSION))
        url, name = find_sdk_asset()
        self.log(f"SDK download: {url}")
        z = self.root / name
        download(url, z, self.stage(0.40, 0.45))
        with zipfile.ZipFile(z) as zf:
            zf.extractall(self.sdk_dir)
        z.unlink(missing_ok=True)
        root = find_sdk_root(self.sdk_dir)
        if not root:
            raise InstallError(tr("The downloaded ReXGlue SDK doesn't have the expected layout."))
        self.log(f"ReXGlue SDK: {root}")
        return root

    def setup_project(self):
        self.status(tr("Preparing project files..."))
        src = payload_dir() / "project"
        if not src.exists():
            raise InstallError(tr("Installer is missing its project files (payload). Re-download the installer."))
        self.project.mkdir(parents=True, exist_ok=True)
        # A changed file is copied with the time of the copy, not its own (shutil.copy2 kept it): a source edited
        # before the last build was older than its compiled object, so the build skipped it and the game kept the old
        # code (18 Dec: skip_intro.cpp's new hook calls never got into wwof.exe). Unchanged files are left alone, so
        # they aren't rebuilt.
        for item in src.rglob("*"):
            if item.is_file():
                dst = self.project / item.relative_to(src)
                dst.parent.mkdir(parents=True, exist_ok=True)
                if dst.is_file() and filecmp.cmp(item, dst, shallow=False):
                    continue
                shutil.copyfile(item, dst)
        # Point the manifest at the extracted game.
        man = self.project / "wwof_manifest.toml"
        text = man.read_text(encoding="utf-8")
        text = re.sub(r'(?m)^game_root\s*=.*$', 'game_root = "../game"', text)
        text = re.sub(r'(?m)^file_path\s*=.*$', 'file_path = "../game/default.xex"', text)
        # LF, as rexglue writes it back when it stamps sdk_version after codegen: with CRLF (write_text's default on
        # Windows) the manifest changed between the installer's codegen and the build's, so the build's run saw a
        # different input fingerprint and generated everything again (found in the Bourne port, GitHub issue 24).
        man.write_text(text, encoding="utf-8", newline="\n")
        self.log("Project files copied; the manifest points at the extracted game")

    @staticmethod
    def sources_digest(project: Path):
        """A project's generated source list (generated/default/sources.cmake), or None before its first code
        generation."""
        try:
            return hashlib.sha256((project / "generated" / "default" / "sources.cmake").read_bytes()).hexdigest()
        except OSError:
            return None

    def fresh_flag(self, project: Path, cxx) -> str:
        """--fresh only when a project's build folder was configured with another compiler: its cache would keep that
        one. Otherwise the build is incremental, so an update recompiles only what it changed (until 0.2.6 every
        update rebuilt everything; from Bourne 0.3.10)."""
        try:
            text = (project / "out" / "build" / PRESET / "CMakeCache.txt").read_text(errors="replace")
        except OSError:
            return ""
        m = re.search(r"(?m)^CMAKE_CXX_COMPILER:[A-Z]*=(.*)$", text)
        cached = m.group(1).strip() if m else None
        if cached and cxx and os.path.normcase(os.path.normpath(cached)) != os.path.normcase(os.path.normpath(cxx)):
            self.log(f"The build folder was set up with another compiler ({cached}): configuring it from scratch.")
            return "--fresh "
        return ""

    def codegen_first(self, project: Path, configure, command: str):
        """The code generation, needed here only for a project's first build: CMake adds the generated sources to the
        build only if generated/default/sources.cmake exists. It runs as the build's own *_codegen target, after a
        first configure. After that the build runs it itself when its inputs changed: running it here too did it
        twice. Returns the source list's digest from before the build."""
        before = self.sources_digest(project)
        if before is None:
            configure()
            self.run_logged(command)
            if self.sources_digest(project) is None:
                raise InstallError(tr("Code generation finished but produced no sources. Click \"Open log\" for "
                                      "details."))
        else:
            self.log(f"Generated code already present in {project.name}: the build updates it if needed.")
        return before

    def build_and_retry(self, project: Path, before, configure, build):
        """Build; if the build's own code generation changed the list of generated files (an update can), configure
        again so CMake sees the new list, and build again."""
        try:
            build()
        except InstallError:
            if before is None or self.sources_digest(project) == before:
                raise
            self.log("The generated file list changed during the build: configuring again.")
            configure()
            build()
            return
        if before is not None and self.sources_digest(project) != before:
            self.log("The generated file list changed during the build: configuring again.")
            configure()
            build()

    def build(self, vcvars, sdk: Path):
        if not IS_WINDOWS:
            return self.build_linux(vcvars, sdk)
        prefix = str(sdk).replace("\\", "/")
        # Visual Studio's own Clang (the "C++ Clang tools" component the installer requires),
        # named explicitly: the preset says just "clang", and another Clang earlier on PATH (one
        # seen: a clang 22 from another recompilation tool) fails on the SDK's headers with VS's
        # library ("explicit specialization of undeclared template struct
        # 'clock_time_conversion'"). Its folder goes first on PATH for the linker too.
        llvm = vcvars.parents[2] / "Tools" / "Llvm" / "x64" / "bin"
        compilers = ""
        cxx = None
        path_first = []
        if (llvm / "clang++.exe").exists():
            fwd = str(llvm).replace("\\", "/")
            compilers = f'-DCMAKE_C_COMPILER="{fwd}/clang.exe" -DCMAKE_CXX_COMPILER="{fwd}/clang++.exe" '
            cxx = f"{fwd}/clang++.exe"
            path_first = [str(llvm)]
            self.log(f"Using Clang: {llvm}")
        # CMake and Ninja, found here: Visual Studio's "C++ CMake tools" first, then a CMake on PATH
        # or installed on its own. The build used to find cmake only through a PATH that the
        # Clang `set "PATH=...;%PATH%"` had reset to the one from before vcvars64.bat ran, so it
        # worked only while a CMake was on the system PATH anyway (run_logged now sets PATH).
        vs = vcvars.parents[3]
        cmake_dirs = [vs / "Common7" / "IDE" / "CommonExtensions" / "Microsoft" / "CMake" / "CMake" / "bin"]
        on_path = shutil.which("cmake")
        if on_path:
            cmake_dirs.append(Path(on_path).parent)
        cmake_dirs.append(Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "CMake" / "bin")
        cmake_dir = next((d for d in cmake_dirs if (d / "cmake.exe").exists()), None)
        if not cmake_dir:
            raise InstallError(tr("CMake wasn't found. Open the Visual Studio Installer, click Modify on your Visual "
                                  "Studio, tick \"C++ CMake tools for Windows\" and install, then try again."))
        self.log(f"Using CMake: {cmake_dir}")
        tool_dirs = [str(cmake_dir)]
        ninja_dir = vs / "Common7" / "IDE" / "CommonExtensions" / "Microsoft" / "CMake" / "Ninja"
        if (ninja_dir / "ninja.exe").exists():
            tool_dirs.append(str(ninja_dir))
            self.log(f"Using Ninja: {ninja_dir}")
        self.path_first = path_first + tool_dirs  # Clang first, then CMake and Ninja (run_logged)
        base = f'call "{vcvars}" >nul && cd /d "{self.project}" && '
        rexglue = sdk_codegen(sdk)
        if not rexglue:
            raise InstallError(tr("The ReXGlue SDK is missing bin\\rexglue.exe."))
        self.status(tr("Recompiling the game code (a few minutes, the bar won't move much)..."))
        self.ui.put(("progress", 0.49))
        self.build_project(self.project, base, "wwof_codegen", compilers, cxx, prefix,
                           f'out\\build\\{PRESET}', 0.56, 0.97, "Building the game... {percent}%")
        if not self.exe.exists():
            raise InstallError(tr("The build finished but wwof.exe wasn't produced. Click \"Open log\" for details."))
        # Graphics plugin: Skullburglar's native Vulkan renderer. The game's build copies it from the SDK; this
        # catches a build that didn't.
        for exe in (self.exe,):
            if not exe.exists():
                continue
            for name in ("rexgpu-nativerd.dll", "rexgpu-xenosrd.dll"):
                plugin = exe.parent / name
                if not plugin.exists():
                    for cand in sdk.rglob(name):
                        shutil.copy2(cand, plugin)
                        self.log(f"Copied graphics plugin from {cand}")
                        break
        if default_plugin(self.exe) != "native":
            self.log("The native renderer isn't in this SDK; choose Xenos in the launcher.")
        # Third-party licences (Skullburglar's for the native renderer, among others).
        lic = payload_dir() / "licenses"
        if lic.is_dir():
            dest = self.root / "licenses"
            dest.mkdir(parents=True, exist_ok=True)
            for f in lic.glob("*.txt"):
                shutil.copy2(f, dest / f.name)

    def build_project(self, project, base, codegen_target, compilers, cxx, prefix, build_dir, start, end,
                      progress_text):
        """One project's code generation (first build only), configure and build, the build retried once if its own
        code generation changed the list of generated files."""
        fresh = self.fresh_flag(project, cxx)

        def configure():
            nonlocal fresh
            # Always (re)configure, so a build configured before codegen picks up the sources. rexglue_DIR too: a
            # build folder configured earlier keeps its SDK location in its cache, which wins over
            # CMAKE_PREFIX_PATH, so a changed SDK would otherwise be ignored.
            self.status(tr("Configuring the build..."))
            self.run_logged(base + f'cmake {fresh}--preset {PRESET} {compilers}-DCMAKE_PREFIX_PATH="{prefix}" '
                                   f'-Drexglue_DIR="{prefix}/lib/cmake/rexglue"')
            fresh = ""  # later configures (after codegen, build_and_retry) keep the cache

        def build():
            prog = self.stage(start, end)

            def p(frac):
                prog(frac)
                self.status(tr(progress_text, percent=f"{frac * 100:.0f}"))
            self.status(tr(progress_text, percent="0"))
            self.run_logged(base + f'cmake --build {build_dir}', p)
        before = self.codegen_first(project, configure, base + f'cmake --build {build_dir} --target {codegen_target}')
        self.ui.put(("progress", start - 0.01))
        configure()
        self.build_and_retry(project, before, configure, build)

    def build_linux(self, tools, sdk: Path):
        """Linux: the same steps as build() with the player's Clang, CMake and Ninja from PATH."""
        prefix = str(sdk)
        compilers = f'-DCMAKE_C_COMPILER="{tools["cc"]}" -DCMAKE_CXX_COMPILER="{tools["cxx"]}" '
        rexglue = sdk_codegen(sdk)
        if not rexglue:
            raise InstallError(tr("The ReXGlue SDK is missing bin/rexglue."))
        rexglue.chmod(rexglue.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        base = f'cd "{self.project}" && '
        self.status(tr("Recompiling the game code (a few minutes, the bar won't move much)..."))
        self.ui.put(("progress", 0.49))
        self.build_project(self.project, base, "wwof_codegen", compilers, tools["cxx"],
                           prefix, f'out/build/{PRESET}', 0.56, 0.97, "Building the game... {percent}%")
        if not self.exe.exists():
            raise InstallError(tr("The build finished but the game program (wwof) wasn't produced. Click \"Open "
                                  "log\" for details."))
        # The graphics plugin and the SDK's shared libraries beside the program (the game's build copies them;
        # this catches a build that didn't).
        for exe in (self.exe,):
            if not exe.exists():
                continue
            for pattern in (plugin_glob("native"), plugin_glob("xenos"), "librexruntime*.so", "libTracyClient*.so"):
                if any(exe.parent.glob(pattern)):
                    continue
                for cand in (sdk / "lib").glob(pattern):
                    shutil.copy2(cand, exe.parent / cand.name)
                    self.log(f"Copied {cand.name} from the SDK")
        if default_plugin(self.exe) != "native":
            self.log("The native renderer isn't in this SDK; choose Xenos in the launcher.")
        lic = payload_dir() / "licenses"
        if lic.is_dir():
            dest = self.root / "licenses"
            dest.mkdir(parents=True, exist_ok=True)
            for f in lic.glob("*.txt"):
                shutil.copy2(f, dest / f.name)

    def make_launchers(self):
        if not IS_WINDOWS:
            return self.make_launchers_linux()
        bat = self.root / "Play.bat"
        bat.write_text(
            "@echo off\r\n"
            f'start "" /d "{self.exe.parent}" "{self.exe}" --game_data_root "{self.game}" '
            f'--gpu_plugin {default_plugin(self.exe)} --log_file "{self.root / "game.log"}"\r\n', encoding="utf-8")
        icon = self.root / "icon.ico"
        src_icon = resource_dir() / "icon.ico"
        if src_icon.exists():
            shutil.copy2(src_icon, icon)
        # Remember the install so the launcher can find it.
        info = {"root": str(self.root), "exe": str(self.exe), "game": str(self.game)}
        LAUNCHER_HOME.mkdir(parents=True, exist_ok=True)
        (LAUNCHER_HOME / "launcher.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
        # When running as the packaged launcher, keep a copy next to the game and point the shortcut at it,
        # so settings are applied every time. Otherwise the shortcut starts the game directly.
        target, args, wd = self.exe, f'--game_data_root "{self.game}" --gpu_plugin {default_plugin(self.exe)}', self.exe.parent
        if getattr(sys, "frozen", False):
            launcher = self.root / f"{LAUNCHER_EXE_NAME}.exe"
            try:
                if Path(sys.executable).resolve() != launcher.resolve():
                    shutil.copy2(sys.executable, launcher)
                target, args, wd = launcher, "", self.root
            except OSError as e:
                self.log(f"Couldn't copy the launcher next to the game: {english(e)}")
        # The desktop folder Windows actually uses (OneDrive can move it out of %USERPROFILE%\Desktop).
        desktop = desktop_dir()
        # No ':' in a file name: "Wanted: Weapons of Fate.lnk" would make an empty file "Wanted" with the shortcut hidden in an
        # NTFS stream (0.2.0 and earlier: it wouldn't open and had no icon). Remove that leftover if it's ours.
        base, _, stream = APP_NAME.partition(":")
        old = desktop / base
        try:
            if stream and old.is_file() and old.stat().st_size == 0 and os.path.exists(f"{old}:{stream}.lnk"):
                old.unlink()
                self.log(f"Removed the broken shortcut left by an earlier install: {old}")
        except OSError:
            pass
        lnk = desktop / f"{shortcut_name()}.lnk"
        q = lambda p: str(p).replace("'", "''")
        ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{lnk}');"
              "$s.TargetPath='{exe}';$s.Arguments='{args}';"
              "$s.WorkingDirectory='{wd}';{icon}$s.Save()").format(
            lnk=q(lnk), exe=q(target), args=q(args), wd=q(wd),
            icon=f"$s.IconLocation='{q(icon)},0';" if icon.exists() else
                 (f"$s.IconLocation='{q(target)},0';" if str(target).lower().endswith(".exe") else ""))
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], creationflags=NO_WINDOW)
        if r.returncode == 0 and lnk.is_file():
            self.log(f"Desktop shortcut created: {lnk}")
        else:
            self.log(f"Couldn't create the desktop shortcut ({lnk}).")

    def make_launchers_linux(self):
        """Linux: Play.sh, launcher.json, the launcher beside the game, and a menu entry plus a desktop icon
        (freedesktop .desktop files) that start the launcher."""
        sh = self.root / "Play.sh"
        sh.write_text("#!/bin/sh\n"
                      f'cd "{self.exe.parent}" && exec "{self.exe}" --game_data_root "{self.game}" '
                      f'--gpu_plugin {default_plugin(self.exe)} --log_file "{self.root / "game.log"}" "$@"\n',
                      encoding="utf-8")
        sh.chmod(0o755)
        icon = self.root / "icon.png"
        src_icon = resource_dir() / "icon.png"
        if src_icon.exists():
            shutil.copy2(src_icon, icon)
        info = {"root": str(self.root), "exe": str(self.exe), "game": str(self.game)}
        LAUNCHER_HOME.mkdir(parents=True, exist_ok=True)
        (LAUNCHER_HOME / "launcher.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
        target = sh
        if getattr(sys, "frozen", False):
            launcher = self.root / LAUNCHER_EXE_NAME
            try:
                if Path(sys.executable).resolve() != launcher.resolve():
                    shutil.copy2(sys.executable, launcher)
                launcher.chmod(0o755)
                target = launcher
            except OSError as e:
                self.log(f"Couldn't copy the launcher next to the game: {english(e)}")
        entry = ("[Desktop Entry]\nType=Application\n"
                 f"Name={APP_NAME}\nComment=Xbox 360 recompilation (PC port)\n"
                 f'Exec="{target}"\nPath={target.parent}\n'
                 + (f"Icon={icon}\n" if icon.exists() else "") +
                 "Terminal=false\nCategories=Game;\n")
        apps = data_home() / "applications"
        for folder in (apps, desktop_dir()):
            try:
                if folder == apps:
                    folder.mkdir(parents=True, exist_ok=True)
                if not folder.is_dir():
                    continue
                f = folder / "wanted-weapons-of-fate-pc.desktop"
                f.write_text(entry, encoding="utf-8")
                f.chmod(0o755)
                if folder != apps and shutil.which("gio"):
                    # GNOME starts a desktop icon only once it's marked trusted.
                    subprocess.run(["gio", "set", str(f), "metadata::trusted", "true"], capture_output=True)
                self.log(f"Shortcut created: {f}")
            except OSError as e:
                self.log(f"Couldn't create the shortcut in {folder}: {english(e)}")

    def run(self):
        try:
            self.root.mkdir(parents=True, exist_ok=True)
            kind = "Game folder" if game_folder(self.iso) is not None else "ISO"
            self.log(f"--- Install started. {kind}: {self.iso}  Location: {self.root}")
            self.log(f"PC: {hardware_summary()}")
            self.check_space()
            self.extract_game()
            vcvars = self.ensure_vs() if IS_WINDOWS else self.ensure_linux_tools()
            self.ui.put(("progress", 0.40))
            sdk = self.ensure_sdk()
            self.setup_project()
            self.ui.put(("progress", 0.48))
            self.build(vcvars, sdk)
            self.make_launchers()
            self.ui.put(("progress", 1.0))
            self.log("--- Install finished.")
            self.ui.put(("done", str(self.exe), str(self.game), self.disc.edition.id, self.game_language))
        except InstallError as e:
            self.log("ERROR: " + english(e))
            self.ui.put(("error", str(e)))
        except Exception as e:  # unexpected: keep the traceback in the log
            self.log("UNEXPECTED ERROR:\n" + traceback.format_exc())
            self.ui.put(("error", tr("Something unexpected went wrong: {error}\nClick \"Open log\" for details.",
                                     error=e)))


# --------------------------------------------------------------------------
# UI
# --------------------------------------------------------------------------

# The launcher's look (user, 6 Dec): the colours of the user's "WANTED Weapons of Fate RECOMP" artwork, laid out as
# 007's launcher 0.3.0 ("copy the layout of qos", 6 Dec 20:22): the artwork across the top (art/header_L.png in the
# launcher, header_S.png in the installer: the logo on the left, the masked figure in the middle, room on the right;
# PosterHeader), the settings on a lighter card (PANEL) under a row of tabs, and the buttons standing on the rusty
# wall at the bottom (art/ground.png, GroundBar). tools/make_launcher_art.py makes the pictures from
# tools/art/wanted_recomp.png. The logo's gold as the accent (#e9c63e, measured; #f7dc6e for hover and links), the
# artwork's near-black browns for backgrounds, its rusty wall's browns (darkened) for fields and borders, the dust's
# khaki for dim text and the mask's orange eyes (#f26a1f) for warnings. Headings, tabs and Play in Bahnschrift
# (Windows' own condensed face, closest to the logo's lettering). Text on the accent is dark. Without the pictures the
# title is plain text.
TITLE_TEXT = "WANTED: WEAPONS OF FATE"
TITLE_FONT = ("Bahnschrift SemiBold", 26)
HEAD_FONT = "Bahnschrift SemiBold"
ON_ACCENT = "#140e04"
BG, FG, DIM, ACCENT, FIELD = "#0e0b07", "#f2e7d0", "#a9977a", "#e9c63e", "#ffffff"
ACCENT_HOVER = "#f7dc6e"
WARN = "#f26a1f"
TAB_OFF = "#17110a"       # a closed tab: a shade off the background, darker than the card
TAB_OFF_HOVER = "#21190f"
GROUND_TOP, GROUND_BOTTOM = "#342618", "#140e08"  # art/ground.png's gradient, for widgets standing on it
ON_GROUND = "#f2e7d0"     # text and outlines on the ground
ON_GROUND_DIM = "#c9b89a" # quieter text on the ground
GROUND_OFF = "#4a3a28"    # a button on the ground that can't be pressed yet
KNOB = "#f2e7d0"          # a slider's knob outline (007's sliders, 7 Dec)
TROUGH = "#3d2f1e"        # a slider's trough


def language_word(name):
    """A language's name inside a sentence in the installer's language (lower case where that language writes it
    so: "solo in italiano", "uniquement en français")."""
    import launcher_text
    word = tr(name)
    return word.lower() if launcher_text.language() in ("fr", "es", "it") else word


class SlimScrollbar(tk.Canvas):
    """A vertical scroll bar in the launcher's style: a thin grey thumb on the panel's colour, lighter under the
    mouse, blue while dragged; no arrows. Drop-in for ttk.Scrollbar: command=widget.yview, and the widget's
    yscrollcommand=bar.set. A click on the track pages up or down."""

    WIDTH = 12

    def __init__(self, parent, command, bg):
        super().__init__(parent, width=self.WIDTH, bg=bg, highlightthickness=0, bd=0)
        self.command, self.first, self.last = command, 0.0, 1.0
        self.thumb_colour, self.hover, self.dragging = "#5e4628", False, None
        self.thumb = self.create_rectangle(0, 0, 0, 0, width=0)
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Enter>", lambda e: self._hover(True))
        self.bind("<Leave>", lambda e: self._hover(False))
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<ButtonRelease-1>", self._release)

    def set(self, first, last):
        self.first, self.last = float(first), float(last)
        self.draw()

    def draw(self):
        height = max(1, self.winfo_height())
        top = int(self.first * height)
        bottom = max(top + 24, int(self.last * height)) if self.last - self.first < 1 else height
        colour = ACCENT if self.dragging is not None else "#806240" if self.hover else "#5e4628"
        self.coords(self.thumb, 3, top + 2, self.WIDTH - 3, min(height, bottom) - 2)
        self.itemconfigure(self.thumb, fill=colour)

    def _hover(self, on):
        self.hover = on
        self.draw()

    def _press(self, event):
        height = max(1, self.winfo_height())
        y = event.y / height
        if self.first <= y <= self.last:
            self.dragging = y - self.first
        else:
            self.command("scroll", -1 if y < self.first else 1, "pages")
        self.draw()

    def _drag(self, event):
        if self.dragging is not None:
            self.command("moveto", event.y / max(1, self.winfo_height()) - self.dragging)

    def _release(self, _):
        self.dragging = None
        self.draw()


def dropdown(parent, bg, labels, current, choose, width=None):
    """A drop-down in the launcher's toggle-button-group style (user, 27 Nov): a dark field with a thin grey
    border, the chosen label and an arrow; a click opens the list. current() gives the chosen index, choose(i) picks
    one. Up/Down change it and Space/Return open the list when it has focus. width: in characters; without it the
    field takes the width its layout gives it. The returned frame's refresh() shows a change made elsewhere."""
    field, hover, border = "#2a2015", "#3b2d1d", "#5e4628"
    holder = tk.Frame(parent, bg=border, padx=1, pady=1, highlightthickness=1, highlightbackground=bg,
                      highlightcolor=ACCENT_HOVER, takefocus=1)
    face = tk.Label(holder, font=("Segoe UI", 9), bg=field, fg=FG, anchor="w", padx=8, pady=2, cursor="hand2",
                    width=width or 1)
    arrow = tk.Label(holder, text="\u25be", font=("Segoe UI", 9), bg=field, fg=DIM, padx=8, pady=2, cursor="hand2")
    face.pack(side="left", fill="x", expand=True)
    arrow.pack(side="right")

    def refresh():
        i = current()
        face.config(text=labels[i] if 0 <= i < len(labels) else "")

    def pick(i):
        if 0 <= i < len(labels) and i != current():
            choose(i)
        if holder.winfo_exists():
            refresh()

    def open_list(_=None):
        """The list of choices: a borderless window exactly as wide as the field, just below it (above it when it
        wouldn't fit on the screen), the current choice lit. A click picks, a click outside or Escape closes it;
        Up/Down/Return work too."""
        holder.focus_set()
        popup = tk.Toplevel(holder)
        popup.overrideredirect(True)
        popup.attributes("-topmost", True)
        frame = tk.Frame(popup, bg=border, padx=1, pady=1)
        frame.pack(fill="both", expand=True)
        rows, lit_row = [], [current()]

        def paint():
            for j, row in enumerate(rows):
                on = j == lit_row[0]
                row.config(bg=ACCENT if on else field, fg=ON_ACCENT if on else FG)

        def close(_=None):
            if popup.winfo_exists():
                popup.grab_release()
                popup.destroy()
            if holder.winfo_exists():
                holder.focus_set()
            return "break"

        def choose_row(j):
            close()
            pick(j)
            return "break"

        for j, label in enumerate(labels):
            row = tk.Label(frame, text=label, font=("Segoe UI", 9), anchor="w", padx=8, pady=3, cursor="hand2")
            row.pack(fill="x")
            row.bind("<Enter>", lambda _, j=j: (lit_row.__setitem__(0, j), paint()))
            row.bind("<ButtonRelease-1>", lambda _, j=j: choose_row(j))
            rows.append(row)
        paint()

        def outside(event):
            inside = popup.winfo_containing(event.x_root, event.y_root)
            if inside is None or inside.winfo_toplevel() is not popup:
                close()

        def move(step):
            lit_row[0] = max(0, min(len(rows) - 1, lit_row[0] + step))
            paint()
            return "break"

        popup.bind("<Button-1>", outside)
        popup.bind("<Escape>", close)
        popup.bind("<Up>", lambda _: move(-1))
        popup.bind("<Down>", lambda _: move(1))
        popup.bind("<Return>", lambda _: choose_row(lit_row[0]))
        popup.update_idletasks()
        width, height = holder.winfo_width(), popup.winfo_reqheight()
        x, y = holder.winfo_rootx(), holder.winfo_rooty() + holder.winfo_height()
        if y + height > holder.winfo_screenheight():
            y = holder.winfo_rooty() - height
        popup.geometry(f"{width}x{height}+{x}+{y}")
        popup.focus_set()
        popup.grab_set()
        return "break"

    def lit(on):
        for w in (face, arrow):
            w.config(bg=hover if on else field)

    for w in (face, arrow):
        w.bind("<Button-1>", open_list)
        w.bind("<Enter>", lambda _: lit(True))
        w.bind("<Leave>", lambda _: lit(False))
    for key in ("<space>", "<Return>"):
        holder.bind(key, open_list)
    holder.bind("<Up>", lambda _: (pick(current() - 1), "break")[1])
    holder.bind("<Down>", lambda _: (pick(current() + 1), "break")[1])
    holder.refresh = refresh
    refresh()
    return holder


LAUNCHER_HOME = DEFAULT_DIR.parent / "WantedWeaponsOfFatePC"


def start_game(args, cwd, extra_env=None):
    """Start the game fully separate from this (PyInstaller one-file) program.

    A one-file exe unpacks itself into a temporary _MEI folder and points the Windows DLL
    search path and a few environment variables at it. Child processes inherit those, so
    the game could load DLLs from that folder and keep it locked; when the launcher then
    closed, Windows showed "Failed to remove temporary directory". Clear all of that first.
    """
    env = clean_env(extra_env)
    flags = 0
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.kernel32.SetDllDirectoryW(None)
        except Exception:
            pass
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    return subprocess.Popen(args, cwd=str(cwd), env=env, creationflags=flags, close_fds=True,
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, start_new_session=not IS_WINDOWS)


def default_plugin(exe) -> str:
    """The native renderer when its plugin is next to wwof.exe, else ReXGlue's Xenos."""
    return "native" if any(Path(exe).parent.glob(plugin_glob("native"))) else "xenos"


def install_info_path() -> Path:
    """Where the launcher remembers the install (always in %LOCALAPPDATA%)."""
    return LAUNCHER_HOME / "launcher.json"


def setup_style(widget):
    style = ttk.Style(widget)
    style.theme_use("clam")
    style.configure("Bar.Horizontal.TProgressbar", troughcolor="#2a2015", background=ACCENT,
                    bordercolor=BG, lightcolor=ACCENT, darkcolor=ACCENT)


PANEL, UNLIT, UNLIT_HOVER, EDGE = "#1d160d", "#2c2216", "#3d2f1e", "#5e4628"  # PANEL: the card (6 Dec)
# The game's own title in each language, in capitals: only the French release had its own (MobyGames).
GAME_TITLE = {"fr": "WANTED : LES ARMES DU DESTIN"}


def toggle_group(parent, bg, labels, current, choose):
    """The launcher's toggle button group: joined buttons, the current one lit; choose(i) picks one."""
    holder = tk.Frame(parent, bg=EDGE, padx=1, pady=1, highlightthickness=1, highlightbackground=bg,
                      highlightcolor=ACCENT_HOVER, takefocus=1)
    buttons = []
    for i, label in enumerate(labels):
        holder.columnconfigure(i, weight=1, uniform="buttons")
        b = tk.Label(holder, text=label, font=("Segoe UI", 10), width=1, pady=4, cursor="hand2")
        b.grid(row=0, column=i, sticky="nsew", padx=(0, 1) if i < len(labels) - 1 else 0)
        buttons.append(b)

    def draw():
        lit = current()
        for i, b in enumerate(buttons):
            b.config(bg=ACCENT if i == lit else UNLIT, fg=ON_ACCENT if i == lit else DIM)

    def pick(i):
        i = max(0, min(len(buttons) - 1, i))
        if i != current():
            choose(i)
        draw()
        return "break"

    for i, b in enumerate(buttons):
        b.bind("<Button-1>", lambda _, i=i: pick(i))
        b.bind("<Enter>", lambda _, i=i: i != current() and buttons[i].config(bg=UNLIT_HOVER))
        b.bind("<Leave>", lambda _, i=i: i != current() and buttons[i].config(bg=UNLIT))
    holder.bind("<Left>", lambda _: pick(current() - 1))
    holder.bind("<Right>", lambda _: pick(current() + 1))
    draw()
    holder.redraw = draw
    return holder


def flat_button(parent, bg, text, cmd):
    """The launcher's plain button: dark, thin grey border, gold focus outline."""
    holder = tk.Frame(parent, bg=EDGE, padx=1, pady=1, highlightthickness=1, highlightbackground=bg,
                      highlightcolor=ACCENT_HOVER, takefocus=1)
    face = tk.Label(holder, text=text, font=("Segoe UI", 9), bg=UNLIT, fg=FG, padx=12, pady=3, cursor="hand2")
    face.pack(fill="x")
    face.bind("<Enter>", lambda _: face.config(bg=UNLIT_HOVER))
    face.bind("<Leave>", lambda _: face.config(bg=UNLIT))
    face.bind("<ButtonRelease-1>", lambda _: (cmd(), "break")[1])
    for key in ("<space>", "<Return>"):
        holder.bind(key, lambda _: (cmd(), "break")[1])
    return holder


def short_path(path: str, width=70) -> str:
    """A path shortened in the middle to about width characters (Tk labels can't do it themselves)."""
    return path if len(path) <= width else path[:width // 2 - 1] + "…" + path[-(width // 2 - 1):]


class Section(tk.Frame):
    """One section of the install screen's accordion: a header row (chevron, number and name, a tick when done,
    a short summary on the right while closed) and a body shown while it's open. Clicking the header opens it."""

    def __init__(self, parent, number, title, on_open, last=False):
        super().__init__(parent, bg=PANEL)
        self.number, self.title, self.on_open = number, title, on_open
        self.is_open, self.enabled, self.done, self.summary = False, True, False, ""
        self.head = tk.Frame(self, bg=PANEL, cursor="hand2")
        self.head.pack(fill="x", pady=(11, 11))
        self.chev = tk.Label(self.head, font=("Segoe UI", 10), bg=PANEL, fg=ACCENT, width=2, anchor="w")
        self.chev.pack(side="left")
        self.name = tk.Label(self.head, font=("Segoe UI", 11, "bold"), bg=PANEL)
        self.name.pack(side="left")
        self.tick = tk.Label(self.head, font=("Segoe UI", 10), bg=PANEL, fg=ACCENT)
        self.tick.pack(side="left", padx=(8, 0))
        self.sum = tk.Label(self.head, font=("Segoe UI", 9), bg=PANEL, fg=DIM, anchor="e")
        self.sum.pack(side="right", fill="x", expand=True)
        for w in (self.head, self.chev, self.name, self.tick, self.sum):
            w.bind("<Button-1>", lambda _: self.enabled and not self.is_open and self.on_open(self))
        self.body = tk.Frame(self, bg=PANEL)
        self.draw()

    def draw(self):
        self.chev.config(text="▾" if self.is_open else "▸", fg=ACCENT if self.enabled else EDGE)
        self.name.config(text=f"{self.number} {self.title}", fg=FG if self.enabled else EDGE)
        self.tick.config(text="✓" if self.done else "")
        self.sum.config(text="" if self.is_open else self.summary)
        self.head.config(cursor="hand2" if self.enabled and not self.is_open else "")

    def set(self, is_open=None, enabled=None, done=None, summary=None):
        if is_open is not None and is_open != self.is_open:
            self.is_open = is_open
            if is_open:
                self.body.pack(fill="x", padx=(22, 0), pady=(0, 12))
            else:
                self.body.pack_forget()
        if enabled is not None:
            self.enabled = enabled
        if done is not None:
            self.done = done
        if summary is not None:
            self.summary = summary
        self.draw()


class InstallView(tk.Frame):
    """The install screen (user, 4 Dec; mockup: the design canvas "QoS installer: one screen in steps"): one screen,
    an accordion of three sections, one open at a time: 1 Game disc, 2 Install location, 3 Install. First start:
    only the disc is open (the others greyed until a supported disc is read); then Install opens. While installing,
    Install stays open with its log, the others locked. on_installed(exe, game, root, edition, game_language) is
    called after a successful install."""

    def __init__(self, master, on_installed=None, on_back=None, default_dir=None, on_language=None,
                 language_choice="en", iso="", game_language=None):
        """on_language(code, iso, folder, game_language): the installer's language changed because of the disc (the
        launcher draws the screen again in it, keeping what was chosen). No language picker: the installer opens in
        Windows' language (if a supported disc has it, else English) and follows the disc; on the English/French disc
        the English | Français choice in section 1 picks the game's language, and the installer's with it."""
        super().__init__(master, bg=BG)
        import launcher_text
        self.on_installed, self.on_back, self.on_language = on_installed, on_back, on_language
        self.language, self.game_language = language_choice, game_language
        self.q = queue.Queue()
        self.worker = None
        self.exe = self.game = None
        self.disc = None
        self._check_after = None
        self.installing = False

        pad = dict(padx=(34, 32))
        # 007's layout (user, 6 Dec): the artwork at the top, the slogan in the space at the right.
        head = PosterHeader(self, "S")
        head.pack(fill="x")
        head.text_right(32, 112, text=tr("Your disc. One installer. Ready to play."), font=("Segoe UI", 11),
                        fill=DIM, anchor="se", width=230, justify="right")

        self.iso_var = tk.StringVar(value=iso)
        self.dir_var = tk.StringVar(value=str(default_dir or DEFAULT_DIR))
        self.mode = "folder" if iso and Path(iso.strip('" ')).is_dir() else "iso"

        self.panel = tk.Frame(self, bg=PANEL, padx=18, pady=4)
        self.panel.pack(fill="x", pady=(14, 0), **pad)
        self.s_disc = Section(self.panel, 1, tr("Game disc"), self.open_section)
        self.s_dir = Section(self.panel, 2, tr("Install location"), self.open_section)
        self.s_inst = Section(self.panel, 3, tr("Install"), self.open_section, last=True)
        self.sections = [self.s_disc, self.s_dir, self.s_inst]
        for i, sec in enumerate(self.sections):
            sec.pack(fill="x")
            if i < len(self.sections) - 1:
                tk.Frame(self.panel, bg=UNLIT, height=1).pack(fill="x")
        self._build_disc(self.s_disc.body)
        self._build_dir(self.s_dir.body)
        self._build_install(self.s_inst.body)

        # The buttons stand on the rusty wall (user, 6 Dec, 007's layout). Back on the left; Open log and Install on
        # the right, Install last (user, 4 Dec).
        btns = self.btns = GroundBar(self, height=96, rows=(44,))
        # Packed ahead of the steps: when the install log makes them taller than the window, the steps give way, not
        # the ground (user, 7 Dec: the buttons sat on the window's bottom edge; 007's fix of 6 Dec). A little more
        # ground under the buttons too.
        btns.pack(side="bottom", fill="x", before=self.panel)
        on = btns.bg_at(0)
        self.go_btn = tk.Button(btns, text=tr("Install").upper(), command=self.start, font=(HEAD_FONT, 14),
                                bg=ACCENT, fg=ON_ACCENT, activebackground=ACCENT_HOVER, activeforeground=ON_ACCENT,
                                disabledforeground=ON_GROUND_DIM, bd=0, padx=24, pady=6, cursor="hand2")
        btns.add(self.go_btn, side="right", gap=0)
        btns.add(tk.Button(btns, text=tr("Open log"), command=self.open_log, font=("Segoe UI", 11), bd=0, padx=14,
                           pady=6, fg=ON_GROUND, bg=on, activebackground=GROUND_TOP, activeforeground=ON_GROUND,
                           highlightthickness=1, highlightbackground=ON_GROUND_DIM, cursor="hand2"), side="right")
        if on_back:
            self.back_btn = tk.Button(btns, text=tr("Back"), command=on_back, font=("Segoe UI", 11), bd=0, padx=16,
                                      pady=6, fg=ON_GROUND, bg=on, activebackground=GROUND_TOP,
                                      activeforeground=ON_GROUND, highlightthickness=1,
                                      highlightbackground=ON_GROUND_DIM, cursor="hand2")
            btns.add(self.back_btn)

        self.iso_var.trace_add("write", lambda *_: self._disc_changed())
        self._dir_after = None
        self.dir_var.trace_add("write", lambda *_: self._dir_changed())
        self.check_location()
        self.update_sections()
        self.after(100, self.poll)
        if self.iso_var.get():
            self.after(50, self.read_disc)

    # sections -------------------------------------------------------------
    def _build_disc(self, body):
        self.disc_prompt = tk.Label(body, font=("Segoe UI", 9), fg=DIM, bg=PANEL, anchor="w", justify="left")
        self.disc_prompt.pack(fill="x")
        self.mode_group = toggle_group(body, PANEL, [tr("Disc image (.iso)"), tr("Extracted folder")],
                                       lambda: 0 if self.mode == "iso" else 1, self._mode_picked)
        self.mode_group.pack(fill="x", pady=(8, 8))
        row = tk.Frame(body, bg=PANEL)
        row.pack(fill="x")
        left = tk.Frame(row, bg=PANEL)
        left.pack(side="left", fill="x", expand=True)
        self.path_label = tk.Label(left, font=("Segoe UI", 10), fg=FG, bg=PANEL, anchor="w")
        self.path_label.pack(fill="x")
        self.disc_label = tk.Label(left, font=("Segoe UI", 9), fg=DIM, bg=PANEL, anchor="w", justify="left",
                                   wraplength=560)
        self.disc_label.pack(fill="x", pady=(2, 0))
        self.choose_btn = flat_button(row, PANEL, "", self.pick_source)
        self.choose_btn.pack(side="right", anchor="n", padx=(18, 0))
        self.choice_row = tk.Frame(body, bg=PANEL)
        self.choice_row.pack(fill="x", pady=(8, 0))
        self._draw_disc()

    def _build_dir(self, body):
        row = tk.Frame(body, bg=PANEL)
        row.pack(fill="x")
        # The path can be typed (user, 4 Dec: 0.2.9), or picked with Change...; checked as it's typed (check_location).
        self.dir_entry = tk.Entry(row, textvariable=self.dir_var, font=("Segoe UI", 10), fg=FG, bg=UNLIT,
                                  insertbackground=FG, disabledbackground=PANEL, disabledforeground=DIM, relief="flat",
                                  bd=4, highlightthickness=1, highlightbackground=EDGE, highlightcolor=ACCENT_HOVER)
        self.dir_entry.pack(side="left", fill="x", expand=True)
        flat_button(row, PANEL, tr("Change..."), self.pick_dir).pack(side="right", padx=(18, 0))
        self.checks_label = tk.Label(body, font=("Segoe UI", 9), fg=DIM, bg=PANEL, anchor="w", justify="left",
                                     wraplength=600)
        self.checks_label.pack(fill="x", pady=(6, 0))

    def _build_install(self, body):
        note = (tr("The installer reads your ISO and builds the game on this PC. If this PC doesn't "
                   "have Microsoft's C++ build tools yet, it downloads and installs them first "
                   "(Visual Studio Build Tools, several GB; Windows asks for administrator "
                   "permission), so the first install can take a while.") if IS_WINDOWS else
                tr("The installer reads your ISO and builds the game on this PC. It needs Clang, CMake, Ninja and a "
                   "few development libraries: if any are missing, it tells you which packages to install."))
        self.install_note = tk.Label(body, text=note, font=("Segoe UI", 9), fg=DIM, bg=PANEL, wraplength=640,
                                     justify="left", anchor="w")
        self.install_note.pack(fill="x")
        self.status_var = tk.StringVar(value=tr("Ready: click Install."))
        tk.Label(body, textvariable=self.status_var, font=("Segoe UI", 11, "bold"), fg=FG, bg=PANEL,
                 wraplength=640, justify="left", anchor="w").pack(fill="x", pady=(10, 6))
        self.bar = ttk.Progressbar(body, style="Bar.Horizontal.TProgressbar", maximum=1.0)
        self.bar.pack(fill="x")
        self.details_open = False
        self.det_btn = tk.Label(body, text=tr("+ Installation details"), font=("Segoe UI", 9), fg=ACCENT_HOVER,
                                bg=PANEL, cursor="hand2", anchor="w")
        self.det_btn.pack(fill="x", pady=(8, 0))
        self.det_btn.bind("<Button-1>", lambda _: self.toggle_details())
        self.details = tk.Text(body, height=12, bg="#0a0805", fg=DIM, font=("Consolas", 9), bd=0,
                               wrap="none", state="disabled")

    def open_section(self, section):
        for sec in self.sections:
            sec.set(is_open=sec is section)

    def update_sections(self, open_location=False):
        """Enables and ticks the sections from the disc and the location. Once a disc is read the install location
        opens next (user, 4 Dec: don't skip step 2); Install opens while installing."""
        disc_ok = bool(self.disc and self.disc.edition)
        dir_ok = not self.location_problems
        e = self.disc.edition if disc_ok else None
        self.s_disc.set(enabled=not self.installing, done=disc_ok,
                        summary=f"{tr(e.name)} ({e.media_id})" if e else "")
        self.s_dir.set(enabled=disc_ok and not self.installing, done=disc_ok and dir_ok,
                       summary=short_path(self.dir_var.get(), 60))
        self.s_inst.set(enabled=disc_ok, done=False)
        if hasattr(self, "dir_entry"):
            self.dir_entry.config(state="disabled" if self.installing else "normal")
        if not disc_ok:
            self.open_section(self.s_disc)
        elif self.installing:
            self.open_section(self.s_inst)
        elif open_location or not dir_ok:
            self.open_section(self.s_dir)  # the next step, and where a location problem can be fixed
        elif not any(sec.is_open for sec in self.sections):
            self.open_section(self.s_inst)
        ready = disc_ok and dir_ok and not self.installing
        if not self.exe:
            self.go_btn.config(state="normal" if ready else "disabled", bg=ACCENT if ready else GROUND_OFF,
                               cursor="hand2" if ready else "")

    # the disc -------------------------------------------------------------
    def _draw_disc(self):
        first = not self.iso_var.get()
        self.disc_prompt.config(text=tr("Choose your game disc image or folder") if first else
                                tr("Is your game a disc image or a folder you extracted it into?"))
        path = self.iso_var.get().strip('" ')
        self.path_label.config(text=short_path(path) if path else tr("No disc chosen yet"),
                               fg=FG if path else DIM)
        self.choose_btn.winfo_children()[0].config(
            text=tr("Choose ISO...") if self.mode == "iso" else tr("Choose folder..."))
        self.mode_group.redraw()

    def _mode_picked(self, i):
        mode = "iso" if i == 0 else "folder"
        if mode != self.mode:
            self.mode = mode
            path = Path(self.iso_var.get().strip('" ')) if self.iso_var.get() else None
            if path and path.exists() and (path.is_dir()) != (mode == "folder"):
                self.iso_var.set("")  # a path of the other kind is cleared
            self._draw_disc()

    def pick_source(self):
        if self.installing:
            return
        if self.mode == "iso":
            p = filedialog.askopenfilename(title=tr("Choose your game disc image"),
                                           filetypes=[(tr("Disc images"), "*.iso"), (tr("All files"), "*.*")])
        else:
            p = filedialog.askdirectory(title=tr("Choose the folder you extracted the game into (it has default.xex)"))
        if p:
            self.iso_var.set(str(Path(p)))

    def _relabel(self, code, game_language=None):
        if self.on_language:
            self.on_language(code, self.iso_var.get(), self.dir_var.get(), game_language or self.game_language)

    def _disc_changed(self):
        self.disc = None
        self.disc_label.config(text="", fg=DIM)
        for w in self.choice_row.winfo_children():
            w.destroy()
        self._draw_disc()
        self.update_sections()
        if self._check_after:
            self.after_cancel(self._check_after)
        self._check_after = self.after(400, self.read_disc)

    def read_disc(self):
        """Reads the chosen disc's default.xex: shows which disc it is, blocks one that isn't supported, and puts
        the installer in the disc's language. An unexpected error is shown under the disc (and printed), not lost
        in Tk's callback handler."""
        self._check_after = None
        try:
            return self._read_disc()
        except Exception as e:  # noqa: BLE001 - shown to the user instead of vanishing
            import traceback
            traceback.print_exc()
            self.disc_label.config(fg=WARN, text=f"{type(e).__name__}: {e}")

    def _read_disc(self):
        text = self.iso_var.get().strip('" ')
        if not text:
            return
        path = Path(text)
        if not path.exists():
            return
        if path.is_dir() and game_folder(path) is None:
            self.disc_label.config(fg=WARN, text=tr("This folder has no default.xex. Choose the folder you extracted "
                                                    "the game disc into (it has default.xex), or your .iso file."))
            return
        try:
            disc = read_disc(path)
        except (InstallError, OSError) as e:
            self.disc_label.config(fg=WARN, text=str(e))
            self.update_sections()
            return
        if disc.edition is None:
            self.disc_label.config(fg=WARN, text=unsupported_message(disc))
            self.update_sections()
            return
        e = disc.edition
        codes = e.codes
        if self.language not in codes:
            # One language: the installer goes to it. Several: Windows' language if the disc has it, else its first.
            import launcher_text
            sys_code = launcher_text.system_language()
            code = codes[0] if len(codes) == 1 else (sys_code if sys_code in codes else codes[0])
            if self.on_language:
                return self._relabel(code, e.languages[codes.index(code)])
            self.game_language = e.languages[codes.index(code)]  # nothing to rebuild the window: keep its language
        else:
            self.game_language = e.languages[codes.index(self.language)]
        self.disc = disc
        lines = [tr("Disc: {edition} (media ID {id})", edition=tr(e.name), id=e.media_id)]
        if len(e.languages) == 1:
            lines.append(tr("Your disc has the game in {language} only.", language=language_word(e.languages[0])))
        else:
            import launcher_text
            lines.append(tr("The game and the launcher will be in the language you pick here."))
            names = [launcher_text.NATIVE_NAMES.get(editions.language_code(n), n) for n in e.languages]
            toggle_group(self.choice_row, PANEL, names, lambda: e.languages.index(self.game_language),
                         lambda i: not self.installing and self._relabel(codes[i], e.languages[i])
                         ).pack(fill="x")
        self.disc_label.config(fg=DIM, text="\n".join(lines))
        self.update_sections(open_location=True)

    # the location ---------------------------------------------------------
    def _dir_changed(self):
        """The path changed (typed or picked): checked once typing pauses, so every key doesn't probe the drive."""
        if self._dir_after:
            self.after_cancel(self._dir_after)
        self._dir_after = self.after(300, self.check_location)

    def check_location(self):
        """The install location's checks, shown in section 2: the characters the build tools can't take and too
        little free space stop the install; inside another install and a long path are warnings (asked again at
        Install)."""
        self._dir_after = None
        text_path = self.dir_var.get().strip('" ')
        root = Path(text_path)
        lines, problems = [], []
        if not text_path or not root.is_absolute():
            # A typed path that isn't a full one (empty, or no drive): nothing else can be checked yet.
            text = tr("Type a full path, for example {example}", example=str(DEFAULT_DIR))
            self.location_problems = [text]
            self.checks_label.config(text="✗ " + text, fg=WARN)
            if hasattr(self, "s_inst"):
                self.update_sections()
            return
        bad = sorted(set(str(root)) & set("[]*?;#$%!&^`~'"))
        if bad or not str(root).isascii():
            text = tr("The path has characters the build tools can't handle: {characters}",
                      characters=" ".join(bad) if bad else tr("non-English letters"))
            problems.append(text)
            lines.append("✗ " + text)
        else:
            lines.append("✓ " + tr("No special characters in the path"))
        outer = enclosing_install(root)
        lines.append("! " + tr("Inside another install or build folder: {outer}", outer=outer) if outer else
                     "✓ " + tr("Not inside another install or build folder"))
        long_path = IS_WINDOWS and len(str(root)) + BUILD_PATH_EXTRA > MAX_BUILD_PATH
        lines.append("! " + tr("The path is long ({length} characters): the build may fail", length=len(str(root)))
                     if long_path else "✓ " + tr("Path short enough for the build"))
        probe = root
        while not probe.exists() and probe != probe.parent:
            probe = probe.parent
        try:
            free = shutil.disk_usage(probe).free / 1e9
        except OSError:
            free = None
        if free is not None and free < MIN_FREE_GB:
            text = tr("Not enough free space: about {needed} GB needed, {free} GB free", needed=MIN_FREE_GB,
                      free=f"{free:.0f}")
            problems.append(text)
            lines.append("✗ " + text)
        elif free is not None:
            lines.append("✓ " + tr("Enough free space: about {needed} GB needed, {free} GB free", needed=MIN_FREE_GB,
                                    free=f"{free:.0f}"))
        self.location_problems = problems
        self.checks_label.config(text="\n".join(lines), fg=WARN if problems or outer or long_path else DIM)
        if hasattr(self, "s_inst"):
            self.update_sections()

    def pick_dir(self):
        if self.installing:
            return
        p = filedialog.askdirectory(title=tr("Choose install location"))
        if p:
            self.dir_var.set(str(Path(p) / "WantedWeaponsOfFatePC"))

    # install --------------------------------------------------------------
    def busy(self):
        return bool(self.worker and self.worker.is_alive())

    def toggle_details(self):
        self.details_open = not self.details_open
        if self.details_open:
            self.details.pack(fill="x", pady=(6, 0))
            self.det_btn.config(text=tr("- Installation details"))
        else:
            self.details.pack_forget()
            self.det_btn.config(text=tr("+ Installation details"))

    def open_log(self):
        log = Path(self.dir_var.get()) / "install.log"
        if log.exists():
            try:
                open_path(log)
            except OSError as e:
                messagebox.showerror(tr("Log"), str(e))
        else:
            messagebox.showinfo(tr("Log"), tr("There's no install log yet."))

    def start(self):
        if self.exe:
            if self.on_installed:
                return self.on_installed(self.exe, self.game, self.root_dir, self.edition_id, self.installed_language)
            return start_game([self.exe, "--game_data_root", self.game, "--gpu_plugin", default_plugin(self.exe)],
                              Path(self.exe).parent)
        if self._dir_after:  # a path typed just now: check it before installing there
            self.after_cancel(self._dir_after)
            self.check_location()
        if not (self.disc and self.disc.edition) or self.location_problems or self.busy():
            return
        iso = Path(self.iso_var.get().strip('" '))
        root = Path(self.dir_var.get().strip('" '))
        outer = enclosing_install(root)
        if outer is not None and not messagebox.askyesno(
                tr("Install location"),
                tr("This location is inside another install or build folder:\n{outer}\n\nThe game would be built "
                   "in a folder deep inside it, easy to mix up with the one already there. Install into a new, empty "
                   "folder instead, for example {folder}.\n\nInstall here anyway?", outer=outer, folder=DEFAULT_DIR)):
            return
        if IS_WINDOWS and len(str(root)) + BUILD_PATH_EXTRA > MAX_BUILD_PATH and not messagebox.askyesno(
                tr("Install location"),
                tr("This location's path is long ({length} characters). The build makes folders deep inside it, and "
                   "paths that long can make it fail. A shorter location is safer, for example {folder}.\n\nInstall "
                   "here anyway?", length=len(str(root)), folder=DEFAULT_DIR)):
            return
        self.root_dir = root
        self.installing = True
        self.go_btn.config(state="disabled", text=tr("Installing...").upper(), bg=GROUND_OFF, cursor="")
        self.btns.after_idle(self.btns.layout)
        if self.on_back:
            self.back_btn.config(state="disabled")
        self.update_sections()
        self.install_note.pack_forget()
        if not self.details_open:
            self.toggle_details()
        self.bar["value"] = 0
        game_language = self.game_language if self.game_language in self.disc.edition.languages \
            else self.disc.edition.languages[0]
        self.worker = threading.Thread(target=Installer(iso, root, self.q, game_language).run, daemon=True)
        self.worker.start()

    def _finished(self):
        self.installing = False
        if self.on_back:
            self.back_btn.config(state="normal")
        self.update_sections()

    def poll(self):
        try:
            while True:
                msg = self.q.get_nowait()
                kind = msg[0]
                if kind == "log":
                    self.details.config(state="normal")
                    self.details.insert("end", msg[1] + "\n")
                    lines = int(self.details.index("end-1c").split(".")[0])
                    if lines > 3000:
                        self.details.delete("1.0", f"{lines - 3000}.0")
                    self.details.see("end")
                    self.details.config(state="disabled")
                elif kind == "status":
                    self.status_var.set(msg[1])
                elif kind == "progress":
                    self.bar["value"] = msg[1]
                elif kind == "done":
                    self.exe, self.game = msg[1], msg[2]
                    self.edition_id, self.installed_language = msg[3], msg[4]
                    self.status_var.set(tr("Installed! A desktop shortcut was created."))
                    self.go_btn.config(state="normal", text=(tr("Continue") if self.on_installed else tr("Play")).upper(),
                                       bg=ACCENT, cursor="hand2")
                    self.btns.after_idle(self.btns.layout)
                    self._finished()
                elif kind == "error":
                    self.status_var.set(tr("Install stopped. See the message, or click \"Open log\"."))
                    self.go_btn.config(state="normal", text=tr("Install").upper(), bg=ACCENT, cursor="hand2")
                    self.btns.after_idle(self.btns.layout)
                    self._finished()
                    messagebox.showerror(tr("Install stopped"), msg[1])
        except queue.Empty:
            pass
        self.after(100, self.poll)


def dark_title_bar(window):
    """Windows: a black title bar with the launcher's text colour (user, 5 Dec). Dark mode (DWMWA_USE_IMMERSIVE_DARK_MODE,
    20; 19 on Windows 10 before 20H1) works from Windows 10 1809; the exact colours (caption 35, text 36, border 34) from
    Windows 11 and are ignored before. Does nothing elsewhere or if DWM refuses."""
    if not IS_WINDOWS:
        return
    try:
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id()) or window.winfo_id()
        dwm = ctypes.windll.dwmapi

        def put(attribute, value):
            v = ctypes.c_int(value)
            return dwm.DwmSetWindowAttribute(hwnd, attribute, ctypes.byref(v), ctypes.sizeof(v)) == 0

        if not put(20, 1):
            put(19, 1)

        def colorref(hex_colour):  # "#rrggbb" -> 0x00bbggrr
            r, g, b = (int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))
            return r | (g << 8) | (b << 16)

        put(35, 0x000000)  # caption: black
        put(36, colorref(FG))  # title text
        put(34, 0x000000)  # border
    except (AttributeError, OSError, tk.TclError, ValueError):
        pass


_ART = {}


def art(name):
    """A picture from art/ (tools/make_launcher_art.py), loaded once; None when it's missing or Tk can't read it."""
    if name not in _ART:
        try:
            _ART[name] = tk.PhotoImage(file=str(resource_dir() / "art" / name))
        except (tk.TclError, RuntimeError):
            _ART[name] = None
    return _ART[name]


def ground_colour(y, height):
    """The ground's colour at height y of a GroundBar (its gradient), for widgets standing on it: Tk widgets can't be
    see-through, so they take the colour behind them."""
    t = max(0.0, min(1.0, y / max(1, height - 1)))
    a = [int(GROUND_TOP[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(GROUND_BOTTOM[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{int(x + (y2 - x) * t):02x}" for x, y2 in zip(a, b))


class PosterHeader(tk.Canvas):
    """The top of the launcher and installer, laid out as 007's (user, 6 Dec): the artwork (art/header_<size>.png:
    the logo on the left, the figure in the middle). size "L" in the launcher, "S" in the installer. The space at the
    right is the caller's (put() / text_right()): the launcher's language buttons, update notice, PLAY and version, the
    installer's slogan. Without the picture: the title as text."""

    def __init__(self, parent, size="L", height=None):
        import launcher_text
        picture = art(f"header_{size}.png")
        height = height or (picture.height() if picture else (170 if size == "L" else 150))
        super().__init__(parent, height=height, bg=BG, highlightthickness=0, bd=0)
        self.left = 40 if size == "L" else 34
        if picture:
            self.create_image(0, 0, image=picture, anchor="nw")
        else:
            self.create_text(self.left, 36, text=GAME_TITLE.get(launcher_text.language(), TITLE_TEXT), anchor="nw",
                             font=TITLE_FONT, fill=ACCENT)

    def put(self, widget, x, y, anchor="ne"):
        """A widget in the header; x from the right edge when anchor is on the right (ne, e, se)."""
        item = self.create_window(0, y, window=widget, anchor=anchor)
        right = anchor.endswith("e")

        def move(_e=None):
            self.coords(item, self.winfo_width() - x if right else x, y)
        self.bind("<Configure>", move, add="+")
        move()
        return item

    def text_right(self, x, y, **kw):
        """Text at x from the right edge; it follows the edge when the window is resized."""
        item = self.create_text(max(0, self.winfo_width() - x), y, anchor=kw.pop("anchor", "ne"), **kw)
        self.bind("<Configure>", lambda e: self.coords(item, e.width - x, y), add="+")
        return item


class GroundBar(tk.Canvas):
    """The bottom of the launcher and installer: the rusty wall (art/ground.png), the buttons standing on it.
    add(widget, side, row): left-hand widgets go left to right, right-hand ones right to left; rows are the lines of
    the bar. Widgets take the ground's colour behind them (bg_at). From 007's launcher (6 Dec)."""

    PAD = 34

    def __init__(self, parent, height=108, rows=(38, 84)):
        super().__init__(parent, height=height, bg=GROUND_BOTTOM, highlightthickness=0, bd=0)
        self.rows = rows
        self.items = []  # (item, widget, side, row, gap)
        ground = art("ground.png")
        if ground:
            self.create_image(0, 0, image=ground, anchor="nw")
        else:
            self.configure(bg=GROUND_TOP)
        self.bind("<Configure>", lambda _e: self.layout())

    def bg_at(self, row):
        ground = art("ground.png")
        return ground_colour(self.rows[row], ground.height() if ground else int(self["height"]))

    def add(self, widget, side="left", row=0, gap=10):
        item = self.create_window(0, self.rows[row], window=widget, anchor="w" if side == "left" else "e")
        self.items.append((item, widget, side, row, gap))
        self.after_idle(self.layout)
        return item

    def add_text(self, side="left", row=1, gap=10, **kw):
        """Text standing on the ground (no box around it). Returns the item; change it with itemconfigure."""
        item = self.create_text(0, self.rows[row], anchor="w" if side == "left" else "e", **kw)
        self.items.append((item, None, side, row, gap))
        self.after_idle(self.layout)
        return item

    def layout(self):
        width = self.winfo_width()
        if width <= 1:
            return
        x = {(side, row): (self.PAD if side == "left" else width - self.PAD) for _, _, side, row, _ in self.items}
        for item, widget, side, row, gap in self.items:
            if widget is not None:
                w = widget.winfo_reqwidth()
            else:
                box = self.bbox(item)
                w = box[2] - box[0] if box else 0
            key = (side, row)
            self.coords(item, x[key], self.rows[row])
            x[key] += (w + gap) if side == "left" else -(w + gap)

    def row_width(self, side, row):
        """How wide the widgets and text on one side of a row are, with their gaps."""
        total = 0
        for item, widget, s_, r, gap in self.items:
            if s_ == side and r == row:
                if widget is not None:
                    total += widget.winfo_reqwidth() + gap
                else:
                    box = self.bbox(item)
                    total += (box[2] - box[0] if box else 0) + gap
        return total


def make_root(title):
    root = tk.Tk()
    root.title(title)
    root.configure(bg=BG)
    icon = resource_dir() / "icon.ico"
    png = resource_dir() / "icon.png"  # Linux: Tk takes window icons as pictures, not .ico files
    try:
        if IS_WINDOWS and icon.exists():
            root.iconbitmap(default=str(icon))
        elif png.exists():
            root.iconphoto(True, tk.PhotoImage(file=str(png)))
    except tk.TclError:
        pass
    setup_style(root)
    dark_title_bar(root)
    # Windows 10 paints the bar only on the next frame change: once more when the window first shows.
    root.bind("<Map>", lambda e: (dark_title_bar(root), root.unbind("<Map>")) if e.widget is root else None, add="+")
    return root


if __name__ == "__main__":
    r = make_root(f"{APP_NAME} - Install & Play")
    r.geometry("760x720")
    import launcher_text

    def show(language=None, iso="", folder=None, game_language=None):
        """The install view, rebuilt in the disc's language when the disc changes it (as the launcher does)."""
        for w in r.winfo_children():
            w.destroy()
        if language:
            launcher_text.set_language(language)
        v = InstallView(r, on_language=lambda code, iso_, folder_, game: show(code, iso_, folder_, game),
                        language_choice=launcher_text.language(), iso=iso, game_language=game_language)
        if folder:
            v.dir_var.set(folder)
        v.pack(fill="both", expand=True)

    start = launcher_text.system_language()  # Windows' language if a supported disc has it, else English
    show(start if start in editions.installer_codes(supported_editions()) else "en")
    r.mainloop()
