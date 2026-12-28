#!/usr/bin/env python3
"""Builds the Docs server the desktop app starts for "only this computer" (desktop/src-tauri/server, shipped as a
resource of the app and updated with it):

    server/python/      a relocatable CPython (python-build-standalone, install_only_stripped) with the backend's packages
    server/app/         backend/app
    server/skills/docs/ the agent skill (skills/docs), served over MCP and REST (backend/app/skill.py)
    server/web/         the built web app (frontend/dist)
    server/tesseract/   Windows only: tesseract.exe with the DLLs it needs and tessdata deu+eng (--tesseract-dir)
    server/BUNDLE.json  what is inside (versions, components, licences) – read by scripts/desktop_licenses.py

    python3 desktop/scripts/build_server.py --python-archive <url or .tar.gz> --python-sha256 <hex> [--pip-platform TAG]
                                            [--tesseract-dir DIR]
    python3 desktop/scripts/build_server.py --system-python      # development only: a venv of this Python (not relocatable)

Licences: Python packages are the ones of backend/requirements.txt (checked by scripts/check_licenses.py). A
requirement from a git URL (the suite's shared e-invoice reader werkbank-einvoice, pure Python) is first built into a
wheel with this machine's Python and git (vcs_wheels); the bundle installs that wheel, so --pip-platform (wheels only)
works for it too and the bundled Python needs neither git nor a build backend. From the
Python distribution, modules that link libraries outside the allowed licences are removed (Tcl/Tk, curses, dbm/gdbm,
readline, bz2 – bzip2's licence is not on the list); the build fails if one of them is built into the interpreter
itself and is GPL (GNU readline, gdbm). Which libraries are inside is read from the archive itself (fourth review):
the extension modules left after pruning and the modules built into the interpreter are mapped to their libraries
(MODULE_COMPONENTS); a shared library in the distribution that is not known fails the build. Tesseract for Windows is a
separate program; every DLL it needs must be in TESSERACT_DLLS with its licence, an unknown one fails the build.
Downloads are pinned: the archive's SHA-256 is checked (--python-sha256) before anything is extracted. The
install_only_stripped archives (owner 2026-12-12: „Python kleiner“) hold the same files as install_only, without debug
symbols (Windows: without the .pdb files), so pruning and the audit are the same."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "desktop" / "src-tauri" / "server"

# Extension modules that link libraries outside the allowed licences: removed from the distribution.
REMOVE_MODULES = {
    "_tkinter": "Tcl/Tk (TCL licence) – no GUI in the server",
    "_curses": "ncurses – not needed", "_curses_panel": "ncurses – not needed",
    "readline": "line editing (GNU readline is GPL) – not needed",
    "_dbm": "dbm (Berkeley DB / gdbm) – not needed", "_gdbm": "GNU gdbm (GPL) – not needed",
    "_bz2": "bzip2 (licence bzip2-1.0.6, not on the allowed list) – Docs does not need .bz2",
}
TCL_LIBRARY = re.compile(r"^((tcl|tk)\d|libtommath)", re.I)  # the DLLs of _tkinter on Windows (libtommath: Tcl 9 only)
GPL_IF_BUILTIN = {"readline", "_gdbm"}
REMOVE_DIRS = ["test", "idlelib", "tkinter", "turtledemo", "ensurepip", "lib2to3", "pydoc_data", "__phello__"]

# Libraries the modules link (python-build-standalone builds them in): module -> (component, licence). Which of them a
# bundle holds is read from the archive (components_of); PYTHON_COMPONENTS is every one that can be there.
MODULE_COMPONENTS = {
    "_ssl": ("OpenSSL", "Apache-2.0"), "_hashlib": ("OpenSSL", "Apache-2.0"),
    "_sqlite3": ("SQLite", "blessing (public domain)"), "_ctypes": ("libffi", "MIT"), "zlib": ("zlib", "Zlib"),
    "_lzma": ("xz/liblzma", "0BSD"), "pyexpat": ("expat", "MIT"), "_elementtree": ("expat", "MIT"),
    "_decimal": ("mpdecimal", "BSD-2-Clause"), "_uuid": ("libuuid", "BSD-3-Clause"),
    "_blake2": ("HACL*", "MIT OR Apache-2.0"), "_hmac": ("HACL*", "MIT OR Apache-2.0"), "_sha2": ("HACL*", "MIT OR Apache-2.0"),
    "_md5": ("HACL*", "MIT OR Apache-2.0"), "_sha1": ("HACL*", "MIT OR Apache-2.0"), "_sha3": ("HACL*", "MIT OR Apache-2.0"),
    "_zstd": ("zstd", "BSD-3-Clause"),  # compression.zstd (Python 3.14+); zstd is BSD-3-Clause OR GPL-2.0, used as BSD
    # built into some interpreters (cannot be removed, audit_python notes them)
    "_bz2": ("bzip2", "bzip2-1.0.6"), "_curses": ("ncurses", "X11 (MIT-style)"), "readline": ("libedit", "BSD-3-Clause"),
}
PYTHON_COMPONENTS = {"CPython": "PSF-2.0", **{c: lic for c, lic in MODULE_COMPONENTS.values()}}
# Shared libraries a python-build-standalone distribution may carry next to the interpreter (after pruning).
KNOWN_SHARED = re.compile(r"^(libpython3|python3|vcruntime|libcrypto|libssl|sqlite3|libffi|zlib|liblzma|libexpat|_|"
                          r"select|unicodedata|winsound|pyexpat)", re.I)

# Tesseract for Windows (UB Mannheim build, MSYS2 libraries): DLL name prefix -> (package, licence). Tesseract runs
# as a separate program (Docs calls tesseract.exe); GPL/LGPL parts are listed with where their sources are.
TESSERACT_DLLS = {
    "libtesseract": ("tesseract", "Apache-2.0"), "libleptonica": ("leptonica", "BSD-2-Clause"),
    "liblept": ("leptonica", "BSD-2-Clause"), "libarchive": ("libarchive", "BSD-2-Clause"),
    "libcurl": ("curl", "curl"), "libgcc_s": ("gcc-libs", "GPL-3.0-or-later WITH GCC-exception-3.1"),
    "libstdc++": ("gcc-libs", "GPL-3.0-or-later WITH GCC-exception-3.1"), "libgomp": ("gcc-libs", "GPL-3.0-or-later WITH GCC-exception-3.1"),
    "libwinpthread": ("winpthreads", "MIT AND BSD-3-Clause"), "zlib1": ("zlib", "Zlib"), "libpng16": ("libpng", "libpng-2.0"),
    "libjpeg": ("libjpeg-turbo", "IJG AND BSD-3-Clause AND Zlib"), "libturbojpeg": ("libjpeg-turbo", "IJG AND BSD-3-Clause AND Zlib"),
    "libtiff": ("libtiff", "libtiff"), "libwebp": ("libwebp", "BSD-3-Clause"), "libsharpyuv": ("libwebp", "BSD-3-Clause"),
    "libopenjp2": ("openjpeg", "BSD-2-Clause"), "libgif": ("giflib", "MIT"), "libzstd": ("zstd", "BSD-3-Clause"),
    "liblzma": ("xz", "0BSD"), "liblz4": ("lz4", "BSD-2-Clause"), "libbz2": ("bzip2", "bzip2-1.0.6"),
    "libdeflate": ("libdeflate", "MIT"), "libLerc": ("lerc", "Apache-2.0"), "libjbig": ("jbigkit", "GPL-2.0-or-later"),
    "libcrypto": ("openssl", "Apache-2.0"), "libssl": ("openssl", "Apache-2.0"), "libssh2": ("libssh2", "BSD-3-Clause"),
    "libnghttp2": ("nghttp2", "MIT"), "libnghttp3": ("nghttp3", "MIT"), "libngtcp2": ("ngtcp2", "MIT"),
    "libbrotli": ("brotli", "MIT"), "libpsl": ("libpsl", "MIT"), "libidn2": ("libidn2", "LGPL-3.0-or-later OR GPL-2.0-or-later"),
    "libunistring": ("libunistring", "LGPL-3.0-or-later OR GPL-2.0-or-later"), "libiconv": ("libiconv", "LGPL-2.1-or-later"),
    "libintl": ("gettext", "LGPL-2.1-or-later"), "libicu": ("icu", "Unicode-3.0"), "libexpat": ("expat", "MIT"),
    "libxml2": ("libxml2", "MIT"), "libb2": ("libb2", "CC0-1.0"), "libsystre": ("libsystre", "BSD-2-Clause"),
    "libtre": ("tre", "BSD-2-Clause"),
}
WINDOWS_SYSTEM_DLLS = re.compile(r"^(api-ms-|ext-ms-|kernel32|user32|gdi32|advapi32|ws2_32|shell32|ole32|oleaut32|msvcrt|ucrtbase|"
                                 r"vcruntime|bcrypt|crypt32|secur32|wldap32|normaliz|rpcrt4|shlwapi|comdlg32|comctl32|winmm|"
                                 r"iphlpapi|userenv|ntdll|dnsapi|wsock32|imm32|version|setupapi|cfgmgr32|dbghelp|psapi)", re.I)


def components_of(modules: set[str]) -> dict[str, str]:
    """The libraries inside, from the modules the bundle really has (extension files and built-in modules)."""
    out = {"CPython": "PSF-2.0"}
    for m in sorted(modules):
        if m in MODULE_COMPONENTS:
            name, lic = MODULE_COMPONENTS[m]
            out[name] = lic
    return out


def present_modules(out: Path, builtin: list[str]) -> set[str]:
    mods = set(builtin)
    for folder in (stdlib(out) / "lib-dynload", out / "python" / "DLLs"):
        if folder.is_dir():
            mods |= {f.name.split(".")[0] for f in folder.iterdir() if f.suffix in (".so", ".pyd")}
    return mods


def unknown_libraries(out: Path) -> list[str]:
    """Shared libraries of the distribution (not of the wheels) that are neither the interpreter nor a known part."""
    roots = [out / "python" / "lib", out / "python", out / "python" / "DLLs"]
    found = []
    for r in roots:
        if not r.is_dir():
            continue
        for f in r.iterdir():
            if f.is_file() and re.search(r"\.(so(\.\d+)*|dylib|dll)$", f.name, re.I) and not KNOWN_SHARED.match(f.name):
                found.append(f.name)
    return sorted(found)


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def log(msg: str) -> None:
    print(f"[build_server] {msg}", flush=True)


def fetch(src: str, dest: Path) -> Path:
    if re.match(r"https?://", src):
        target = dest / src.rsplit("/", 1)[-1].split("?")[0]
        log(f"download {src}")
        with urllib.request.urlopen(src) as r, open(target, "wb") as f:  # noqa: S310  (fixed https URL from the workflow)
            shutil.copyfileobj(r, f)
        return target
    return Path(src)


def safe_extract(archive: Path, dest: Path) -> None:
    with tarfile.open(archive) as t:
        t.extractall(dest, filter="data")


def python_exe(out: Path) -> Path:
    return out / "python" / ("python.exe" if os.name == "nt" or (out / "python" / "python.exe").exists() else "bin/python3")


def site_packages(out: Path) -> Path:
    if (out / "python" / "Lib").is_dir():  # Windows layout
        return out / "python" / "Lib" / "site-packages"
    return next((out / "python" / "lib").glob("python3.*")) / "site-packages"


def stdlib(out: Path) -> Path:
    if (out / "python" / "Lib").is_dir():
        return out / "python" / "Lib"
    return next((out / "python" / "lib").glob("python3.*"))


def bundled_version(out: Path) -> str:
    """The bundled CPython's version as pip wants it (e.g. "315"): from lib/python3.X, or python3XX.dll on Windows."""
    if (out / "python" / "Lib").is_dir():
        dll = next((m for f in (out / "python").glob("python3*.dll") if (m := re.fullmatch(r"python(3\d+)\.dll", f.name, re.I))), None)
        if not dll:
            raise SystemExit("the bundled Python has no python3XX.dll: pass --python-version")
        return dll.group(1)
    return stdlib(out).name.removeprefix("python").replace(".", "")


