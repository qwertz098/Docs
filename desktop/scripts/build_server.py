#!/usr/bin/env python3
"""Builds the Docs server the desktop app starts for "only this computer" (desktop/src-tauri/server, shipped as a
resource of the app and updated with it):

    server/python/      a relocatable CPython (python-build-standalone, install_only) with the backend's packages
    server/app/         backend/app
    server/web/         the built web app (frontend/dist)
    server/tesseract/   Windows only: tesseract.exe with the DLLs it needs and tessdata deu+eng (--tesseract-dir)
    server/BUNDLE.json  what is inside (versions, components, licences) – read by scripts/desktop_licenses.py

    python3 desktop/scripts/build_server.py --python-archive <url or .tar.gz> [--pip-platform TAG] [--tesseract-dir DIR]
    python3 desktop/scripts/build_server.py --system-python      # development only: a venv of this Python (not relocatable)

Licences: Python packages are the ones of backend/requirements.txt (checked by scripts/check_licenses.py). From the
Python distribution, modules that link libraries outside the allowed licences are removed (Tcl/Tk, curses, dbm/gdbm,
readline, bz2 – bzip2's licence is not on the list); the build fails if one of them is built into the interpreter
itself and is GPL (GNU readline, gdbm). Tesseract for Windows is a separate program; every DLL it needs must be in
TESSERACT_DLLS with its licence, an unknown one fails the build."""
import argparse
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
GPL_IF_BUILTIN = {"readline", "_gdbm"}
REMOVE_DIRS = ["test", "idlelib", "tkinter", "turtledemo", "ensurepip", "lib2to3", "pydoc_data", "__phello__"]

# Libraries the remaining modules link (python-build-standalone builds them in): component -> licence.
PYTHON_COMPONENTS = {
    "CPython": "PSF-2.0", "OpenSSL (_ssl, _hashlib)": "Apache-2.0", "SQLite (_sqlite3)": "blessing (public domain)",
    "libffi (_ctypes)": "MIT", "zlib": "Zlib", "xz/liblzma (_lzma)": "0BSD", "expat (pyexpat)": "MIT",
    "mpdecimal (_decimal)": "BSD-2-Clause", "libuuid (_uuid)": "BSD-3-Clause", "HACL* (hashlib)": "MIT OR Apache-2.0",
}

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


def install_packages(out: Path, pip_platform: str | None, version: str | None) -> None:
    req = ROOT / "backend" / "requirements.txt"
    if pip_platform:  # another architecture that cannot run here: wheels only, with this machine's pip
        cmd = [sys.executable, "-m", "pip", "install", "--no-cache-dir", "--only-binary=:all:", "--platform", pip_platform,
               "--python-version", version or "313", "--implementation", "cp", "--target", str(site_packages(out)), "-r", str(req)]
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
    for d in ("include", "share", "tcl", "lib/tcl8", "lib/tk8.6", "lib/tcl8.6", "lib/itcl4", "lib/thread2"):
        for p in (out / "python").glob(d + "*"):
            shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink()
    dynload = [lib / "lib-dynload", out / "python" / "DLLs"]
    for folder in dynload:
        if not folder.is_dir():
            continue
        for f in folder.iterdir():
            mod = f.name.split(".")[0]
            if mod in REMOVE_MODULES or re.match(r"^(tcl|tk)\d", f.name, re.I):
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


def audit_python(out: Path, native: bool) -> dict:
    """Which of the removed modules are built into the interpreter (cannot be removed); GPL ones fail the build."""
    info = {"builtin": [], "readline": None}
    if not native:
        return info
    code = ("import sys,json\nb=sorted(set(sys.builtin_module_names))\nr=None\ntry:\n import readline\n r=readline.__doc__\n"
            "except Exception: pass\nprint(json.dumps({'builtin':b,'readline':r,'version':sys.version}))")
    res = json.loads(subprocess.run([str(python_exe(out)), "-I", "-c", code], capture_output=True, text=True, check=True).stdout)
    built = [m for m in REMOVE_MODULES if m in res["builtin"]]
    info.update(builtin=built, readline=res["readline"], version=res["version"])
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
    ap.add_argument("--python-archive", help="python-build-standalone *-install_only.tar.gz (URL or file)")
    ap.add_argument("--pip-platform", help="wheel platform tag when the target architecture differs from this machine")
    ap.add_argument("--python-version", help="with --pip-platform: e.g. 313")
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
            safe_extract(archive, out)  # creates out/python
            meta["python"] = {"source": a.python_archive.rsplit("/", 1)[-1], "components": PYTHON_COMPONENTS}
        install_packages(out, a.pip_platform, a.python_version)
    meta["python"]["audit"] = audit_python(out, native=not a.pip_platform)
    removed = prune_python(out)
    meta["removed_modules"] = {m: REMOVE_MODULES[m.split(".")[0]] for m in removed}
    shutil.copytree(ROOT / "backend" / "app", out / "app", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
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
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    log(f"done: {out} ({size / 1e6:.0f} MB); removed modules: {', '.join(removed) or 'none'}")


if __name__ == "__main__":
    main()
