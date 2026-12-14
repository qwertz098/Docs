"""IBANs of all IBAN countries, checked offline: format and length per country, the ISO 13616 check digits, the
national check digits of the account number where the rule is public and certain, and the bank (name, BIC) from the
bank directory.

The formats and the bank directories come from the national registries as collected by the schwifty project (MIT),
shipped as app/data/bank_directory.json.gz (built by scripts/bank_directory.py). For German IBANs the Bundesbank
bank code file, if an administrator uploaded it (data/blz.txt), wins: it is the official source and also has the
place. Problems are returned as a code plus values; the text is made in the reader's language (i18n.bank_text).
"""
import gzip
import json
import re
from functools import lru_cache
from pathlib import Path

from .config import settings

DIRECTORY = Path(__file__).with_name("data") / "bank_directory.json.gz"


def norm(iban: str | None) -> str:
    return re.sub(r"\s+", "", (iban or "")).upper()


@lru_cache(maxsize=1)
def directory() -> dict:
    try:
        return json.loads(gzip.decompress(DIRECTORY.read_bytes()))
    except OSError:
        return {"source": None, "countries": {}, "banks": {}}


def countries() -> dict:
    return directory()["countries"]


@lru_cache(maxsize=200)
def _bban_regex(spec: str) -> re.Pattern:
    """ISO 13616 notation ("5!n5!n11!c2!n") as a regular expression."""
    out = ""
    for length, fixed, kind in re.findall(r"(\d+)(!?)([nace])", spec):
        cls = {"n": "[0-9]", "a": "[A-Z]", "c": "[A-Za-z0-9]", "e": " "}[kind]
        out += f"{cls}{{{length}}}" if fixed else f"{cls}{{1,{length}}}"
    return re.compile(out)


def _mod97(x: str) -> int:
    return int("".join(str(int(c, 36)) for c in x)) % 97


# --- national check digits (after schwifty, MIT; only where the rule is certain; DE has ~150 bank-specific methods: skipped)

def _weighted(digits: str, weights: list[int], mod: int) -> int:
    return sum(int(d) * w for d, w in zip(digits, weights)) % mod


def _be(b: str) -> bool:
    r = int(b[:10]) % 97
    return f"{r or 97:02d}" == b[10:12]


_FR_LETTERS = {c: str(v) for c, v in zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "12345678912345678923456789")}


def _fr(b: str) -> bool:
    num = lambda s: int("".join(_FR_LETTERS.get(c, c) for c in s))  # noqa: E731
    r = (89 * num(b[0:5]) + 15 * num(b[5:10]) + 3 * num(b[10:21])) % 97
    return f"{97 - r:02d}" == b[21:23]


_IT_ODD = [1, 0, 5, 7, 9, 13, 15, 17, 19, 21, 2, 4, 18, 20, 11, 3, 6, 8, 12, 14, 16, 10, 22, 25, 24, 23]


def _it(b: str) -> bool:
    total = 0
    for i, c in enumerate(b[1:23]):
        v = int(c) if c.isdigit() else ord(c) - 65
        total += v if i % 2 else _IT_ODD[v]
    return chr(65 + total % 26) == b[0]


def _es(b: str) -> bool:
    w = [1, 2, 4, 8, 5, 10, 9, 7, 3, 6]
    fix = lambda n: {11: 0, 10: 1}.get(n, n)  # noqa: E731
    d1 = fix(11 - _weighted(b[0:8], w[2:], 11))
    d2 = fix(11 - _weighted(b[10:20], w, 11))
    return f"{d1}{d2}" == b[8:10]


def _no(b: str) -> bool:
    r = _weighted(b[0:10], [5, 4, 3, 2, 7, 6, 5, 4, 3, 2], 11)
    d = 11 - r
    return d != 10 and str(d % 11) == b[10]


def _fi(b: str) -> bool:
    digits = b[0:13]
    total = sum(sum(divmod(int(c) * (2 - i % 2), 10)) for i, c in enumerate(reversed(digits)))
    return str((10 - total % 10) % 10) == b[13]