def vcs_wheels(requirements: Path, dest: Path) -> tuple[Path, list[str]]:
    """backend/requirements.txt with every `name @ git+…` line replaced by a wheel built here from that source (pure
    Python only: a wheel for one platform would not fit another target); (the new requirements file, the wheels)."""
    lines, built = [], []
    for line in requirements.read_text().splitlines():
        spec = line.split("#")[0].strip()
        if " @ git+" not in spec:
            lines.append(line)
            continue
        name = spec.split("@", 1)[0].strip()
        wheels = dest / "wheels" / name
        wheels.mkdir(parents=True, exist_ok=True)
        cmd = [sys.executable, "-m", "pip", "wheel", "--no-deps", "--no-cache-dir", "--wheel-dir", str(wheels), spec]
        log(" ".join(cmd))
        subprocess.run(cmd, check=True)
        found = sorted(wheels.glob("*.whl"))
        if len(found) != 1 or not found[0].name.endswith("-py3-none-any.whl"):
            raise SystemExit(f"{name}: expected one pure-Python wheel, got {[f.name for f in found]}")
        lines.append(f"{name} @ {found[0].resolve().as_uri()}")
        built.append(found[0].name)
    out = dest / "requirements.txt"
    out.write_text("\n".join(lines) + "\n")
    return out, built


