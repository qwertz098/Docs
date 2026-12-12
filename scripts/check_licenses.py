#!/usr/bin/env python3
"""Fails when a Python package the server needs at run time has a licence outside the allowed list.

    backend/.venv/bin/python scripts/check_licenses.py

Allowed (Konventionen): MIT, Apache-2.0, BSD, ISC, Zlib. Accepted exceptions (decided by Kristian): MPL-2.0 for any
package used unmodified (2026-12-12, „Alle ok“; before only certifi), PSF-2.0, MIT-0, 0BSD, CC0-1.0, MIT-CMU for
Pillow. A licence expression passes when every
part joined by AND passes and, for OR, at least one choice passes. Libraries bundled inside binary wheels (OpenBLAS in
numpy, the image libraries in Pillow, PDFium's libraries in pypdfium2) are listed as notes; their texts are in
THIRD_PARTY_NOTICES. The web app's packages are checked by `npm run licenses` in frontend/."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from third_party_notices import BUNDLED, ROOT, python_licence, python_packages  # noqa: E402

ALLOWED = {"MIT", "Apache-2.0", "BSD", "BSD-2-Clause", "BSD-3-Clause", "ISC", "Zlib"}
EXCEPTIONS = {"PSF-2.0": None, "MIT-0": None, "0BSD": None, "CC0-1.0": None, "MPL-2.0": None, "MIT-CMU": {"pillow"}}


def ok(licence: str, package: str) -> bool:
    expr = licence.strip()
    if not expr or expr == "UNKNOWN":
        return False
    if re.search(r"\bOR\b", expr):
        return any(ok(x.strip(" ()"), package) for x in re.split(r"\bOR\b", expr))
    if re.search(r"\bAND\b", expr):
        return all(ok(x.strip(" ()"), package) for x in re.split(r"\bAND\b", expr))
    name = expr.strip(" ()")
    if name in ALLOWED:
        return True
    if name in EXCEPTIONS:
        only = EXCEPTIONS[name]
        return only is None or package in only
    return False


def main() -> None:
    python = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "backend" / ".venv" / "bin" / "python")
    if not Path(python).exists():
        python = sys.executable
    bad = []
    packages = python_packages(python)
    for p in packages:
        lic = python_licence(p)
        if not ok(lic, p["key"]):
            bad.append(f"  {p['name']} {p['version']}: {lic}")
    for key, what in sorted(BUNDLED.items()):
        print(f"note: {key} bundles {what}")
    if bad:
        print("Licences outside the allowed list:\n" + "\n".join(bad), file=sys.stderr)
        sys.exit(1)
    print(f"{len(packages)} Python packages: licences ok")


if __name__ == "__main__":
    main()
