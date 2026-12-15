"""site/options.json is the one list of settings the configurator offers (decision 2026-12-14). These tests keep it in step
with compose.yaml, .env.example, examples/*.env, the code (backend/app) and README › Configuration, and check that
scripts/build_site.py builds the homepage and the configurator without any request to another host."""
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
OPTIONS = json.loads((ROOT / "site/options.json").read_text(encoding="utf-8"))
COMPOSE_TEXT = (ROOT / "compose.yaml").read_text(encoding="utf-8")
COMPOSE = yaml.safe_load(COMPOSE_TEXT)
ENV_EXAMPLE = (ROOT / ".env.example").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")
DOCS_VAR = re.compile(r"\b(DOCS_[A-Z0-9_]*[A-Z0-9])\b")
TYPES = {"bool", "enum", "string", "int", "url", "secret", "list", "profile", "host", "ip", "size", "duration", "email", "path"}

OFFERED = {o["key"]: o for o in OPTIONS["options"]}
NOT_OFFERED = {o["key"]: o["reason"] for o in OPTIONS["not_offered"]}
PROFILES = {p["id"]: p for p in OPTIONS["profiles"]}
SECTIONS = {s["id"]: s for s in OPTIONS["sections"]}


def _readme_config_vars() -> set[str]:
    """Variable names in the tables of README › Configuration, with the short forms expanded
    (`DOCS_SMTP_HOST` / `_PORT` → DOCS_SMTP_PORT)."""
    part = README.split("\n## Configuration", 1)[1].split("\n## Compose profiles", 1)[0]
    out: set[str] = set()
    for line in part.splitlines():
        if not line.startswith("| `"):
            continue
        first = line.split("|")[1]
        full = None
        for name in re.findall(r"`([A-Z_][A-Z0-9_]*)`", first):
            if name.startswith("_") and full:
                out.add(full.rsplit("_", 1)[0] + name if full.count("_") > 1 else full + name)
            else:
                full = name
                out.add(name)
    return out


def _compose_vars() -> set[str]:
    names = set(re.findall(r"\$\{([A-Z][A-Z0-9_]*)", COMPOSE_TEXT)) | set(DOCS_VAR.findall(COMPOSE_TEXT))
    return names


def _env_example_vars() -> set[str]:
    names = set(DOCS_VAR.findall(ENV_EXAMPLE))
    names |= set(re.findall(r"^#?\s?([A-Z][A-Z0-9_]+)=", ENV_EXAMPLE, re.M))
    return names


def _example_files() -> dict[str, dict[str, str]]:
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        import build_site
    finally:
        sys.path.pop(0)
    return {p.name: build_site.parse_env(p.read_text(encoding="utf-8")) for p in sorted((ROOT / "examples").glob("*.env"))}


def _code_vars() -> tuple[set[str], str]:
    text = "\n".join(p.read_text(encoding="utf-8") for p in sorted((ROOT / "backend/app").rglob("*.py")))
    config = (ROOT / "backend/app/config.py").read_text(encoding="utf-8")
    names = set(re.findall(r'_env\("([A-Z][A-Z0-9_]*)"', config)) | set(re.findall(r'"(DOCS_[A-Z0-9_]+)"', text))
    return names, text


def test_options_are_well_formed():
    keys = [o["key"] for o in OPTIONS["options"]]
    assert len(keys) == len(set(keys)), "an option is listed twice"
    assert not set(keys) & set(NOT_OFFERED), "an option is both offered and not offered"
    env_sections = {e["id"] for e in OPTIONS["env_sections"]}
    for o in OPTIONS["options"]:
        assert o["type"] in TYPES, o["key"]
        assert o["section"] in SECTIONS, o["key"]
        if "sub" in o:
            assert o["sub"] in {s["id"] for s in SECTIONS[o["section"]].get("subs", [])}, o["key"]
        assert o["env"] in env_sections, o["key"]
        assert isinstance(o["default"], str), o["key"]
        for lang in ("de", "en"):
            assert o["label"][lang].strip() and o["help"][lang].strip(), (o["key"], lang)
        if o["type"] == "enum":
            values = [v["v"] for v in o["values"]]
            assert o["default"] in values, o["key"]
            assert all(v["de"] and v["en"] for v in o["values"]), o["key"]
        if o["type"] == "bool":
            assert o["default"] in (o["true"], o["false"]), o["key"]
        if o["type"] == "int" and o["default"]:
            assert re.fullmatch(r"-?\d+", o["default"]), o["key"]
        if "pattern" in o:
            re.compile(o["pattern"])
        if o.get("auto"):
            assert o["type"] == "secret" and o.get("secret"), o["key"]
        for p in o.get("profiles", []):
            assert p in PROFILES, (o["key"], p)
    for p in OPTIONS["profiles"]:
        for lang in ("de", "en"):
            assert p["label"][lang] and p["help"][lang], p["id"]
        assert p.get("section", "services") in SECTIONS, p["id"]
        for other in p.get("conflicts", []) + p.get("requires_any", []) + p.get("recommends_any", []):
            assert other in PROFILES, (p["id"], other)
        for k in list(p.get("sets", {})) + p.get("reset", []):
            assert k in OFFERED, (p["id"], k)
        for port in p.get("ports", []):
            assert port["bind"] in OFFERED, (p["id"], port)
    for s in OPTIONS["sections"]:
        assert s["label"]["de"] and s["label"]["en"] and s["intro"]["de"] and s["intro"]["en"], s["id"]


