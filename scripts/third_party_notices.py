#!/usr/bin/env python3
"""Writes THIRD_PARTY_NOTICES: every third-party component that ships with Docs, its licence, its copyright line and
the licence texts (each different text once).

    backend/.venv/bin/python scripts/third_party_notices.py            # write THIRD_PARTY_NOTICES
    backend/.venv/bin/python scripts/third_party_notices.py --check    # exit 1 if the file is out of date
    ... --check --warn                                                  # only warn (the publish workflow)
    ... --out /licences/THIRD_PARTY_NOTICES                             # write elsewhere (the image build)

The image build GENERATES the notices for the packages it installs (Python dependencies have open lower bounds, so a
new release must not break the build); the file in the repository is compared only as a warning.

Sources:
- Python: the packages backend/requirements.txt needs at run time (with their dependencies), read from the installed
  environment (importlib.metadata, licence files of the wheels – PDFium's bundled libraries in pypdfium2, OpenBLAS in
  numpy, the image libraries in Pillow come with their wheels' licence files).
- Web app: the production dependencies in frontend/package-lock.json and the Workbox parts the build puts into the
  service worker, with the licence files from frontend/node_modules.
- Image: Debian base packages, the Python interpreter, Tesseract and rclone (Dockerfile) – described, with the place of
  their licence files and sources.
- Desktop app: desktop/third-party.json (written by scripts/desktop_licenses.py from desktop/src-tauri/Cargo.lock, so
  this script needs no Rust toolchain) and the parts of its own Docs server (desktop/scripts/build_server.py).
Run it with the Python of the backend environment (or pass --python). Output is sorted and has no date, so a run on
the same packages gives the same file."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "THIRD_PARTY_NOTICES"
LICENSE_NAME = re.compile(r"(^|/)(LICEN[CS]E|COPYING|NOTICE|COPYRIGHT|UNLICENSE)[^/]*$|\.ijg$", re.I)

# --- licence names --------------------------------------------------------------------------------------------------

# Free-text licence names and trove classifiers -> SPDX identifiers.
NAMES = {
    "mit": "MIT", "mit license": "MIT", "the mit license": "MIT", "mit-0": "MIT-0", "mit-cmu": "MIT-CMU",
    "apache-2.0": "Apache-2.0", "apache 2.0": "Apache-2.0", "apache license 2.0": "Apache-2.0", "apache software license": "Apache-2.0",
    "apache license, version 2.0": "Apache-2.0", "bsd": "BSD", "bsd license": "BSD", "bsd-2-clause": "BSD-2-Clause",
    "bsd-3-clause": "BSD-3-Clause", "bsd 3-clause license": "BSD-3-Clause", "bsd 3-clause": "BSD-3-Clause", "new bsd": "BSD-3-Clause",
    "isc": "ISC", "isc license": "ISC", "isc license (iscl)": "ISC", "zlib": "Zlib", "zlib/libpng license": "Zlib", "0bsd": "0BSD", "psf": "PSF-2.0",
    "cc0-1.0": "CC0-1.0", "psf-2.0": "PSF-2.0", "python software foundation license": "PSF-2.0", "mpl-2.0": "MPL-2.0",
    "mozilla public license 2.0 (mpl 2.0)": "MPL-2.0",
}
# A few packages declare something no parser can read; what their wheels actually say (checked by hand).
DECLARED = {
    # "BSD-3-Clause, Apache-2.0, dependency licenses": pypdfium2 itself; PDFium and the libraries it bundles are listed
    # with their texts below (BUILD_LICENSES of the wheel).
    "pypdfium2": "BSD-3-Clause AND Apache-2.0",
}
# Libraries bundled inside binary wheels, under their own licences (texts are part of the wheel's licence files).
BUNDLED = {
    "numpy": "OpenBLAS (BSD-3-Clause), LAPACK (BSD-3-Clause-Open-MPI), GCC runtime libgfortran (GPL-3.0-or-later WITH GCC-exception-3.1)",
    "pillow": "libjpeg-turbo, libpng, libtiff, libwebp, libavif, openjpeg, lcms2, freetype, harfbuzz, brotli, xz, zstd, libxcb (permissive licences, texts in Pillow's LICENSE)",
    "pypdfium2": "PDFium (BSD-3-Clause) with abseil, agg, FreeType, HarfBuzz, ICU, lcms2, libjpeg-turbo, libopenjpeg, libpng, libtiff, "
                 "zlib, fast_float, highway, simdutf, dragonbox and the C/C++ runtime (permissive licences, texts in THIRD_PARTY_NOTICES)",
}


def spdx(text: str | None) -> str | None:
    t = (text or "").strip()
    if not t or len(t) > 120 or "\n" in t:
        return None  # empty, or a whole licence text in the field
    if t.lower() in NAMES:
        return NAMES[t.lower()]
    if re.fullmatch(r"[A-Za-z0-9.+\- ()]+", t) and re.search(r"\b(AND|OR|WITH)\b", t):
        return re.sub(r"[A-Za-z0-9.+\-]+", lambda m: NAMES.get(m.group(0).lower(), m.group(0)) if m.group(0) not in ("AND", "OR", "WITH") else m.group(0), t)
    return NAMES.get(t.lower().removesuffix(" license"), t)


def from_classifiers(classifiers: list[str]) -> str | None:
    names = [spdx(c.split("::")[-1].strip()) for c in classifiers if c.startswith("License ::") and "OSI Approved ::" in c]
    names = sorted({n for n in names if n})
    return " OR ".join(names) if names else None


def python_licence(p: dict) -> str:
    return DECLARED.get(p["key"]) or spdx(p["expression"]) or spdx(p["license"]) or from_classifiers(p["classifiers"]) or "UNKNOWN"


# --- Python: the run-time packages ------------------------------------------------------------------------------------

def dump_python(requirements: str) -> list[dict]:
    """Runs inside the backend environment: the packages requirements.txt pulls in, with metadata and licence texts."""
    import importlib.metadata as md
    try:
        from packaging.requirements import Requirement
        from packaging.utils import canonicalize_name
    except ImportError:
        try:  # the image's build venv has no 'packaging', but pip carries a copy
            from pip._vendor.packaging.requirements import Requirement  # type: ignore[no-redef]
            from pip._vendor.packaging.utils import canonicalize_name  # type: ignore[no-redef]
        except ImportError:
            raise SystemExit("needs 'packaging' in the backend environment (pip install -r backend/requirements-dev.txt)")
    reqs = [Requirement(x.split("#")[0].strip()) for x in Path(requirements).read_text().splitlines() if x.split("#")[0].strip()]
    extras: dict[str, set] = {}
    todo = list(reqs)
    while todo:
        r = todo.pop()
        key = canonicalize_name(r.name)
        try:
            dist = md.distribution(r.name)
        except md.PackageNotFoundError:
            raise SystemExit(f"{r.name} is not installed in this environment ({sys.executable})")
        if key in extras and set(r.extras) <= extras[key]:
            continue
        extras[key] = extras.get(key, set()) | set(r.extras)
        for line in dist.requires or []:
            q = Requirement(line)
            if q.marker is None or any(q.marker.evaluate({"extra": e}) for e in ["", *sorted(extras[key])]):
                todo.append(q)
    out = []
    for key in sorted(extras):
        dist = md.distribution(key)
        meta = dist.metadata
        files = []
        for f in dist.files or []:
            s = str(f)
            if ".dist-info/" in s and (".dist-info/licenses/" in s or LICENSE_NAME.search(s)):
                try:
                    files.append({"name": s.split(".dist-info/", 1)[1], "text": f.locate().read_text(encoding="utf-8", errors="replace")})
                except OSError:
                    continue
        out.append({"key": key, "name": meta["Name"], "version": dist.version, "expression": meta.get("License-Expression"),
                    "license": meta.get("License"), "classifiers": meta.get_all("Classifier") or [], "author": meta.get("Author") or meta.get("Author-email") or meta.get("Maintainer") or "",
                    "url": meta.get("Home-page") or next((u.split(",", 1)[1].strip() for u in meta.get_all("Project-URL") or [] if u.lower().startswith(("source", "homepage", "repository"))), ""),
                    "files": sorted(files, key=lambda x: x["name"])})
    return out


def python_packages(python: str) -> list[dict]:
    res = subprocess.run([python, str(Path(__file__).resolve()), "--dump-python", str(ROOT / "backend" / "requirements.txt")],
                         capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise SystemExit(f"reading the Python packages with {python} failed:\n{res.stderr}")
    return json.loads(res.stdout)


# --- web app: production dependencies ----------------------------------------------------------------------------------

# Bundled into the service worker by vite-plugin-pwa (a build tool, so not a production dependency of its own).
BUILD_BUNDLED = ["workbox-core", "workbox-precaching", "workbox-routing", "workbox-strategies"]


def npm_packages() -> list[dict]:
    lock = json.loads((ROOT / "frontend" / "package-lock.json").read_text())
    out = []
    for path, p in sorted(lock["packages"].items()):
        name = path.rsplit("node_modules/", 1)[-1] if path else ""
        if not path or (p.get("dev") or p.get("devOptional")) and name not in BUILD_BUNDLED:
            continue
        folder = ROOT / "frontend" / path
        files, author, url = [], "", ""
        if folder.is_dir():
            for f in sorted(folder.iterdir()):
                if f.is_file() and LICENSE_NAME.search(f.name) and not f.name.endswith((".js", ".json")):
                    files.append({"name": f.name, "text": f.read_text(encoding="utf-8", errors="replace")})
            try:
                pkg = json.loads((folder / "package.json").read_text())
                a = pkg.get("author")
                author = a.get("name", "") if isinstance(a, dict) else (a or "")
                r = pkg.get("repository")
                url = (r.get("url", "") if isinstance(r, dict) else (r or "")) or pkg.get("homepage", "")
            except (OSError, ValueError):
                pass
        lic = p.get("license") or "UNKNOWN"
        out.append({"key": name, "name": name, "version": p.get("version", ""), "licence": lic.strip("()"), "author": author, "url": url,
                    "files": files, "bundled": name in BUILD_BUNDLED})
    return out


# --- writing ----------------------------------------------------------------------------------------------------------

def copyright_lines(texts: list[str], author: str) -> list[str]:
    seen: list[str] = []
    for text in texts:
        for line in text.splitlines():
            s = line.strip().strip("#*/ ").strip()
            if re.match(r"(Copyright\b|©|\(c\)\s*\d)", s, re.I) and not re.search(r"copyright (notice|holder|owner|law|and|statement|license)s?\b|copyright \[yyyy\]|\[name of copyright owner\]|"
                                                                               r"<year>|copyright of|copyrights? (in|to|on)|copyright, patent|copyright \d{4} the regents of", s, re.I):
                s = re.sub(r"\s+", " ", s)[:160]
                if s not in seen:
                    seen.append(s)
            if len(seen) >= 3:
                return seen
    return seen or ([f"Copyright (c) {author.strip()}"] if author.strip() else ["Copyright (c) the authors (no copyright line in the package)"])


IMAGE = """\
3. In the container image
-------------------------

