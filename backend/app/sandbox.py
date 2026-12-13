"""Access to the optional sandbox (own container, see app/sandbox_server.py) for everything that checks or reads files
from outside: upload, scan, share, IMAP, folders and WebDAV, mail-in, intake port, bank files. All of them go through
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


def _call(op: str, data: bytes, filename: str, content_type: str | None, secret: str | None = None, **params) -> dict:
    headers = {"Content-Type": "application/octet-stream"}
    if os.environ.get("DOCS_SANDBOX_TOKEN"):
        headers["X-Sandbox-Token"] = os.environ["DOCS_SANDBOX_TOKEN"]
    if secret is not None:  # a password for the file: in a header, never in the address (addresses end up in logs)
        headers["X-Sandbox-Secret"] = secret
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


def bank_file(data: bytes, filename: str) -> dict | None:
    """Read a bank exchange file (camt.053/052, MT940, a CSV statement of a recognised layout, pain.001) into its
    summary and entries (bankfiles.read), in the sandbox when one is set up (the file came from outside). None: not a
    bank file. ValueError: it looked like one but could not be read."""
    from . import bankfiles
    if not enabled():
        return bankfiles.read(data, filename)
    try:
        return _call("bankfile", data, filename, "")["file"]
    except SandboxUnavailable as exc:
        if "ValueError" in str(exc) or "KeyError" in str(exc):
            raise ValueError(str(exc).split(": ", 1)[-1]) from exc
        raise ValueError(f"the sandbox could not read the file ({exc})") from exc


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


def einvoice(data: bytes, filename: str) -> dict:
    """{result} of an electronic invoice, or {error: {code, detail}} (einvoice.py), in the sandbox when one is set up.
    SandboxUnavailable when the sandbox does not answer (the caller fails closed)."""
    from . import einvoice as reader
    if not enabled():
        try:
            return {"result": reader.read_result(data, filename)}
        except reader.EInvoiceError as exc:
            return {"error": {"code": exc.code, "detail": exc.detail}}
    return _call("einvoice", data, filename, "")


class WrongPassword(Exception):
    pass


def unlock_pdf(data: bytes, password: str) -> bytes:
    """A copy of a password-protected PDF without the protection (reading.unlock_pdf), in the sandbox when one is set up.
    WrongPassword: the password does not open it. ValueError: no such PDF, or the sandbox could not do it."""
    from . import reading
    if not enabled():
        pdf = reading.unlock_pdf(data, password)
        if pdf is None:
            raise WrongPassword()
        return pdf
    try:
        out = _call("unlock", data, "", "application/pdf", secret=password)
    except SandboxUnavailable as exc:
        raise ValueError(str(exc).split(": ", 1)[-1] if "ValueError" in str(exc) else f"sandbox: {exc}") from exc
    if out.get("wrong"):
        raise WrongPassword()
    return base64.b64decode(out["pdf"])


def health() -> tuple[bool, str]:
    try:
        r = httpx.get(f"{url()}/health", timeout=10)
        return r.status_code == 200, f"HTTP {r.status_code}"
    except httpx.HTTPError as exc:
        return False, str(exc)[:200]