def _ee(b: str) -> bool:
    w = [7, 3, 1] * 6
    r = sum(int(c) * w[i] for i, c in enumerate(reversed(b[2:15]))) % 10
    return str(r and 10 - r) == b[15]


def _pl(b: str) -> bool:
    r = _weighted(b[0:7], [3, 9, 7, 1, 3, 9, 7], 10)
    return str(r and 10 - r) == b[7]


def _cz(b: str) -> bool:
    w = [6, 3, 7, 9, 10, 5, 8, 4, 2, 1]
    return _weighted(b[4:10], w[4:], 11) == 0 and _weighted(b[10:20], w, 11) == 0


def _is(b: str) -> bool:
    kt = b[12:22]
    r = _weighted(kt[:8], [3, 2, 7, 6, 5, 4, 3, 2], 11)
    return str(r and 11 - r) == kt[8]


NATIONAL = {"BE": _be, "FR": _fr, "MC": _fr, "IT": _it, "SM": _it, "ES": _es, "NO": _no, "FI": _fi, "EE": _ee, "PL": _pl,
            "CZ": _cz, "SK": _cz, "IS": _is}


def issue(iban: str | None) -> tuple[str, tuple] | None:
    """None if the IBAN is right as far as can be checked offline; otherwise (code, values) of the first problem:
    format, country, length (country, expected, actual), check, bban (country), national (country)."""
    x = norm(iban)
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{8,30}", x):
        return "format", ()
    spec = countries().get(x[:2])
    if spec is None and countries():
        return "country", (x[:2],)
    if spec and len(x) != spec["length"]:
        return "length", (x[:2], spec["length"], len(x))
    if _mod97(x[4:] + x[:4]) != 1:
        return "check", ()
    if spec and not _bban_regex(spec["bban"]).fullmatch(x[4:]):
        return "bban", (x[:2],)
    check = NATIONAL.get(x[:2])
    if check and not check(x[4:]):
        return "national", (x[:2],)
    return None


def has_national_check(country: str) -> bool:
    return country in NATIONAL


# --- banks -------------------------------------------------------------------------------------------------------

def _blz_path() -> Path:
    return settings.data_dir / "blz.txt"


_blz_cache: dict = {"mtime": None, "data": {}}


def _bundesbank(code: str) -> dict | None:
    path = _blz_path()
    if not path.exists():
        return None
    mt = path.stat().st_mtime
    if _blz_cache["mtime"] != mt:
        data = {}
        for line in path.read_bytes().decode("latin-1").splitlines():
            if len(line) >= 150 and line[8] == "1":  # main entry of the bank code
                data[line[0:8]] = {"name": line[9:67].strip(), "place": line[72:107].strip(), "bic": line[139:150].strip() or None,
                                   "source": "bundesbank"}
        _blz_cache.update(mtime=mt, data=data)
    return _blz_cache["data"].get(code)


def bank_code(iban: str) -> str | None:
    x = norm(iban)
    spec = countries().get(x[:2])
    if not spec or "bank" not in spec or len(x) != spec["length"]:
        return None
    s, e = spec["bank"]
    return x[4 + s:4 + e]


def bank_of(iban: str) -> dict | None:
    """Bank name, BIC (and for Germany with the Bundesbank file: place) of an IBAN, or None when not known."""
    x = norm(iban)
    code = bank_code(x)
    if not code:
        return None
    cc = x[:2]
    if cc == "DE" and (hit := _bundesbank(code)):
        return hit
    banks = directory()["banks"].get(cc) or {}
    hit = banks.get(code)
    spec = countries()[cc]
    if hit is None and "branch" in spec:  # some registries list bank and branch code together (SI)
        s, e = spec["branch"]
        hit = banks.get(code + x[4 + s:4 + e])
    if hit is None:
        return None
    return {"name": hit[0], "place": None, "bic": hit[1], "source": "directory"}


def coverage() -> dict:
    """What the directory knows: IBAN countries, those with a bank directory, those with national check digits."""
    d = directory()
    return {"source": d.get("source"), "iban_countries": sorted(d["countries"]), "bank_countries": sorted(d["banks"]),
            "national_check": sorted(NATIONAL), "bundesbank_file": _blz_path().exists()}
