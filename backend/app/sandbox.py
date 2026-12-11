"""Access to the optional sandbox (own container, see app/sandbox_server.py) for everything that checks or reads files
from outside: upload, scan, share, IMAP, folders and WebDAV, mail-in, intake port, statements. All of them go through
filing.add_document, which calls this module.

Without DOCS_SANDBOX_URL Docs checks and reads itself. With it, nothing the sandbox does not answer (unreachable,
time or memory limit) is done in Docs instead: the check becomes "suspicious" (quarantine), reading gives no text and
a note the person sees.
"""
import base64
import os

import httpx

from . import filecheck


def url() -> str:
    return os.environ.get("DOCS_SANDBOX_URL", "").strip().rstrip("/")


def enabled() -> bool:
    return bool(url())


class SandboxUnavailable(Exception):
    pass


def _call(op: str, data: bytes, filename: str, content_type: str | None, **params) -> dict:
    headers = {"Content-Type": "application/octet-stream"}
    if os.environ.get("DOCS_SANDBOX_TOKEN"):
        headers["X-Sandbox-Token"] = os.environ["DOCS_SANDBOX_TOKEN"]
    try:
        r = httpx.post(f"{url()}/v1/{op}", content=data, headers=headers, timeout=float(os.environ.get("DOCS_SANDBOX_TIMEOUT_S", "180")) + 15,
                       params={"filename": filename or "", "content_type": content_type or "", **params})
    except httpx.HTTPError as exc:
        raise SandboxUnavailable(str(exc)[:120] or type(exc).__name__) from exc
    if r.status_code != 200:
        raise SandboxUnavailable(f"HTTP {r.status_code}")
    out = r.json()
    if out.get("ok"):
        return out["result"]
    raise SandboxUnavailable(out.get("error") or "unknown error")


def check(data: bytes, filename: str, content_type: str | None) -> filecheck.CheckResult:
    if not enabled():
        return filecheck.check(data, filename, content_type)
    try:
        d = _call("check", data, filename, content_type)
    except SandboxUnavailable as exc:
        res = filecheck.CheckResult(kind=filecheck.sniff(data))
        res.raise_to(filecheck.SUSPICIOUS, f"The sandbox could not check the file ({exc}).")
        return res
    res = filecheck.CheckResult(status=d["status"], kind=d.get("kind") or "unknown", findings=list(d.get("findings") or []),
                                reasons=list(d.get("reasons") or []), scanner=d.get("scanner"))
    res.findings.append("Checked in the sandbox.")
    return res


def read(data: bytes, filename: str, content_type: str, lang: str | None = None) -> dict:
    """`lang`: the language to expect for text recognition (reading.languages)."""
    from . import reading
    if not enabled():
        return reading.read(data, filename, content_type, lang)
    try:
        return _call("read", data, filename, content_type, opt=lang or "")
    except SandboxUnavailable as exc:
        return {"text": "", "source": "none", "pages": None, "notes": [f"The sandbox could not read the file ({exc})."]}


def thumbnail(data: bytes, content_type: str) -> bytes | None:
    from . import reading
    if not enabled():
        return reading.thumbnail(data, content_type)
    try:
        b = _call("thumbnail", data, "", content_type).get("webp")
        return base64.b64decode(b) if b else None
    except SandboxUnavailable:
        return None


def page(data: bytes, content_type: str, n: int, w: int) -> bytes:
    from . import reading
    if not enabled():
        return reading.page_webp(data, content_type, n, w)
    try:
        return base64.b64decode(_call("page", data, "", content_type, n=n, w=w)["webp"])
    except SandboxUnavailable as exc:
        raise ValueError(f"sandbox: {exc}") from exc


def page_png(data: bytes, content_type: str, n: int) -> tuple[bytes, int]:
    """One page as PNG and the page count; in the sandbox when one is set up. ValueError: no such page / not readable."""
    from .sandbox_server import page_png as local
    if not enabled():
        return local(data, content_type, n)
    try:
        out = _call("page_png", data, "", content_type, n=n)
    except SandboxUnavailable as exc:
        raise ValueError(f"sandbox: {exc}") from exc
    return base64.b64decode(out["png"]), int(out["pages"])


def _opt(mapping: dict | None) -> dict:
    import json
    return {"opt": json.dumps(mapping, ensure_ascii=False)} if mapping else {}


def _value_error(exc: SandboxUnavailable) -> ValueError:
    if "ValueError" in str(exc) or "KeyError" in str(exc):
        return ValueError(str(exc).split(": ", 1)[-1])
    return ValueError(f"the sandbox could not read the file ({exc})")


def statement(data: bytes, filename: str, mapping: dict | None = None):
    """Parse a bank statement (CAMT, MT940, CSV with an optional column mapping) in the sandbox when one is set up (the
    file came from outside)."""
    from . import banking
    if not enabled():
        return banking.parse_local(data, filename, mapping)
    try:
        return banking.decode_statement(_call("statement", data, filename, "", **_opt(mapping)))
    except SandboxUnavailable as exc:
        raise _value_error(exc) from exc


def csv_preview(data: bytes, mapping: dict | None = None, preset: str | None = None) -> dict:
    """The CSV import preview (csvimport.preview): header, first rows raw and as read, the guessed mapping."""
    from . import csvimport
    if not enabled():
        return csvimport.preview(data, mapping, preset)
    try:
        return _call("csv_preview", data, "", "", **_opt({"mapping": mapping, "preset": preset}))
    except SandboxUnavailable as exc:
        raise _value_error(exc) from exc


def payment_qr(data: bytes, content_type: str) -> list[dict]:
    """Payment QR codes (Swiss QR-bill, GiroCode) on the pages of a document. ImportError: no QR reader installed."""
    from . import qrbill
    if not enabled():
        return qrbill.read_document(data, content_type)
    try:
        return _call("payment_qr", data, "", content_type)["codes"]
    except SandboxUnavailable as exc:
        if "ImportError" in str(exc) or "ModuleNotFoundError" in str(exc):
            raise ImportError(str(exc)) from exc
        raise ValueError(f"sandbox: {exc}") from exc


def health() -> tuple[bool, str]:
    try:
        r = httpx.get(f"{url()}/health", timeout=10)
        return r.status_code == 200, f"HTTP {r.status_code}"
    except httpx.HTTPError as exc:
        return False, str(exc)[:200]
