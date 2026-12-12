"""More text recognition languages for Tesseract, loaded at run time (Kristian 2026-12-11: "Sprachpakete über
DOCS_OCR_LANGS laden"). The image itself keeps only German and English (plus `osd`).

Two ways in, one code path:
- `python -m app.tessdata fetch [lang …]` – the one-shot Compose service `tessdata-fetch` – takes the languages from
  its arguments or DOCS_OCR_LANGS (for example `fra spa ita chi_sim jpn`), downloads the missing `<lang>.traineddata`
  files into DOCS_TESSDATA_DIR (the volume `tessdata`, default /tessdata) and copies the built-in `deu`, `eng` and
  `osd` next to them, so Tesseract finds every language in one folder (reading.py picks the folder per call).
- Settings › Administration › Text recognition languages (and the desktop app's settings) use the commands
  `ocr.languages` (built-in, installed, available with size, the running download), `ocr.languages_install` and
  `ocr.languages_remove` – administrators, people only (never an agent). They install only the languages of the
  list below, always checked against its checksum, as a background job; the built-in languages are never removed.
  Docs mounts the volume writable, the sandbox read-only.

Source: the official repository tesseract-ocr/tessdata_fast (Apache-2.0), pinned to the tag 4.1.0, not a branch.
`tessdata_fast` on purpose: it is the model family Debian's own tesseract-ocr-deu/-eng packages ship (the built-in
languages come from it), so all languages behave alike; its files are 1–8 MB instead of 10–50 MB (`tessdata_best`),
and they recognise several times faster on a NAS or a Raspberry Pi with nearly the same accuracy on printed letters.
DOCS_TESSDATA_URL may point to a mirror (https only).

Files already present are skipped. Every file of the list below is checked against its SHA-256 and size (taken from
the tag 4.1.0). Other languages are loaded only from an administrator's own mirror (DOCS_TESSDATA_URL set), and then
only with a plausible traineddata header (Kristian 2026-12-12: "3 ok"). A download that fails is
reported and the service still ends with 0, so Docs starts with the languages it has (Settings › Status shows the
missing ones)."""
import hashlib
import os
import re
import shutil
import struct
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import httpx

from . import schemas as s
from .commands import CommandError, Context, command

DEFAULT_URL = "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0"
BUILTIN = ("deu", "eng", "osd")
MAX_BYTES = 100 * 1024 * 1024
MAX_LANGS = 30
NAME = re.compile(r"[a-z]{3}(_[a-z]{3,4})?(_vert)?")