def install_packages(out: Path, pip_platform: str | None, version: str | None, req: Path) -> None:
    if pip_platform:  # another architecture that cannot run here: wheels only, with this machine's pip
        cmd = [sys.executable, "-m", "pip", "install", "--no-cache-dir", "--only-binary=:all:", "--platform", pip_platform,
               "--python-version", version or bundled_version(out), "--implementation", "cp", "--target", str(site_packages(out)), "-r", str(req)]
    else:
        cmd = [str(python_exe(out)), "-m", "pip", "install", "--no-cache-dir", "--no-warn-script-location", "-r", str(req)]
    log(" ".join(cmd))
    subprocess.run(cmd, check=True)


def prune_python(out: Path) -> list[str]:
    removed = []
    lib = stdlib(out)
    for d in REMOVE_DIRS:
        p = lib / d
        if p.exists():
            shutil.rmtree(p)
    for d in ("include", "share", "tcl", "lib/tcl8", "lib/tk8.6", "lib/tcl8.6", "lib/tcl9", "lib/tk9", "lib/itcl4", "lib/thread2",
              "lib/thread3", "lib/libtcl", "lib/libtk", "lib/tdbc", "lib/sqlite3.",
              "lib/libncurses"):  # ncurses: only for _curses and readline, which are removed (Linux, Python 3.15)
        for p in (out / "python").glob(d + "*"):
            shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink()
    dynload = [lib / "lib-dynload", out / "python" / "DLLs"]
    for folder in dynload:
        if not folder.is_dir():
            continue
        for f in folder.iterdir():
            mod = f.name.split(".")[0]
            if mod in REMOVE_MODULES or TCL_LIBRARY.match(f.name):
                f.unlink()
                removed.append(f.name)
    for name in ("pip", "setuptools", "wheel"):  # build tools, not needed at run time
        for p in site_packages(out).glob(f"{name}*"):
            shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink()
    for p in out.rglob("__pycache__"):
        shutil.rmtree(p, ignore_errors=True)
    for p in site_packages(out).rglob("tests"):
        if p.is_dir() and (p.parent / "__init__.py").exists():
            shutil.rmtree(p, ignore_errors=True)
    return removed


