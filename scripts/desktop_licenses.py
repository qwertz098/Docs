#!/usr/bin/env python3
"""Licences of the desktop app (desktop/): fails when a Rust crate the app ships, or the Tauri CLI, has a licence
outside the allowed list, and writes desktop/third-party.json, from which scripts/third_party_notices.py makes the
section "Desktop app" of THIRD_PARTY_NOTICES.

    python3 scripts/desktop_licenses.py            # check, then write desktop/third-party.json
    python3 scripts/desktop_licenses.py --check    # check, and fail when desktop/third-party.json is out of date

Needs cargo (the crates are read with `cargo metadata` from desktop/src-tauri/Cargo.lock; their licence files from
cargo's download folder, `cargo fetch` first). Shipped crates are the normal dependencies of the app for Windows,
Linux and macOS – not build scripts, not procedural macros (they run only while compiling); all crates are checked.

Allowed (Konventionen): MIT, Apache-2.0, BSD, ISC, Zlib; accepted exceptions MPL-2.0 (unmodified), MIT-0, 0BSD,
CC0-1.0, and "Apache-2.0 WITH LLVM-exception" (Apache-2.0 with an extra permission only). PENDING lists licences
that are not on the list yet and wait for Kristian's decision: they are reported on every run, `--strict` fails."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CRATE = ROOT / "desktop" / "src-tauri"
OUT = ROOT / "desktop" / "third-party.json"
TARGETS = ["x86_64-pc-windows-msvc", "x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu", "aarch64-apple-darwin", "x86_64-apple-darwin"]
ALLOWED = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "Zlib", "MPL-2.0", "MIT-0", "0BSD", "CC0-1.0",
           "Apache-2.0 WITH LLVM-exception"}
# Not on the list; Kristian decides (reported on every run). Unicode-3.0: the Unicode data in the ICU4X crates
# (icu_*, via url → idna, and unicode-ident), a permissive OSI licence – there is no URL parsing in Rust without it.
PENDING = {"Unicode-3.0": "Unicode data files (ICU4X via url/idna, unicode-ident): permissive, OSI-approved"}
LICENSE_NAME = re.compile(r"^(LICEN[CS]E|COPYING|NOTICE|COPYRIGHT|UNLICENSE)", re.I)


def norm(expr: str) -> str:
    """Old Cargo spellings ("MIT/Apache-2.0", "Apache-2.0 / MIT") as SPDX expressions."""
    return re.sub(r"\s*/\s*", " OR ", expr.strip())


RANK = {"ok": 0, "pending": 1, "bad": 2}


def verdict(expr: str) -> str:
    """ok | pending | bad for an SPDX expression: AND needs every part, OR takes the best part, "X WITH exception"
    counts as X (an exception only adds permissions)."""
    toks = re.findall(r"\(|\)|[^\s()]+", expr)
    pos = 0

    def peek():
        return toks[pos] if pos < len(toks) else None

    def atom() -> str:
        nonlocal pos
        tok = peek()
        if tok is None:
            return "bad"
        pos += 1
        if tok == "(":
            v = any_of()
            pos += 1  # ")"
            return v
        name = tok
        if peek() == "WITH":
            pos += 2
            name = f"{tok} WITH {toks[pos - 1]}"
        if name in ALLOWED:
            return "ok"
        base = name.split(" WITH ")[0]
        return "ok" if base in ALLOWED else "pending" if base in PENDING else "bad"

    def all_of() -> str:
        nonlocal pos
        v = atom()
        while peek() == "AND":
            pos += 1
            v = max(v, atom(), key=RANK.get)
        return v

    def any_of() -> str:
        nonlocal pos
        v = all_of()
        while peek() == "OR":
            pos += 1
            v = min(v, all_of(), key=RANK.get)
        return v

    return any_of()


def metadata(target: str | None) -> dict:
    cmd = ["cargo", "metadata", "--format-version", "1", "--locked", "--manifest-path", str(CRATE / "Cargo.toml")]
    if target:
        cmd += ["--filter-platform", target]
    return json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout)


def shipped(meta: dict) -> set[str]:
    """Package ids reached from the app through normal dependencies, without procedural macros."""
    pkgs = {p["id"]: p for p in meta["packages"]}
    nodes = {n["id"]: n for n in meta["resolve"]["nodes"]}
    root = meta["resolve"]["root"]
    seen, todo = set(), [root]
    while todo:
        pid = todo.pop()
        if pid in seen:
            continue
        seen.add(pid)
        for d in nodes[pid]["deps"]:
            normal = any(k["kind"] is None for k in d["dep_kinds"])
            macro = any("proc-macro" in t["kind"] for t in pkgs[d["pkg"]]["targets"])
            if normal and not macro:
                todo.append(d["pkg"])
    seen.discard(root)
    return seen


def texts(pkg: dict) -> list[dict]:
    folder = Path(pkg["manifest_path"]).parent
    out = []
    for f in sorted(folder.iterdir()) if folder.is_dir() else []:
        if f.is_file() and LICENSE_NAME.match(f.name) and f.suffix not in (".rs", ".toml", ".json"):
            out.append({"name": f.name, "text": f.read_text(encoding="utf-8", errors="replace")})
    return out


def npm_tools() -> list[dict]:
    lock = json.loads((ROOT / "desktop" / "package-lock.json").read_text())
    return [{"name": k.rsplit("node_modules/", 1)[-1], "version": v.get("version", ""), "licence": v.get("license", "UNKNOWN")}
            for k, v in sorted(lock["packages"].items()) if k]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="fail when desktop/third-party.json is out of date")
    ap.add_argument("--strict", action="store_true", help="also fail on licences that wait for a decision")
    a = ap.parse_args()
    full = metadata(None)
    pkgs = {p["id"]: p for p in full["packages"]}
    ship: set[str] = set()
    for t in TARGETS:
        ship |= shipped(metadata(t))
    bad, pending = [], {}
    for p in full["packages"]:
        if p["source"] is None:  # the app itself
            continue
        lic = norm(p.get("license") or "UNKNOWN")
        v = verdict(lic)
        where = "shipped" if p["id"] in ship else "build only"
        if v == "bad":
            bad.append(f"  {p['name']} {p['version']} ({where}): {lic}")
        elif v == "pending":
            pending.setdefault(lic, []).append(f"{p['name']} {p['version']}" + ("" if p["id"] in ship else " (build only)"))
    tools = npm_tools()
    for t in tools:
        if verdict(norm(t["licence"])) != "ok":
            bad.append(f"  npm {t['name']} {t['version']}: {t['licence']}")
    for lic, names in pending.items():
        print(f"DECISION NEEDED (Kristian): {lic} – {PENDING.get(lic.split(' AND ')[-1].strip('() '), lic)}: {', '.join(sorted(names))}")
    if bad:
        print("Licences outside the allowed list:\n" + "\n".join(bad), file=sys.stderr)
        sys.exit(1)
    if a.strict and pending:
        sys.exit(1)
    crates, store = [], {}

    def keep(body: str) -> str:
        body = body.replace("\r\n", "\n").strip("\n")
        sha = hashlib.sha256(re.sub(r"\s+", " ", body).strip().encode()).hexdigest()[:12]
        store.setdefault(sha, body)
        return sha

    for pid in sorted(ship, key=lambda i: (pkgs[i]["name"], pkgs[i]["version"])):
        p = pkgs[pid]
        files = texts(p)
        crates.append({"name": p["name"], "version": p["version"], "licence": norm(p.get("license") or ""),
                       "authors": p.get("authors") or [], "url": p.get("repository") or p.get("homepage") or "",
                       "texts": [{"name": f["name"], "sha": keep(f["text"])} for f in files if f["text"].strip()],
                       "copyright": [ln for f in files for ln in f["text"].splitlines() if re.match(r"\s*(Copyright\b|©)", ln, re.I)
                                     and not re.search(r"copyright (notice|holder|owner|and)|\[yyyy\]|<year>", ln, re.I)][:3]})
    # crates without a licence file of their own: the standard text of their licence (from a crate that ships it)
    standard = {}
    for lic in ("MIT", "Apache-2.0"):
        donor = next((c for c in crates if c["licence"] == lic and len(c["texts"]) == 1), None)
        if donor:
            standard[lic] = donor["texts"][0]["sha"]
    missing = [c["name"] for c in crates if not c["texts"]]
    data = {"note": "Generated by scripts/desktop_licenses.py from desktop/src-tauri/Cargo.lock; do not edit by hand.",
            "crates": crates, "standard_texts": standard, "texts": dict(sorted(store.items())), "build_tools": tools}
    text = json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    if a.check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            print("desktop/third-party.json is out of date: run scripts/desktop_licenses.py", file=sys.stderr)
            sys.exit(1)
        print(f"{len(crates)} shipped crates, {len(full['packages']) - 1} crates checked: ok; desktop/third-party.json up to date")
        return
    OUT.write_text(text, encoding="utf-8")
    digest = hashlib.sha256(text.encode()).hexdigest()[:12]
    print(f"{len(crates)} shipped crates ({len(full['packages']) - 1} checked), {len(tools)} npm build tools: licences ok; "
          f"wrote {OUT.relative_to(ROOT)} ({digest}); without licence file in the crate: {len(missing)}")


if __name__ == "__main__":
    main()