# tessdata_fast 4.1.0: SHA-256 and size of the documented languages and their neighbours
PINNED: dict[str, tuple[str, int]] = {
    "cat": ("250db73cd5b380d2798581295dc12f20d0828cdb335a65d833d12dfdbf57117d", 1146012),
    "ces": ("934bcaf97ef3348413263331131c9fa7f55f30db333c711929c124fb635f7e1b", 3795684),
    "chi_sim": ("a5fcb6f0db1e1d6d8522f39db4e848f05984669172e584e8d76b6b3141e1f730", 2469156),
    "chi_sim_vert": ("20590de84725bab69cde93bd6e8ed360a13cc5421a7e7364ddeb93e9af53d6da", 1927902),
    "chi_tra": ("529c5b5797d64b126065cd55f2bb4c7fd7b15790798091b1ff259941a829330b", 2366642),
    "chi_tra_vert": ("1df02a4b210e5c217b783819538b63e9dfe6904e2b5e53b62664f1b9f7a989d0", 1824756),
    "dan": ("acb1fd074487a31d1294fcdfd7d7c673467ffd8aeacb2ccd61ebcbf04eb4e2fa", 2580059),
    "deu": ("19d219bbb6672c869d20a9636c6816a81eb9a71796cb93ebe0cb1530e2cdb22d", 1525436),
    "ell": ("4fba8a0b461038d51f1c20d043d4f2ac38c4e778f1b90830847f7bd8fa3ba726", 1419514),
    "eng": ("7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2", 4113088),
    "fin": ("61a04cd62b507c3d9ae0e1cda399e6715ebf49dea9df47897c8acdcd3bd3e13c", 7865732),
    "fra": ("ced037562e8c80c13122dece28dd477d399af80911a28791a66a63ac1e3445ca", 1130365),
    "hrv": ("9e515d9832ce259dbab550b1cc6b998f8b929faf2edacaaca981b05adb130571", 4103348),
    "hun": ("35067e7cfe102dcdc953f9a758fdfaa6296b17a1ee6d874ee780fa306430b9fb", 5296273),
    "ita": ("b8f89e1e785118dac4d51ae042c029a64edb5c3ee42ef73027a6d412748d8827", 2701314),
    "jpn": ("1f5de9236d2e85f5fdf4b3c500f2d4926f8d9449f28f5394472d9e8d83b91b4d", 2471260),
    "jpn_vert": ("bf1e2640954691797e2dc14f38533e601b59ee37958698ae0f0b81dc6f09c71b", 3037480),
    "kor": ("6b85e11d9bbf07863b97b3523b1b112844c43e713df8b66418a081fd1060b3b2", 1677415),
    "nld": ("ced0e5e046a84c908a6aa7accbef9a232c4a5d9a8276691b81c6ee64d02963f6", 6050296),
    "nor": ("0451eb4f8049ae78196806bf878a389a2f40f1386fe038568cf4441226ba6ef2", 3610079),
    "osd": ("9cf5d576fcc47564f11265841e5ca839001e7e6f38ff7f7aacf46d15a96b00ff", 10562727),
    "pol": ("c4476cdbc0e33d898d32345122b7be1cbf85ace15f920f06c7714756e1ef79b2", 4765518),
    "por": ("c4932b937207a9514b7514d518b931a99938c02a28a5a5a553f8599ed58b7deb", 1982756),
    "ron": ("9adfde6b51ba4b97efd10ea37c3070fd3fc2bad7815e81f5c3c198cd96216cc9", 2376323),
    "rus": ("e16e5e036cce1d9ec2b00063cf8b54472625b9e14d893a169e2b0dedeb4df225", 3861738),
    "slk": ("fbcc400a9c74c6a13d922fcb1211b655d1b165387b675ed75cd2dbd756b974a5", 4427661),
    "slv": ("b937632c17ce5fdf20535d25feec044da10a0c4c8234f4302d5606fd671cf60d", 3003829),
    "spa": ("6f2e04d02774a18f01bed44b1111f2cd7f3ba7ac9dc4373cd3f898a40ea6b464", 2294433),
    "swe": ("f7304988d41f833efebcc2d529df54b1903ecebbc3da1faabd19a0fddd4fe586", 4167034),
    "tur": ("7393381111e1152420fc4092cb44eef4237580d21b92bf30d7d221aad192c6b7", 4550554),
    "ukr": ("d59e53e2bded32f4445f124b4b00240fcac7e8044c003ab822ccb94f0b3db59b", 3825102),
}


def requested(raw: str | None = None) -> list[str]:
    """The languages in DOCS_OCR_LANGS (spaces, commas or plus signs between them); invalid names are left out."""
    raw = os.environ.get("DOCS_OCR_LANGS", "") if raw is None else raw
    out: list[str] = []
    for x in re.split(r"[\s,;+]+", raw.strip().lower()):
        if x and NAME.fullmatch(x) and x not in out:
            out.append(x)
    return out[:MAX_LANGS]


def invalid(raw: str | None = None) -> list[str]:
    raw = os.environ.get("DOCS_OCR_LANGS", "") if raw is None else raw
    return [x for x in re.split(r"[\s,;+]+", raw.strip().lower()) if x and not NAME.fullmatch(x)]


def target_dir() -> Path:
    return Path(os.environ.get("DOCS_TESSDATA_DIR", "").strip() or "/tessdata")