def removal_reason(name: str) -> str:
    return REMOVE_MODULES["_tkinter" if TCL_LIBRARY.match(name) else name.split(".")[0]]


def audit_python(out: Path, native: bool) -> dict:
    """Which of the removed modules are built into the interpreter (cannot be removed); GPL ones fail the build."""
    info: dict = {"builtin": [], "builtin_all": [], "readline": None}
    if not native:
        return info
    code = ("import sys,json\nb=sorted(set(sys.builtin_module_names))\nr=None\ntry:\n import readline\n r=readline.__doc__\n"
            "except Exception: pass\nprint(json.dumps({'builtin':b,'readline':r,'version':sys.version}))")
    res = json.loads(subprocess.run([str(python_exe(out)), "-I", "-c", code], capture_output=True, text=True, check=True).stdout)
    built = [m for m in REMOVE_MODULES if m in res["builtin"]]
    info.update(builtin=built, builtin_all=res["builtin"], readline=res["readline"], version=res["version"])
    for m in built:
        if m in GPL_IF_BUILTIN and not (m == "readline" and "libedit" in (res["readline"] or "")):
            raise SystemExit(f"{m} is built into this Python and links a GPL library: use another python-build-standalone build")
    if built:
        log(f"note: built into the interpreter (cannot be removed, not GPL): {', '.join(built)}")
    return info