def test_guides_are_complete_in_both_languages():
    """A "guide" (when, when not, cost, needs) has known parts only, each in German and English; every profile has one."""
    for p in OPTIONS["profiles"]:
        assert p.get("guide", {}).get("when") and p["guide"].get("not"), f"profile {p['id']}: say when to use it and when not"
    for x in OPTIONS["profiles"] + OPTIONS["options"]:
        name = x.get("id") or x["key"]
        if "guide" not in x:
            continue
        assert x["guide"] and set(x["guide"]) <= {"when", "not", "cost", "needs"}, name
        for part, text in x["guide"].items():
            assert set(text) == {"de", "en"} and text["de"].strip() and text["en"].strip(), (name, part)


def test_site_does_not_offer_start_bat():
    """Owner, 2026-12-15: start.bat is no installation method on the website (the file itself stays)."""
    texts = [p.read_text(encoding="utf-8") for p in sorted((ROOT / "site").rglob("*")) if p.is_file() and "dist" not in p.parts
             and p.suffix in (".html", ".json", ".css")]
    assert not any("start.bat" in text for text in texts)


def _conditions(c):
    if not c:
        return
    yield c
    for k in ("all", "any"):
        for x in c.get(k, []):
            yield from _conditions(x)
    if "not" in c:
        yield from _conditions(c["not"])


def test_conditions_name_existing_options_and_profiles():
    for o in OPTIONS["options"]:
        for field in ("when", "required_when"):
            for c in _conditions(o.get(field)):
                if "profile" in c:
                    assert c["profile"] in PROFILES, (o["key"], c)
                for k in ("key", "set"):
                    if k in c:
                        assert c[k] in OFFERED, (o["key"], c)
                if "key" in c and OFFERED[c["key"]]["type"] == "enum":
                    allowed = {v["v"] for v in OFFERED[c["key"]]["values"]}
                    for v in [c.get("eq"), c.get("ne"), *c.get("in", [])]:
                        assert v is None or v in allowed, (o["key"], c)


def test_every_variable_is_offered_or_explained():
    code, _ = _code_vars()
    sources = {
        "compose.yaml": _compose_vars(),
        ".env.example": _env_example_vars(),
        "README › Configuration": _readme_config_vars(),
        "backend/app": code,
    }
    for name, examples in _example_files().items():
        sources[f"examples/{name}"] = set(examples)
    missing = {src: sorted(n for n in names if n not in OFFERED and n not in NOT_OFFERED) for src, names in sources.items()}
    assert not any(missing.values()), f"add these to site/options.json (options or not_offered with a reason): {missing}"
    assert all(reason.strip() for reason in NOT_OFFERED.values())


def test_no_option_names_a_variable_that_does_not_exist():
    _, code_text = _code_vars()
    known = _compose_vars() | _env_example_vars() | _readme_config_vars()
    for key in list(OFFERED) + list(NOT_OFFERED):
        assert key in known or re.search(r"\b" + re.escape(key) + r"\b", code_text), f"{key} is nowhere in compose.yaml, .env.example, README or the code"


def test_retired_variables_are_never_offered():
    sys.path.insert(0, str(ROOT / "backend"))
    from app import config
    for old in list(config.RETIRED) + list(config.RENAMED):
        assert old in NOT_OFFERED and old not in OFFERED, old


def test_profiles_match_compose():
    services_by_profile: dict[str, set[str]] = {}
    for name, svc in COMPOSE["services"].items():
        for p in svc.get("profiles", []):
            services_by_profile.setdefault(p, set()).add(name)
    assert set(services_by_profile) == set(PROFILES), "profiles in compose.yaml and site/options.json differ"
    for pid, services in services_by_profile.items():
        assert set(PROFILES[pid]["services"]) == services, pid