def builtin_dir() -> Path | None:
    """Where the image's Tesseract keeps its own languages (Debian: /usr/share/tesseract-ocr/5/tessdata)."""
    for p in sorted(Path("/usr/share/tesseract-ocr").glob("*/tessdata"), reverse=True):
        if p.is_dir():
            return p
    return None


def plausible(data: bytes) -> bool:
    """A traineddata file starts with the number of its parts (int32) and their offsets (int64, -1 = absent)."""
    if len(data) < 4 + 8:
        return False
    (n,) = struct.unpack("<i", data[:4])
    if not 1 <= n <= 64 or len(data) < 4 + 8 * n:
        return False
    offsets = struct.unpack(f"<{n}q", data[4:4 + 8 * n])
    return all(o == -1 or 4 + 8 * n <= o < len(data) for o in offsets) and any(o != -1 for o in offsets)


def _good(path: Path, lang: str) -> bool:
    if not path.is_file() or path.stat().st_size == 0:
        return False
    pin = PINNED.get(lang)
    if pin is None:
        return True
    return path.stat().st_size == pin[1] and hashlib.sha256(path.read_bytes()).hexdigest() == pin[0]


def _download(client: httpx.Client, url: str, progress: Callable[[int], None] | None = None) -> bytes:
    buf = bytearray()
    with client.stream("GET", url) as r:
        if r.status_code != 200:
            raise OSError(f"HTTP {r.status_code}")
        for chunk in r.iter_bytes():
            buf += chunk
            if len(buf) > MAX_BYTES:
                raise OSError("file too large")
            if progress:
                progress(len(chunk))
    return bytes(buf)


def base_url() -> str:
    return os.environ.get("DOCS_TESSDATA_URL", "").strip() or DEFAULT_URL


def fetch(langs: list[str], dest: Path, base_url: str = DEFAULT_URL, client: httpx.Client | None = None,
          builtin: Path | None = None, pinned_only: bool = False, progress: Callable[[str, int], None] | None = None) -> dict:
    """Bring `dest` up to date: built-in languages copied, missing requested ones downloaded and checked.
    `pinned_only`: refuse languages without a known checksum (the commands); `progress(lang, bytes)` per chunk."""
    if not base_url.startswith("https://"):
        raise ValueError("DOCS_TESSDATA_URL must start with https://")
    dest.mkdir(parents=True, exist_ok=True)
    out: dict = {"copied": [], "present": [], "fetched": [], "failed": {}}
    src = builtin if builtin is not None else builtin_dir()
    for lang in BUILTIN:  # one folder with every language: Tesseract reads from one folder per call
        f = src / f"{lang}.traineddata" if src else None
        t = dest / f"{lang}.traineddata"
        if f and f.is_file() and (not t.is_file() or t.stat().st_size != f.stat().st_size):
            tmp = dest / f".{lang}.part"
            shutil.copyfile(f, tmp)
            os.replace(tmp, t)
            out["copied"].append(lang)
    own = client is None
    c = client or httpx.Client(timeout=120, follow_redirects=True)
    try:
        for lang in langs:
            t = dest / f"{lang}.traineddata"
            if _good(t, lang):
                out["present"].append(lang)
                continue
            if pinned_only and lang not in PINNED:
                out["failed"][lang] = "not in the list of checked languages (set DOCS_TESSDATA_URL to your own mirror to load it)"
                continue
            def step(n: int, lang: str = lang) -> None:
                if progress:
                    progress(lang, n)
            try:
                data = _download(c, f"{base_url.rstrip('/')}/{lang}.traineddata", step)
                pin = PINNED.get(lang)
                if pin and (len(data) != pin[1] or hashlib.sha256(data).hexdigest() != pin[0]):
                    raise OSError("checksum does not match tessdata_fast 4.1.0")
                if not plausible(data):
                    raise OSError("not a traineddata file")
                tmp = dest / f".{lang}.part"
                tmp.write_bytes(data)
                os.replace(tmp, t)
                out["fetched"].append(lang)
            except (OSError, httpx.HTTPError) as exc:
                out["failed"][lang] = str(exc)[:200] or type(exc).__name__
    finally:
        if own:
            c.close()
    return out


