#!/usr/bin/env python3
"""Build the homepage and the configurator into site/dist/ (GitHub Pages: .github/workflows/pages.yml).

    python3 scripts/build_site.py [--out site/dist] [--ref <tag or commit>]

- site/dist/configurator.html: the configurator as ONE self-contained file (no request to anywhere): site/configurator.html
  with site/options.json, the presets from examples/*.env and the repository files compose.yaml, caddy/, npm/ and
  authelia/configuration.yml inlined. Works opened from disk, offline.
- site/dist/konfigurator.html and en/configurator.html: the same file with the site's navigation on top.
- site/dist/index.html, install.html, license.html (German) and en/… (English): site/layout.html around site/pages/<lang>/.
- site/dist/demo/: the committed demo build (frontend/dist-demo, relative paths and hash routing, so it works on Pages).
- site/dist/img/: the screenshots the pages show (docs/screenshots).

Only the standard library; nothing is fetched. The ref for the repository links comes from --ref, DOCS_SITE_REF, the tag
at HEAD, GITHUB_SHA or the commit at HEAD, else "main".
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
REPO_URL = "https://github.com/qwertz098/Docs"

# Screenshots shown on the pages (docs/screenshots/<name>.png).
SCREENSHOTS = ["stack", "phones", "documents", "question", "document", "workflows", "settings-backup"]
PAGES = [  # (source name, German path, English path)
    ("index", "index.html", "en/index.html"),
    ("install", "install.html", "en/install.html"),
    ("license", "license.html", "en/license.html"),
]
CONFIGURATOR = ("konfigurator.html", "en/configurator.html")


def parse_env(text: str) -> dict[str, str]:
    """The active lines of an env file, read like Docker Compose does for the simple values the examples use."""
    out: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", line)
        if not m:
            continue
        v = m.group(2)
        if v.startswith("'"):
            end = v.find("'", 1)
            v = v[1:end] if end > 0 else v[1:]
        elif v.startswith('"'):
            end = v.find('"', 1)
            v = v[1:end] if end > 0 else v[1:]
        else:
            v = re.split(r"\s#", v, maxsplit=1)[0].strip()
        out[m.group(1)] = v
    return out


def helper_files(options: dict | None = None) -> dict[str, list[str]]:
    """The repository files compose.yaml mounts, by profile ("files" in site/options.json)."""
    if options is None:
        options = json.loads((SITE / "options.json").read_text(encoding="utf-8"))
    out: dict[str, list[str]] = {}
    for profile in options["profiles"]:
        if not profile.get("files"):
            continue
        files: list[str] = []
        for pattern in profile["files"]:
            files += sorted(p.relative_to(ROOT).as_posix() for p in ROOT.glob(pattern) if p.is_file())
        out[profile["id"]] = files
    return out


def _git(*args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=20, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def repo_ref(explicit: str | None) -> tuple[str, str]:
    """(ref, kind): the tag or commit the repository links point to."""
    if explicit:
        return explicit, "tag" if re.match(r"^v\d", explicit) else ("commit" if re.fullmatch(r"[0-9a-f]{7,40}", explicit) else "branch")
    env = os.environ.get("DOCS_SITE_REF", "").strip()
    if env:
        return repo_ref(env)
    tag = _git("describe", "--tags", "--exact-match", "HEAD")
    if tag:
        return tag, "tag"
    sha = os.environ.get("GITHUB_SHA", "").strip() or _git("rev-parse", "HEAD")
    if re.fullmatch(r"[0-9a-f]{40}", sha):
        return sha, "commit"
    return "main", "branch"


def version() -> str:
    m = re.search(r'__version__\s*=\s*"([^"]+)"', (ROOT / "backend/app/__init__.py").read_text(encoding="utf-8"))
    return m.group(1) if m else "0"


def configurator_data(ref: str, kind: str) -> dict:
    options = json.loads((SITE / "options.json").read_text(encoding="utf-8"))
    presets = {p["id"]: parse_env((ROOT / p["file"]).read_text(encoding="utf-8")) for p in options["presets"]}
    helpers = helper_files(options)
    files = {"compose.yaml": (ROOT / "compose.yaml").read_text(encoding="utf-8")}
    for paths in helpers.values():
        for p in paths:
            files[p] = (ROOT / p).read_text(encoding="utf-8")
    return {"options": options, "presets": presets, "helpers": helpers, "files": files, "version": version(),
            "ref": ref, "ref_kind": kind, "repo": REPO_URL}


def inline_json(data: dict) -> str:
    # Inside <script type="application/json">: no "<" at all, so neither </script> nor <!-- can end or confuse it.
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


NAV = [  # (key, German label, English label, German href, English href)
    ("index", "Start", "Home", "index.html", "en/index.html"),
    ("demo", "Demo", "Demo", "demo/index.html", "demo/index.html"),
    ("install", "Installation", "Install", "install.html", "en/install.html"),
    ("configurator", "Konfigurator", "Configurator", "konfigurator.html", "en/configurator.html"),
    ("license", "Lizenz & Mitwirken", "Licence & contributing", "license.html", "en/license.html"),
]


def nav_html(lang: str, current: str, root: str, bilingual: bool = False) -> str:
    """The site's navigation. bilingual: carries both languages (the configurator switches them itself)."""
    items = []
    for key, de, en, href_de, href_en in NAV:
        cur = ' aria-current="page"' if key == current else ""
        label = de if lang == "de" else en
        href = root + (href_de if lang == "de" else href_en)
        extra = f' data-de="{html.escape(de)}" data-en="{html.escape(en)}" data-href-de="{root}{href_de}" data-href-en="{root}{href_en}"' if bilingual else ""
        items.append(f'<a href="{href}"{cur}{extra}>{html.escape(label)}</a>')
    items.append(f'<a href="{REPO_URL}" rel="noopener">GitHub</a>')
    return "\n      ".join(items)


