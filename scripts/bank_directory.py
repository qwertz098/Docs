#!/usr/bin/env python3
"""Builds backend/app/data/bank_directory.json.gz: the IBAN formats of all IBAN countries and the bank directories
(bank code -> bank name, BIC) that the schwifty project collects from the national registries.

    python scripts/bank_directory.py schwifty-2026.11.4-py3-none-any.whl

schwifty itself (MIT) cannot be a dependency of Docs: it needs pycountry (LGPL-2.1). Its data files are MIT as well,
so Docs ships a compact copy of them, rebuilt with this script when a new schwifty release has fresher registries
(download the wheel with `pip download --no-deps schwifty`). The national check digit rules in app/iban.py follow
schwifty's implementation (MIT, attributed in THIRD_PARTY_NOTICES).
"""
import gzip
import itertools
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "backend" / "app" / "data" / "bank_directory.json.gz"


def _v2(data: dict) -> list[dict]:
    def expand(entry: dict) -> list[dict]:
        values = entry.pop(data["expand_from"])
        entry.setdefault("primary", False)
        return [{**entry, data["expand_into"]: v} for v in values]
    return list(itertools.chain.from_iterable(expand(e) for e in data["entries"]))


def _merge(a: dict, b: dict) -> dict:
    out = dict(a)
    for k, v in b.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def build(wheel: Path) -> dict:
    z = zipfile.ZipFile(wheel)
    version = next(n for n in z.namelist() if n.endswith(".dist-info/METADATA"))
    version = next(line.split(":", 1)[1].strip() for line in z.read(version).decode().splitlines() if line.startswith("Version:"))
    spec = _merge(json.loads(z.read("schwifty/iban_registry/generated.json")), json.loads(z.read("schwifty/iban_registry/overwrite.json")))
    countries = {}
    for cc, d in sorted(spec.items()):
        pos = d.get("positions") or {}
        countries[cc] = {"length": d["iban_length"], "bban": d["bban_spec"], "sepa": bool(d.get("in_sepa_zone")),
                         **{k: pos[v] for k, v in (("bank", "bank_code"), ("branch", "branch_code"), ("check", "national_checksum_digits"))
                            if pos.get(v) and pos[v][1] > pos[v][0]}}
    banks: dict[str, dict[str, list]] = {}
    rank: dict[tuple, tuple] = {}
    for name in sorted(n for n in z.namelist() if n.startswith("schwifty/bank_registry/") and n.endswith(".json")):
        raw = json.loads(z.read(name))
        for e in (_v2(raw) if name.endswith(".v2.json") else raw):
            cc, code = e.get("country_code"), (e.get("bank_code") or "").strip()
            if not cc or not code:
                continue
            # one entry per bank code: an active primary office first, then any active entry, then a closed one
            r = (e.get("status", "active") == "active", bool(e.get("primary")), bool(e.get("bic")))
            if (cc, code) in rank and rank[(cc, code)] >= r:
                continue
            rank[(cc, code)] = r
            bic = (e.get("bic") or "").strip().upper() or None
            if bic and len(bic) == 11 and bic.endswith("XXX"):
                bic = bic[:8]
            banks.setdefault(cc, {})[code] = [(e.get("name") or e.get("short_name") or "").strip(), bic]
    return {"source": f"schwifty {version} (MIT, https://github.com/mdomke/schwifty)", "countries": countries,
            "banks": {cc: dict(sorted(v.items())) for cc, v in sorted(banks.items())}}


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    data = build(Path(sys.argv[1]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()
    OUT.write_bytes(gzip.compress(raw, compresslevel=9, mtime=0))
    print(f"{OUT.relative_to(ROOT)}: {len(data['countries'])} IBAN countries, bank directories for "
          f"{len(data['banks'])} countries ({sum(len(v) for v in data['banks'].values())} bank codes), {OUT.stat().st_size // 1024} KiB")


if __name__ == "__main__":
    main()