def dll_deps(path: Path) -> list[str]:
    import pefile  # build tool only (MIT); pip install pefile
    pe = pefile.PE(str(path), fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
    return [e.dll.decode() for e in getattr(pe, "DIRECTORY_ENTRY_IMPORT", [])]


def copy_tesseract(src: Path, out: Path) -> list[dict]:
    """tesseract.exe, exactly the DLLs it loads (recursively), tessdata deu+eng; every DLL with its licence."""
    dest = out / "tesseract"
    (dest / "tessdata").mkdir(parents=True)
    have = {p.name.lower(): p for p in src.rglob("*.dll")}
    todo, seen, components = ["tesseract.exe"], set(), []
    shutil.copy2(src / "tesseract.exe", dest / "tesseract.exe")
    while todo:
        name = todo.pop()
        f = src / name if name == "tesseract.exe" else have.get(name.lower())
        for dep in dll_deps(f):
            key = dep.lower()
            if key in seen or WINDOWS_SYSTEM_DLLS.match(dep):
                continue
            seen.add(key)
            if key not in have:
                raise SystemExit(f"tesseract needs {dep}, which is not in {src}")
            prefix = next((p for p in TESSERACT_DLLS if key.startswith(p.lower())), None)
            if prefix is None:
                raise SystemExit(f"{dep}: unknown licence – add it to TESSERACT_DLLS after checking it")
            pkg, lic = TESSERACT_DLLS[prefix]
            shutil.copy2(have[key], dest / have[key].name)
            components.append({"file": have[key].name, "package": pkg, "licence": lic})
            todo.append(have[key].name)
    for lang in ("deu", "eng", "osd"):
        f = next(src.rglob(f"{lang}.traineddata"), None)
        if f is None and lang != "osd":
            raise SystemExit(f"{lang}.traineddata missing in {src}")
        if f is not None:
            shutil.copy2(f, dest / "tessdata" / f.name)
    return sorted(components, key=lambda c: c["file"])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--python-archive", help="python-build-standalone *-install_only_stripped.tar.gz (URL or file)")
    ap.add_argument("--python-sha256", help="SHA-256 the archive must have (pinned in the workflow)")
    ap.add_argument("--pip-platform", help="wheel platform tag when the target architecture differs from this machine")
    ap.add_argument("--python-version", help="with --pip-platform: e.g. 315 (default: the bundled Python's)")
    ap.add_argument("--system-python", action="store_true", help="development only: a venv of this Python, not relocatable")
    ap.add_argument("--tesseract-dir", help="Windows: an extracted Tesseract (tesseract.exe, DLLs, tessdata)")
    ap.add_argument("--web", default=str(ROOT / "frontend" / "dist"), help="the built web app")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    out = Path(a.out)
    if not (Path(a.web) / "index.html").exists():
        raise SystemExit(f"{a.web} has no index.html: build the web app first (cd frontend && npm ci && npm run build)")
    for p in out.iterdir() if out.exists() else []:
        if p.name != ".gitkeep":
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    out.mkdir(parents=True, exist_ok=True)
    meta: dict = {"python": {}, "removed_modules": {}, "tesseract": None}
    with tempfile.TemporaryDirectory() as tmp:
        if a.system_python:
            subprocess.run([sys.executable, "-m", "venv", "--copies", str(out / "python")], check=True)
            meta["python"] = {"source": "venv of the build machine's Python (development only, not relocatable)"}
        else:
            if not a.python_archive:
                raise SystemExit("--python-archive is needed (or --system-python for a development build)")
            archive = fetch(a.python_archive, Path(tmp))
            got = sha256_of(archive)
            if a.python_sha256 and got != a.python_sha256.lower():
                raise SystemExit(f"{archive.name}: SHA-256 {got} is not the pinned {a.python_sha256}")
            if not a.python_sha256:
                log("warning: no --python-sha256: the archive is not checked (development only)")
            safe_extract(archive, out)  # creates out/python
            meta["python"] = {"source": a.python_archive.rsplit("/", 1)[-1], "sha256": got}
        req, meta["vcs_wheels"] = vcs_wheels(ROOT / "backend" / "requirements.txt", Path(tmp))
        install_packages(out, a.pip_platform, a.python_version, req)
    meta["python"]["audit"] = audit_python(out, native=not a.pip_platform)
    removed = prune_python(out)
    if not a.system_python:
        unknown = unknown_libraries(out)
        if unknown:
            raise SystemExit(f"libraries in the Python distribution with unknown licence: {', '.join(unknown)} – check them and "
                             "add them to MODULE_COMPONENTS/KNOWN_SHARED")
        meta["python"]["components"] = components_of(present_modules(out, meta["python"]["audit"].get("builtin_all", [])))
    meta["removed_modules"] = {m: removal_reason(m) for m in removed}
    shutil.copytree(ROOT / "backend" / "app", out / "app", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copytree(ROOT / "skills" / "docs", out / "skills" / "docs")
    shutil.copytree(a.web, out / "web")
    if a.tesseract_dir:
        meta["tesseract"] = {"source": "UB Mannheim build of Tesseract (MSYS2 libraries); sources: "
                                       "https://github.com/tesseract-ocr/tesseract, https://packages.msys2.org/",
                             "languages": ["deu", "eng"], "dlls": copy_tesseract(Path(a.tesseract_dir), out)}
    if not a.pip_platform and not a.system_python:
        subprocess.run([str(python_exe(out)), "-I", "-m", "compileall", "-q", "-j", "0", str(out / "app"), str(site_packages(out))],
                       check=False)
    meta["requirements"] = (ROOT / "backend" / "requirements.txt").read_text()
    (out / "BUNDLE.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n")
    size = sum(f.lstat().st_size for f in out.rglob("*") if f.is_file() and not f.is_symlink())  # a link counts once
    log(f"done: {out} ({size / 1e6:.0f} MB); removed modules: {', '.join(removed) or 'none'}")


if __name__ == "__main__":
    main()