# --- commands (Settings › Administration, desktop app) ----------------------------------------------------------------

_lock = threading.Lock()
_job: dict = {"state": "idle"}
_thread: threading.Thread | None = None
TRANSPORT: httpx.BaseTransport | None = None  # tests: a mocked tessdata server


class LangOut(s.BaseModel):
    lang: str
    size: int = s.Field(description="Bytes (installed file, or the download for an available language)")
    builtin: bool = s.Field(False, description="Part of the image (deu, eng, osd); never removed")
    installed: bool = False


class JobOut(s.BaseModel):
    state: str = s.Field("idle", description="idle | running | done | failed")
    langs: list[str] = []
    current: str | None = None
    done_bytes: int = 0
    total_bytes: int = 0
    fetched: list[str] = []
    failed: dict[str, str] = {}
    started_at: datetime | None = None
    finished_at: datetime | None = None


class LanguagesOut(s.BaseModel):
    builtin: list[str] = s.Field(description="Languages in the image")
    installed: list[LangOut] = s.Field(description="Languages Tesseract can use now")
    available: list[LangOut] = s.Field(description="Languages that can be installed (tessdata_fast 4.1.0, checksum known)")
    folder: str = s.Field(description="DOCS_TESSDATA_DIR")
    writable: bool = s.Field(description="False: installing is not possible here (read-only volume or no folder)")
    source: str = s.Field(description="Where languages come from")
    job: JobOut


class LanguagesIn(s.BaseModel):
    langs: list[str] = s.Field(min_length=1, max_length=MAX_LANGS, description="Tesseract names, e.g. fra, chi_sim")


def _writable(d: Path) -> bool:
    try:
        d.mkdir(parents=True, exist_ok=True)
        probe = d / ".docs-write-test"
        probe.write_bytes(b"")
        probe.unlink()
        return True
    except OSError:
        return False


def overview() -> LanguagesOut:
    from . import reading
    have = reading.installed()
    d = target_dir()
    inst = [LangOut(lang=x, size=_size(p / f"{x}.traineddata"), builtin=x in BUILTIN, installed=True) for x, p in sorted(have.items())]
    avail = [LangOut(lang=x, size=size, installed=x in have) for x, (_, size) in sorted(PINNED.items()) if x not in BUILTIN]
    with _lock:
        job = JobOut(**_job)
    return LanguagesOut(builtin=list(BUILTIN), installed=inst, available=avail, folder=str(d), writable=_writable(d),
                        source=base_url(), job=job)


def _size(p: Path) -> int:
    try:
        return p.stat().st_size
    except OSError:
        return 0


def _run(langs: list[str]) -> None:
    def progress(lang: str, n: int) -> None:
        with _lock:
            _job["current"] = lang
            _job["done_bytes"] += n

    try:
        with httpx.Client(timeout=120, follow_redirects=True, transport=TRANSPORT) as c:
            out = fetch(langs, target_dir(), base_url(), client=c, pinned_only=True, progress=progress)
        state = "failed" if out["failed"] else "done"
        with _lock:
            _job.update(state=state, current=None, fetched=out["fetched"] + out["present"], failed=out["failed"])
    except (OSError, ValueError) as exc:
        with _lock:
            _job.update(state="failed", current=None, failed={x: str(exc)[:200] for x in langs})
    finally:
        with _lock:
            _job["finished_at"] = datetime.now(timezone.utc)


def _names(langs: list[str]) -> list[str]:
    out = []
    for x in langs:
        x = x.strip().lower()
        if not NAME.fullmatch(x):
            raise CommandError(f"“{x}” is not a Tesseract language name (e.g. fra, chi_sim).", 400, code="bad_language")
        if x not in out:
            out.append(x)
    return out