def test_defaults_match_compose():
    """Where compose.yaml gives a default (${VAR:-default}), the configurator shows the same one."""
    for var, default in re.findall(r"\$\{([A-Z][A-Z0-9_]*):-([^}$]*)\}", COMPOSE_TEXT):
        if var in OFFERED and OFFERED[var].get("derived") is None:
            assert OFFERED[var]["default"] == default, (var, default, OFFERED[var]["default"])


def test_presets_are_the_example_files():
    examples = _example_files()
    assert {Path(p["file"]).name for p in OPTIONS["presets"]} == set(examples), "every examples/*.env is a preset and back"
    for name, values in examples.items():
        for key in values:
            assert key in OFFERED, f"examples/{name}: {key} must be an offered option so the configurator can show it"
        for profile in filter(None, values.get("COMPOSE_PROFILES", "").split(",")):
            assert profile in PROFILES, (name, profile)


def test_helper_files_cover_the_mounts():
    """Every file of the repository that compose.yaml mounts is offered next to compose.yaml."""
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        import build_site
    finally:
        sys.path.pop(0)
    helpers = build_site.helper_files()
    for pid, files in helpers.items():
        assert files, f"profile {pid}: its \"files\" match nothing"
    offered = {p for files in helpers.values() for p in files}
    for name, svc in COMPOSE["services"].items():
        for vol in svc.get("volumes", []):
            src = vol.split(":", 1)[0] if isinstance(vol, str) else ""
            if src.startswith("./"):
                path = ROOT / src[2:]
                files = [p.relative_to(ROOT).as_posix() for p in ([path] if path.is_file() else path.rglob("*")) if p.is_file()]
                assert files, (name, src)
                for f in files:
                    assert f in offered, f"{name} mounts {f}; add it to \"files\" of its profile in site/options.json"
                profile = (svc.get("profiles") or [None])[0]
                assert profile in helpers, (name, src)


class _Refs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs: list[tuple[str, str, str]] = []

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k in ("src", "href", "action", "poster", "srcset", "data") and v:
                self.refs.append((tag, k, v))


ALLOWED_LINK_HOSTS = {"github.com", "open-todo.app"}


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site") / "dist"
    r = subprocess.run([sys.executable, str(ROOT / "scripts/build_site.py"), "--out", str(out), "--ref", "v0.1.0"],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return out


def test_build_site_writes_the_pages(site):
    for p in ("index.html", "en/index.html", "install.html", "en/install.html", "license.html", "en/license.html",
              "configurator.html", "konfigurator.html", "en/configurator.html", "demo/index.html", "site.css", "icon.svg"):
        assert (site / p).is_file(), p
    page = (site / "configurator.html").read_text(encoding="utf-8")
    assert "__DOCS_DATA__" not in page and "<!--SITE-NAV-->" not in page
    m = re.search(r'<script id="docs-data" type="application/json">(.*?)</script>', page, re.S)
    assert m
    data = json.loads(m.group(1))
    assert data["files"]["compose.yaml"] == COMPOSE_TEXT
    assert data["ref"] == "v0.1.0" and data["ref_kind"] == "tag"
    assert data["options"] == OPTIONS
    assert 'class="sitenav"' in (site / "konfigurator.html").read_text(encoding="utf-8")


def test_no_request_to_another_host(site):
    for page in sorted(site.rglob("*.html")):
        if "demo" in page.relative_to(site).parts:
            continue
        text = page.read_text(encoding="utf-8")
        p = _Refs()
        p.feed(text)
        for tag, attr, value in p.refs:
            u = urlparse(value)
            if not u.scheme and not value.startswith("//"):
                continue  # relative: the same site
            assert u.scheme in ("https", "data", "mailto") or value.startswith("data:"), (page, tag, value)
            if u.scheme == "https":
                assert tag == "a" and attr == "href", f"{page}: <{tag} {attr}={value}> loads from another host"
                assert u.hostname in ALLOWED_LINK_HOSTS, f"{page}: link to {u.hostname}"
        css = re.findall(r"url\(\s*['\"]?([^'\")]+)", text) + re.findall(r"@import\s+['\"]?([^'\";]+)", text)
        assert all(not re.match(r"(https?:)?//", c) for c in css), (page, css)
        scripts = re.sub(r'<script id="docs-data" type="application/json">.*?</script>', "", text, flags=re.S)
        for call in ("fetch(", "XMLHttpRequest", "sendBeacon", "WebSocket(", "EventSource(", "import("):
            assert call not in scripts, (page, call)
    css = (site / "site.css").read_text(encoding="utf-8")
    assert not re.search(r"url\(\s*['\"]?(https?:)?//", css) and "@import" not in css