def alt_href(page: str, lang: str, root: str) -> str:
    for name, de_path, en_path in PAGES:
        if name == page:
            return root + (en_path if lang == "de" else de_path)
    return root + (CONFIGURATOR[1] if lang == "de" else CONFIGURATOR[0])


SITE_NAV_CSS = """<style>
.sitenav { background: var(--panel); border-bottom: 1px solid var(--line); }
.sitenav .in { max-width: 1680px; margin: 0 auto; padding: 8px 20px; display: flex; gap: 4px 14px; flex-wrap: wrap; align-items: center; }
.sitenav .brand { font-weight: 700; text-decoration: none; color: var(--fg); margin-right: 8px; }
.sitenav a { text-decoration: none; padding: 4px 2px; }
.sitenav a[aria-current] { color: var(--fg); font-weight: 600; border-bottom: 2px solid var(--accent); }
@media (max-width: 799px) { .sitenav .in { padding: 8px 12px; } }
</style>"""


def build_configurator(out: Path, data: dict) -> str:
    template = (SITE / "configurator.html").read_text(encoding="utf-8")
    assert "__DOCS_DATA__" in template and "<!--SITE-NAV-->" in template
    page = template.replace("__DOCS_DATA__", inline_json(data))
    (out / "configurator.html").write_text(page.replace("<!--SITE-NAV-->", ""), encoding="utf-8")
    for lang, path in zip(("de", "en"), CONFIGURATOR):
        root = "../" if path.startswith("en/") else ""
        nav = (f'{SITE_NAV_CSS}\n<nav class="sitenav" aria-label="Website"><div class="in">\n      '
               f'<a class="brand" href="{root}{"index.html" if lang == "de" else "en/index.html"}">Docs</a>\n      '
               f'{nav_html(lang, "configurator", root, bilingual=True)}\n    </div></nav>')
        p = page.replace("<!--SITE-NAV-->", nav).replace('<html lang="de">', f'<html lang="{lang}" data-site-lang="{lang}">', 1)
        (out / path).parent.mkdir(parents=True, exist_ok=True)
        (out / path).write_text(p, encoding="utf-8")
    return page


def build_pages(out: Path, data: dict) -> None:
    layout = (SITE / "layout.html").read_text(encoding="utf-8")
    ref, kind = data["ref"], data["ref_kind"]
    values = {"repo": REPO_URL, "version": data["version"], "ref": ref, "ref_short": ref if kind != "commit" else ref[:12],
              "year": str(date.today().year)}
    for name, de_path, en_path in PAGES:
        for lang, path in (("de", de_path), ("en", en_path)):
            root = "../" if path.startswith("en/") else ""
            body = (SITE / "pages" / lang / f"{name}.html").read_text(encoding="utf-8")
            m = re.match(r"\s*<!--\s*title:\s*(.*?)\s*\|\s*description:\s*(.*?)\s*-->\s*", body, re.S)
            title, description = (m.group(1), m.group(2)) if m else ("Docs", "")
            body = body[m.end():] if m else body
            page = layout
            for k, v in {**values, "lang": lang, "root": root, "title": title, "description": description,
                         "nav": nav_html(lang, name, root), "alt_lang": "English" if lang == "de" else "Deutsch",
                         "alt_lang_code": "en" if lang == "de" else "de", "alt_href": alt_href(name, lang, root),
                         "skip": "Zum Inhalt" if lang == "de" else "Skip to content",
                         "home": root + ("index.html" if lang == "de" else "en/index.html"),
                         "footer_note": "Diese Seiten: ohne Tracker, ohne fremde Schriften, ohne Cookies." if lang == "de"
                         else "These pages: no trackers, no third-party fonts, no cookies.",
                         "content": body}.items():
                page = page.replace("{{" + k + "}}", v)
            for k, v in {**values, "root": root}.items():  # placeholders inside the content
                page = page.replace("{{" + k + "}}", v)
            leftover = re.findall(r"\{\{\w+\}\}", page)
            if leftover:
                raise SystemExit(f"{name}/{lang}: unknown placeholders {leftover}")
            (out / path).parent.mkdir(parents=True, exist_ok=True)
            (out / path).write_text(page, encoding="utf-8")


def build(out: Path, ref: str | None = None) -> Path:
    ref_value, kind = repo_ref(ref)
    data = configurator_data(ref_value, kind)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    build_configurator(out, data)
    build_pages(out, data)
    shutil.copy2(SITE / "site.css", out / "site.css")
    shutil.copy2(ROOT / "frontend/public/icon.svg", out / "icon.svg")
    (out / "img").mkdir()
    for name in SCREENSHOTS:
        shutil.copy2(ROOT / "docs/screenshots" / f"{name}.png", out / "img" / f"{name}.png")
    demo = ROOT / "frontend/dist-demo"
    index = (demo / "index.html").read_text(encoding="utf-8")
    if re.search(r'(src|href)="/(?!/)', index):
        raise SystemExit("frontend/dist-demo uses absolute paths; build it with base './' (VITE_DEMO=1)")
    shutil.copytree(demo, out / "demo")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=SITE / "dist")
    ap.add_argument("--ref", help="tag or commit the repository links point to")
    args = ap.parse_args(argv)
    out = build(args.out.resolve(), args.ref)
    print(f"built {out} ({sum(1 for p in out.rglob('*') if p.is_file())} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