@command("ocr.languages", "Text recognition languages: built in, installed, available (with size), the running download",
         input=s.Empty, output=LanguagesOut, method="GET", path="/ocr/languages", admin=True)
def list_languages(ctx: Context, p: s.Empty) -> LanguagesOut:
    return overview()


@command("ocr.languages_install", "Download Tesseract languages from the official tessdata_fast 4.1.0 (checksum checked) as a "
         "background job; administrators, people only", input=LanguagesIn, output=LanguagesOut, method="POST",
         path="/ocr/languages", kind="write", admin=True, people_only=True)
def install_languages(ctx: Context, p: LanguagesIn) -> LanguagesOut:
    global _thread
    from .auditlog import audit
    langs = _names(p.langs)
    unknown = [x for x in langs if x not in PINNED]
    if unknown:
        raise CommandError(f"Not in the list of checked languages: {', '.join(unknown)}.", 400, code="unknown_language")
    if not _writable(target_dir()):
        raise CommandError(f"The folder {target_dir()} is not writable (Compose: the volume tessdata must be writable for docs).",
                           409, code="tessdata_read_only")
    with _lock:
        if _job.get("state") == "running":
            raise CommandError("A download is already running.", 409, code="busy")
        _job.clear()
        _job.update(JobOut(state="running", langs=langs, total_bytes=sum(PINNED[x][1] for x in langs),
                           started_at=datetime.now(timezone.utc)).model_dump())
    audit(ctx.session, ctx.actor, "ocr_languages_install", None, {"langs": langs})
    _thread = threading.Thread(target=_run, args=(langs,), daemon=True, name="tessdata")
    _thread.start()
    return overview()


@command("ocr.languages_remove", "Remove downloaded Tesseract languages (the built-in German, English and osd stay); "
         "administrators, people only", input=LanguagesIn, output=LanguagesOut, method="POST", path="/ocr/languages/remove",
         kind="write", admin=True, people_only=True)
def remove_languages(ctx: Context, p: LanguagesIn) -> LanguagesOut:
    from .auditlog import audit
    langs = _names(p.langs)
    if any(x in BUILTIN for x in langs):
        raise CommandError("German, English and osd are part of Docs and stay.", 400, code="builtin_language")
    with _lock:
        if _job.get("state") == "running":
            raise CommandError("A download is running; remove afterwards.", 409, code="busy")
    d = target_dir()
    removed = []
    for x in langs:
        f = d / f"{x}.traineddata"
        try:
            f.unlink()
            removed.append(x)
        except FileNotFoundError:
            continue
        except OSError as exc:
            raise CommandError(f"{x}: {exc}", 409, code="tessdata_read_only")
    audit(ctx.session, ctx.actor, "ocr_languages_remove", None, {"langs": removed})
    return overview()


# --- command line (Compose service tessdata-fetch) ---------------------------------------------------------------------

def main(argv: list[str]) -> int:
    if argv[:1] != ["fetch"]:
        print("usage: python -m app.tessdata fetch [lang …]   (else DOCS_OCR_LANGS; DOCS_TESSDATA_DIR, DOCS_TESSDATA_URL)")
        return 2
    raw = " ".join(argv[1:]) if argv[1:] else None
    for bad in invalid(raw):
        print(f"tessdata: '{bad}' is not a Tesseract language name (e.g. fra, chi_sim); skipped")
    langs = [x for x in requested(raw) if x not in ("osd",)]
    try:
        mirror = bool(os.environ.get("DOCS_TESSDATA_URL", "").strip())
        out = fetch(langs, target_dir(), base_url(), pinned_only=not mirror)
    except (OSError, ValueError) as exc:
        print(f"tessdata: {exc}")
        return 0
    print(f"tessdata: copied {out['copied'] or '-'}; present {out['present'] or '-'}; fetched {out['fetched'] or '-'}")
    for lang, why in out["failed"].items():
        print(f"tessdata: {lang} not loaded: {why}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