The image (Dockerfile) is built on the official Python image "python:3-slim", which is based on Debian. Besides the
packages listed above it holds:

- Debian base system and the packages installed in the Dockerfile with their dependencies (apt: tesseract-ocr,
  tesseract-ocr-deu, tesseract-ocr-eng, rclone). Each package's copyright and licence is in the image under
  /usr/share/doc/<package>/copyright; `docker run --rm <image> dpkg-query -W` lists them with their versions. Some
  are licensed under the GPL or LGPL (for example bash, coreutils, the GNU C library). Their source code is
  available from Debian: https://sources.debian.org/ and, for every version that ever shipped,
  https://snapshot.debian.org/ (`apt-get source <package>=<version>` in a Debian container of the same release).
- Python (CPython), the interpreter of the image: Python Software Foundation License Version 2 (PSF-2.0),
  Copyright (c) 2001 Python Software Foundation; All Rights Reserved. Text in the image: /usr/local/lib/python3.*/LICENSE.txt.
- Tesseract OCR (tesseract-ocr) and its trained data for German and English (tesseract-ocr-deu, -eng): Apache-2.0,
  Copyright (c) Hewlett-Packard Company, Google Inc. and the Tesseract contributors. https://github.com/tesseract-ocr/tesseract
  Its libraries (Leptonica: BSD-2-Clause, and others) are Debian packages as above.
- Further Tesseract languages (not in the image; loaded at run time into the volume tessdata by the Compose service
  tessdata-fetch when DOCS_OCR_LANGS names them): the trained data files of tesseract-ocr/tessdata_fast, tag 4.1.0,
  Apache-2.0, Copyright (c) Google Inc. and the Tesseract contributors. https://github.com/tesseract-ocr/tessdata_fast
- rclone: MIT, Copyright (C) 2012 by Nick Craig-Wood https://www.craig-wood.com/nick/. https://rclone.org/ – the Go
  modules compiled into it are listed in /usr/share/doc/rclone/copyright.
- Bank directory and IBAN formats (app/data/bank_directory.json.gz, made by scripts/bank_directory.py): the data
  files of the schwifty project, MIT, Copyright (c) 2021 Martin Domke, https://github.com/mdomke/schwifty – bank
  codes, names and BICs that schwifty collects from the national bank registries, and the IBAN formats of the SWIFT
  IBAN registry. The national check digit rules in app/iban.py follow schwifty's implementation (same licence).
- The "-agent" image (the agent container) holds Debian and Python as above, the relay of Docs, and Node.js and npm
  (MIT and the licences of their bundled dependencies, https://github.com/nodejs/node/blob/main/LICENSE); no Python
  packages, no Tesseract, no rclone. The coding agents themselves are installed by the owner at run time and are
  never part of the image.
- Not in the image: the optional services of compose.yaml run from their own images, pulled from their publishers and
  never shipped with Docs – PostgreSQL, Caddy (Apache-2.0), Nginx Proxy Manager (MIT), Authelia (Apache-2.0), llama.cpp
  (MIT), ClamAV (GPL-2.0), Gotenberg (MIT; profile "render", with Chromium and LibreOffice as separate programs
  inside its image, reached by Docs only over HTTP in an internal network) and OpenTodo (AGPL-3.0; profile
  "opentodo", ghcr.io/opentodoapp/opentodo, its publisher's image unchanged, reached by Docs only over its HTTP API;
  source: https://github.com/OpenTodoApp/OpenTodo).

The Apache-2.0 and MIT texts are in section 5 (under the Python and web packages that use them).
"""


DESKTOP_JSON = ROOT / "desktop" / "third-party.json"


def desktop_data() -> dict | None:
    return json.loads(DESKTOP_JSON.read_text(encoding="utf-8")) if DESKTOP_JSON.exists() else None


def server_parts() -> tuple[dict, dict, dict]:
    """The component lists of the desktop app's own Docs server (desktop/scripts/build_server.py)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_server", ROOT / "desktop" / "scripts" / "build_server.py")
    mod = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod.PYTHON_COMPONENTS, mod.REMOVE_MODULES, mod.TESSERACT_DLLS


def desktop_text(data: dict) -> list[str]:
    """Section 4 without the crate list: the app, its own Docs server, the build tools."""
    comps, removed, dlls = server_parts()
    lines = ["The desktop app (desktop/, Tauri 2) is one program for Windows, Linux and macOS. It ships the Rust crates",
             "below (the normal dependencies of the app for these systems; build scripts and procedural macros run only",
             "while compiling and are not part of it), and the files LICENSE, NOTICE and this file.", "",
             "Its own Docs server (\"only this computer\", resources/server of the installed app) holds:",
             "- the Python packages of section 1 (the same backend/requirements.txt, as wheels for that system; libraries",
             "  bundled inside a wheel come with that wheel's licence files) and the web app of section 2;",
             "- CPython as built by python-build-standalone (https://github.com/astral-sh/python-build-standalone; its",
             "  build scripts are not shipped) with the libraries built into it; the build reads which of these the",
             "  archive really holds and names them in server/BUNDLE.json (an unknown library fails the build):"]
    lines += [f"    {k}: {v}" for k, v in comps.items()]
    lines += ["  The last three only where the interpreter has them built in (they cannot be removed then).",
              "  Removed from the distribution before shipping (as separate modules): " + ", ".join(f"{k} ({v.split(' – ')[0]})" for k, v in removed.items()) + ".",
              "  CPython: Python Software Foundation License Version 2, Copyright (c) 2001 Python Software Foundation;",
              "  All Rights Reserved. Its licence text is in the app under server/python/(lib/python3.*/)LICENSE.txt.",
              "- Windows only (accepted by Kristian 2026-12-12, „Alle ok“): Tesseract OCR (Apache-2.0,",
              "  https://github.com/tesseract-ocr/tesseract), the UB Mannheim build",
              "  (https://github.com/UB-Mannheim/tesseract), with the trained data for German and English (tessdata, Apache-2.0)",
              "  and only the DLLs tesseract.exe loads. Tesseract runs as a separate program. The build fails on a DLL that",
              "  is not in this list; server/BUNDLE.json of the app names the files actually shipped:"]
    by_pkg: dict[str, str] = {}
    for _, (pkg, lic) in sorted(dlls.items()):
        by_pkg[pkg] = lic
    lines += [f"    {pkg}: {lic}" for pkg, lic in sorted(by_pkg.items())]
    lines += ["  The libraries are packages of MSYS2; their sources, for every version, are at https://packages.msys2.org/",
              "  (GPL and LGPL parts included: gcc-libs with the GCC runtime library exception, libiconv, gettext/libintl,",
              "  libidn2, libunistring, jbigkit – used by tesseract.exe only).",
              "- Linux and macOS: no Tesseract inside; the system's Tesseract is used when installed.",
              "- Linux: only .deb and .rpm packages (no AppImage). They depend on the system's WebKitGTK and GTK",
              "  (LGPL-2.1-or-later), libayatana-appindicator (LGPL-2.1/3), librsvg (LGPL-2.1-or-later) and libdbus (AFL-2.1",
              "  or GPL-2.0-or-later), which are linked dynamically from the distribution's own packages and not shipped.",
              "- Linux packages: usr/lib/Docs/gstreamer-1.0/libgsttauriasset.so, a GStreamer plugin the Tauri bundler",
              "  adds (https://github.com/tauri-apps/tauri-gstreamer-plugin, by the Tauri project); it uses the system's",
              "  GStreamer, which is not shipped.", "",
              "Build tools (not shipped): " + ", ".join(f"{t['name']} {t['version']} ({t['licence']})" for t in data.get("build_tools", [])[:1])
              + " and its platform binaries (same licence), Rust and Cargo (MIT OR Apache-2.0).", ""]
    return lines


def render(py: list[dict], web: list[dict], desktop: dict | None = None) -> str:
    texts: dict[str, dict] = {}  # sha -> {"text", "used": [...]}

    def add_texts(label: str, files: list[dict]) -> list[str]:
        refs = []
        for f in files:
            body = f["text"].replace("\r\n", "\n").strip("\n")
            if not body.strip():
                continue
            sha = hashlib.sha256(re.sub(r"\s+", " ", body).strip().encode()).hexdigest()[:12]
            entry = texts.setdefault(sha, {"text": body, "used": []})
            entry["used"].append(f"{label} ({f['name']})")
            refs.append(sha)
        return refs

    rows = []
    for p in py:
        lic = python_licence(p)
        refs = add_texts(f"{p['name']} {p['version']}", p["files"])
        rows.append(("Python package", p["name"], p["version"], lic, copyright_lines([f["text"] for f in p["files"]], p["author"]), p["url"], refs, BUNDLED.get(p["key"])))
    for p in web:
        refs = add_texts(f"{p['name']} {p['version']}", p["files"])
        where = "web app (in the service worker)" if p["bundled"] else "web app"
        rows.append((where, p["name"], p["version"], p["licence"], copyright_lines([f["text"] for f in p["files"]], p["author"]), p["url"], refs, None))
    for c in (desktop or {}).get("crates", []):
        label = f"{c['name']} {c['version']}"
        files = [{"name": f["name"], "text": desktop["texts"][f["sha"]]} for f in c["texts"]]  # type: ignore[index]
        if not files:  # no licence file in the crate: the standard text of its licence
            files = [{"name": f"standard {lic} text", "text": desktop["texts"][sha]}  # type: ignore[index]
                     for lic, sha in desktop.get("standard_texts", {}).items() if re.search(rf"(^|[\s(]){re.escape(lic)}($|[\s)])", c["licence"])][:1]  # type: ignore[union-attr]
        refs = add_texts(label, files)
        cr = c.get("copyright") or [f"Copyright (c) {', '.join(c['authors'])}" if c["authors"] else "Copyright (c) the authors (no copyright line in the crate)"]
        rows.append(("desktop", c["name"], c["version"], c["licence"], cr[:3], c["url"], refs, None))
    ofl = ROOT / "backend" / "app" / "data" / "noto-cjk-OFL.txt"
    font_refs = add_texts("Noto Sans CJK SC/JP Sans2.004", [{"name": "LICENSE", "text": ofl.read_text(encoding="utf-8")}]) if ofl.exists() else []
    order = {sha: i + 1 for i, sha in enumerate(sorted(texts, key=lambda s: (texts[s]["used"][0].lower(), s)))}

    out = ["THIRD-PARTY NOTICES FOR DOCS", "=" * 28, "",
           "Docs is licensed under the Apache License, Version 2.0 (see LICENSE and NOTICE). It uses the third-party",
           "components below, each under its own licence. This file is generated by scripts/third_party_notices.py from",
           "the installed packages; do not edit it by hand.", "",
           "Sections: 1. Python packages of the server, 2. Packages of the web app, 3. In the container image,",
           "4. Desktop app, 5. Licence texts (each different text once, numbered [T1], [T2] …).", ""]
    for title, kinds in (("1. Python packages of the server", ("Python package",)),
                         ("2. Packages of the web app (in the JavaScript bundle)", ("web app", "web app (in the service worker)"))):
        out += [title, "-" * len(title), ""]
        for where, name, version, lic, cr, url, refs, bundled in rows:
            if where not in kinds:
                continue
            out.append(f"{name} {version}" + ("  [bundled into the service worker by the build]" if where.endswith("worker)") else ""))
            out.append(f"  Licence:   {lic}")
            for i, line in enumerate(cr):
                out.append(f"  {'Copyright:' if i == 0 else '          '} {line}")
            if url:
                out.append(f"  Source:    {url}")
            if bundled:
                out.append(f"  Bundled:   {bundled}")
            out.append(f"  Texts:     {', '.join(f'[T{order[r]}]' for r in dict.fromkeys(refs)) or '–'}")
            out.append("")
    if font_refs:
        fonts = "Fonts loaded on demand (not shipped; only the glyphs a letter uses are embedded in its PDF)"
        out += [fonts, "-" * len(fonts), "",
                "Noto Sans CJK SC and JP, release Sans2.004 (region subsets NotoSansSC-Regular.otf, NotoSansJP-Regular.otf),",
                "  for Chinese and Japanese replies (backend/app/cjk.py; pinned by SHA-256; accepted by Kristian 2026-12-12).",
                "  Licence:   OFL-1.1 (SIL Open Font License 1.1)",
                "  Copyright: © 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'.",
                "  Source:    https://github.com/notofonts/noto-cjk",
                f"  Texts:     {', '.join(f'[T{order[r]}]' for r in font_refs)}", ""]
    out += [IMAGE]
    if desktop:
        out += ["4. Desktop app", "--------------", ""] + desktop_text(desktop)
        for where, name, version, lic, cr, url, refs, bundled in rows:
            if where != "desktop":
                continue
            out.append(f"{name} {version}  [Rust crate]")
            out.append(f"  Licence:   {lic}")
            for i, line in enumerate(cr):
                out.append(f"  {'Copyright:' if i == 0 else '          '} {line.strip()[:160]}")
            if url:
                out.append(f"  Source:    {url}")
            out.append(f"  Texts:     {', '.join(f'[T{order[r]}]' for r in dict.fromkeys(refs)) or '–'}")
            out.append("")
    out += ["5. Licence texts", "----------------", ""]
    for sha in sorted(texts, key=lambda s: order[s]):
        t = texts[sha]
        out += ["=" * 100, f"[T{order[sha]}] used by: {'; '.join(t['used'])}", "=" * 100, "", t["text"], ""]
    return "\n".join(out).rstrip() + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--python", default=None, help="Python of the backend environment (default: this one, or backend/.venv)")
    ap.add_argument("--check", action="store_true", help="only compare with the file; exit 1 when it is out of date")
    ap.add_argument("--warn", action="store_true", help="with --check: print a warning instead of failing")
    ap.add_argument("--out", default=None, help="write the notices to this file instead of THIRD_PARTY_NOTICES")
    ap.add_argument("--dump-python", metavar="REQUIREMENTS", help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.dump_python:
        json.dump(dump_python(a.dump_python), sys.stdout)
        return
    python = a.python or (str(ROOT / "backend" / ".venv" / "bin" / "python") if (ROOT / "backend" / ".venv" / "bin" / "python").exists() else sys.executable)
    text = render(python_packages(python), npm_packages(), desktop_data())
    if a.check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            if a.warn:  # GitHub Actions shows it as a warning annotation
                print("::warning::THIRD_PARTY_NOTICES differs from the installed packages: run scripts/third_party_notices.py and commit it")
                return
            print("THIRD_PARTY_NOTICES is out of date: run scripts/third_party_notices.py", file=sys.stderr)
            sys.exit(1)
        print("THIRD_PARTY_NOTICES is up to date")
        return
    out = Path(a.out) if a.out else OUT
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"wrote {out}: {text.count(chr(10))} lines")


if __name__ == "__main__":
    main()
