"""Access to the optional sandbox (own container, see app/sandbox_server.py) for everything that checks or reads files
from outside: upload, scan, share, IMAP, folders and WebDAV, mail-in, intake port, bank files. All of them go through
filing.add_document, which calls this module.

With DOCS_SANDBOX_URL nothing the sandbox does not answer (unreachable, time or memory limit) is done in Docs instead:
the check becomes "suspicious" (quarantine), reading gives no text and a note the person sees.

Without it Docs checks files itself and reads them in a child process with the sandbox's limits (DOCS_READ_LIMITS, on by
default; fable review 6b, 2): memory DOCS_SANDBOX_MEM_MB (1536), CPU time DOCS_SANDBOX_CPU_S (120 s) and wall-clock time
DOCS_SANDBOX_TIMEOUT_S (180 s, the time text recognition takes in Docs not counted). A file that reaches a limit is
stored without text, with a note, as with the sandbox. The children come from a fork server that has the reading modules
loaded, so each costs some milliseconds. On Windows (no such limits) and with DOCS_READ_LIMITS=0 Docs reads in its own
process.
"""
import base64
import hashlib
import json
import os
import re
import time

import httpx

from . import filecheck


def url() -> str:
    return os.environ.get("DOCS_SANDBOX_URL", "").strip().rstrip("/")


def enabled() -> bool:
    return bool(url())


def limited() -> bool:
    """No sandbox: files are read in a child process with limits (DOCS_READ_LIMITS, default on where the system has
    them: Linux and macOS – macOS without the memory limit –, not Windows)."""
    if enabled() or os.name != "posix":
        return False
    return os.environ.get("DOCS_READ_LIMITS", "1").strip().lower() not in ("0", "off", "false", "no")


def direct() -> bool:
    """Read in the Docs process itself (no sandbox, no limits)."""
    return not enabled() and not limited()


def could_not(verb: str, done: str, exc: object) -> str:
    """The note when a file could not be read: "The sandbox could not read the file (…)." or, reading in a child
    process, "The file could not be read within the reader's limits (…)"."""
    if enabled():
        return f"The sandbox could not {verb} the file ({exc})."
    return f"The file could not be {done} within the reader's limits ({exc})."


def _tag() -> str:
    return "sandbox" if enabled() else "reader"


class SandboxUnavailable(Exception):
    pass


class SandboxDown(ValueError):
    """The sandbox did not answer (unreachable, refused, time limit): nothing about the file, and the reason stays out
    of answers and logs where a password was sent along."""


def _local(op: str, data: bytes, filename: str, content_type: str | None, secret: str | None = None, n: int = 1, w: int = 1200,
           opt: str = "", rot: str = "") -> dict:
    """`op` in a reader child process with limits (no sandbox); errors as from the sandbox (SandboxUnavailable)."""
    from . import reading, sandbox_server
    ocr = op in ("read", "archive")  # only reading and the archive copy recognise text: asked back from here, with the engine chosen here
    out = sandbox_server.run_isolated(op, data, filename or "", content_type or "", int(n), int(w), str(opt), str(rot), secret or "",
                                      ask=reading.answer_child if ocr else None, engine=reading.engine() if ocr else None)
    if out.get("ok"):
        return out["result"]
    raise SandboxUnavailable(out.get("error") or "unknown error")


# Files whose pages took a reader to its limit (time, CPU time, memory, a crash): further steps that render or read the
# pages of the same bytes are refused at once with the same reason, instead of each running into the limit again. A PDF
# of under 1 KB with a tiling pattern of tiny steps (pdf.js test tiling-pattern-tiny-steps.pdf) kept PDFium busy until the
# CPU limit in every step: preview, reading, QR codes on upload (about 6 minutes), then each page view and page step
# again (PDF corpus run 2026-12-15, docs/plans/pdf-korpus-test.md). Kept for a day per process, at most _COSTLY_MAX files.
PAGE_OPS = {"read", "thumbnail", "page", "page_png", "codes", "payment_qr", "prints", "archive"}
_LIMIT = re.compile(r"time limit|memory limit|stopped by signal|ended without result")
_COSTLY_TTL_S = 24 * 3600
_COSTLY_MAX = 1000
_costly: dict[str, tuple[float, str]] = {}


def _costly_reason(data: bytes) -> str | None:
    key = hashlib.sha256(data).hexdigest()
    hit = _costly.get(key)
    if hit is None:
        return None
    if time.monotonic() - hit[0] > _COSTLY_TTL_S:
        _costly.pop(key, None)
        return None
    return hit[1]


def _remember_costly(data: bytes, reason: str) -> None:
    if len(_costly) >= _COSTLY_MAX:
        for k in sorted(_costly, key=lambda k: _costly[k][0])[: _COSTLY_MAX // 10]:
            _costly.pop(k, None)
    _costly[hashlib.sha256(data).hexdigest()] = (time.monotonic(), reason)


def _call(op: str, data: bytes, filename: str, content_type: str | None, secret: str | None = None, *, pages: bool = True,
          **params) -> dict:
    """`pages`: the step renders or reads the pages (PAGE_OPS); False for a page count alone."""
    guard = op in PAGE_OPS and pages
    if guard:
        known = _costly_reason(data)
        if known is not None:
            raise SandboxUnavailable(f"{known}; not tried again")
    try:
        return _call_once(op, data, filename, content_type, secret, **params)
    except SandboxUnavailable as exc:
        if guard and _LIMIT.search(str(exc)):
            _remember_costly(data, str(exc).split("; not tried again")[0])
        raise


def _call_once(op: str, data: bytes, filename: str, content_type: str | None, secret: str | None = None, **params) -> dict:
    if not enabled():
        return _local(op, data, filename, content_type, secret, **params)
    headers = {"Content-Type": "application/octet-stream"}
    if os.environ.get("DOCS_SANDBOX_TOKEN"):
        headers["X-Sandbox-Token"] = os.environ["DOCS_SANDBOX_TOKEN"]
    if secret is not None:  # a password for the file: in a header, never in the address (addresses end up in logs); as
        # base64 of its UTF-8 bytes, since a header carries ASCII only ("Geheim-ä" failed before, fable review 6b, 5)
        headers["X-Sandbox-Secret-B64"] = base64.b64encode(secret.encode("utf-8")).decode("ascii")
    try:
        r = httpx.post(f"{url()}/v1/{op}", content=data, headers=headers, timeout=float(os.environ.get("DOCS_SANDBOX_TIMEOUT_S", "180")) + 15,
                       params={"filename": filename or "", "content_type": content_type or "", **params})
    except httpx.HTTPError as exc:
        if secret is not None:
            raise SandboxDown("the sandbox did not answer") from None
        raise SandboxUnavailable(str(exc)[:120] or type(exc).__name__) from exc
    if r.status_code != 200:
        if secret is not None:
            raise SandboxDown(f"the sandbox did not answer (HTTP {r.status_code})")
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
                                reasons=list(d.get("reasons") or []), scanner=d.get("scanner"), web_page=d.get("web_page") is True)
    res.findings.append("Checked in the sandbox.")
    return res


def _rot(rotation: dict | None) -> str:
    """{"1": 90, "3": 180} as "1:90,3:180" for the sandbox."""
    return ",".join(f"{int(k)}:{int(v)}" for k, v in (rotation or {}).items())


def read(data: bytes, filename: str, content_type: str, lang: str | None = None, rotation: dict | None = None) -> dict:
    """`lang`: the language to expect for text recognition (reading.languages); `rotation`: pages turned by a person."""
    from . import reading
    if direct():
        return reading.read(data, filename, content_type, lang, rotation)
    try:
        return _call("read", data, filename, content_type, opt=lang or "", rot=_rot(rotation))
    except SandboxUnavailable as exc:
        return {"text": "", "source": "none", "pages": None, "notes": [could_not("read", "read", exc)]}


def thumbnail(data: bytes, content_type: str, angle: int = 0) -> bytes | None:
    from . import reading
    if direct():
        return reading.thumbnail(data, content_type, angle=angle)
    try:
        b = _call("thumbnail", data, "", content_type, rot=f"1:{angle}" if angle else "").get("webp")
        return base64.b64decode(b) if b else None
    except SandboxUnavailable:
        return None


def page(data: bytes, content_type: str, n: int, w: int, angle: int = 0) -> bytes:
    from . import reading
    if direct():
        return reading.page_webp(data, content_type, n, w, angle)
    try:
        return base64.b64decode(_call("page", data, "", content_type, n=n, w=w, rot=f"{n}:{angle}" if angle else "")["webp"])
    except SandboxUnavailable as exc:
        raise ValueError(f"{_tag()}: {exc}") from exc


def page_png(data: bytes, content_type: str, n: int, angle: int = 0) -> tuple[bytes, int]:
    """One page as PNG (turned by `angle`) and the page count; in the sandbox when one is set up. ValueError: no such
    page / not readable."""
    from .sandbox_server import page_png as local
    if direct():
        return local(data, content_type, n, angle)
    try:
        out = _call("page_png", data, "", content_type, n=n, rot=f"{n}:{angle}" if angle else "")
    except SandboxUnavailable as exc:
        raise ValueError(f"{_tag()}: {exc}") from exc
    return base64.b64decode(out["png"]), int(out["pages"])


def bank_file(data: bytes, filename: str) -> dict | None:
    """Read a bank exchange file (camt.053/052, MT940, a CSV statement of a recognised layout, pain.001) into its
    summary and entries (bankfiles.read), in the sandbox when one is set up (the file came from outside). None: not a
    bank file. ValueError: it looked like one but could not be read."""
    from . import bankfiles
    if direct():
        return bankfiles.read(data, filename)
    try:
        return _call("bankfile", data, filename, "")["file"]
    except SandboxUnavailable as exc:
        if "ValueError" in str(exc) or "KeyError" in str(exc):
            raise ValueError(str(exc).split(": ", 1)[-1]) from exc
        raise ValueError(could_not("read", "read", exc).rstrip(".")) from exc


def payment_qr(data: bytes, content_type: str) -> list[dict]:
    """Payment QR codes (Swiss QR-bill, GiroCode) on the pages of a document. ImportError: no QR reader installed."""
    from . import qrbill
    if direct():
        return qrbill.read_document(data, content_type)
    try:
        return _call("payment_qr", data, "", content_type)["codes"]
    except SandboxUnavailable as exc:
        if "ImportError" in str(exc) or "ModuleNotFoundError" in str(exc):
            raise ImportError(str(exc)) from exc
        raise ValueError(f"{_tag()}: {exc}") from exc


def einvoice(data: bytes, filename: str) -> dict:
    """{result} of an electronic invoice, or {error: {code, detail}} (einvoice.py), in the sandbox when one is set up.
    SandboxUnavailable when the sandbox does not answer (the caller fails closed)."""
    from . import einvoice as reader
    if direct():
        try:
            return {"result": reader.read_result(data, filename)}
        except reader.EInvoiceError as exc:
            return {"error": {"code": exc.code, "detail": exc.detail}}
    return _call("einvoice", data, filename, "")


def msg_parts(data: bytes, limit: int) -> dict:
    """The attachments of an Outlook message (mailtext.msg_parts), in the sandbox when one is set up. ValueError: no
    Outlook message, or the sandbox could not read it."""
    from . import mailtext
    if direct():
        return mailtext.msg_parts(data, limit)
    try:
        return _call("msg_parts", data, "", "application/vnd.ms-outlook", opt=str(limit))
    except SandboxUnavailable as exc:
        raise ValueError(f"{_tag()}: {exc}") from exc


class WrongPassword(Exception):
    pass


def unlock_pdf(data: bytes, password: str) -> tuple[bytes, bool]:
    """A copy of a password-protected PDF without the protection (reading.unlock_pdf), in the sandbox when one is set up,
    and whether the PDF allows taking its pages out. WrongPassword: the password does not open it. SandboxDown: the
    sandbox did not answer (says nothing about the password). ValueError: no such PDF, or it cannot be opened."""
    from . import reading
    if direct():
        got = reading.unlock_pdf(data, password)
        if got is None:
            raise WrongPassword()
        return got
    try:
        out = _call("unlock", data, "", "application/pdf", secret=password)
    except SandboxUnavailable as exc:  # the reader in the sandbox failed: its own error (never the password)
        raise ValueError(str(exc).split(": ", 1)[-1] if "ValueError" in str(exc) else could_not("open", "opened", "limit").rstrip(".")) from None
    if out.get("wrong"):
        raise WrongPassword()
    return base64.b64decode(out["pdf"]), out.get("copyable") is True


def codes(data: bytes, content_type: str, max_pages: int = 1, scale: float = 4.0) -> dict:
    """QR codes on the first `max_pages` pages ({"count", "pages": [[texts]]}; 0: only the page count), for separator
    sheets and ASN labels (pages.read_codes). ImportError: no QR reader; ValueError: not readable."""
    from . import pages
    if direct():
        try:
            return pages.read_codes(data, content_type, max_pages, scale)
        except ImportError:
            raise
        except Exception as exc:  # noqa: BLE001  a broken file: no codes
            raise ValueError(str(exc)[:200]) from exc
    try:
        return _call("codes", data, "", content_type, pages=max_pages > 0, n=max(1, max_pages),
                     opt=json.dumps({"max": max_pages, "scale": scale}))["codes"]
    except SandboxUnavailable as exc:
        if "ImportError" in str(exc) or "ModuleNotFoundError" in str(exc):
            raise ImportError(str(exc)) from exc
        raise ValueError(f"{_tag()}: {exc}") from exc


def assemble(sources: list[tuple[bytes, str]], outputs: list[list[tuple[int, int, int]]]) -> list[bytes]:
    """New PDFs of copied pages (pages.assemble), in the sandbox when one is set up (the originals came from outside).
    ValueError: no such page; pages.NotCopyable: a page that cannot be copied as it is."""
    from . import pages
    if direct():
        return pages.assemble(sources, outputs)
    body, plan = pages.pack(sources, outputs)
    try:
        out = _call("assemble", body, "", "application/zip", opt=plan)
    except SandboxUnavailable as exc:
        text = str(exc)
        if "NotCopyable" in text:
            raise pages.NotCopyable(text.split(": ", 1)[-1]) from exc
        if "ValueError" in text:
            raise ValueError(text.split(": ", 1)[-1]) from exc
        raise ValueError(could_not("copy the pages of", "copied", exc).rstrip(".")) from exc
    return [base64.b64decode(x) for x in out["pdfs"]]


def page_prints(data: bytes, content_type: str) -> dict:
    """The text layer of each page and the picture fingerprints of pages without one (reading.page_prints), in the
    sandbox when one is set up. ValueError: not readable."""
    from . import reading
    if direct():
        try:
            return reading.page_prints(data, content_type)
        except Exception as exc:  # noqa: BLE001  a broken file: nothing to compare
            raise ValueError(str(exc)[:200]) from exc
    try:
        return _call("prints", data, "", content_type)
    except SandboxUnavailable as exc:
        raise ValueError(f"{_tag()}: {exc}") from exc


def archive_pdf(data: bytes, content_type: str, rotation: dict | None, langs: list[str]) -> bytes:
    """The searchable archive copy (archivepdf.py) in a reader child process or the sandbox. ValueError: not made."""
    import shutil
    if not shutil.which("tesseract") and not enabled():
        raise ValueError("Tesseract is not installed: no text layer can be made.")
    return archive(data, content_type, rotation, langs)["pdf"]


def archive(data: bytes, content_type: str, rotation: dict | None, langs: list[str] | None) -> dict:
    """archivepdf.archive_pdf with what it did ({"pdf": bytes, "pages", "layered", "turned", "stripped"}); `langs` None:
    no text layer (Tesseract is not there). ValueError: not made."""
    if direct():
        from . import archivepdf
        try:
            return archivepdf.archive_pdf(data, content_type, {str(k): int(v) for k, v in (rotation or {}).items()}, langs)
        except Exception as exc:  # noqa: BLE001  a broken file: no archive copy
            raise ValueError(str(exc)[:200]) from exc
    try:
        out = _call("archive", data, "", content_type, opt="-" if langs is None else "+".join(langs), rot=_rot(rotation))
    except SandboxUnavailable as exc:
        raise ValueError(could_not("make the archive copy of", "made", exc)) from exc
    return {**out, "pdf": base64.b64decode(out["pdf"])}


def form_fields(data: bytes) -> dict:
    """The fields of a PDF form (pdfforms.fields_of). ValueError: not readable, protected."""
    from . import pdfforms
    if direct():
        try:
            return pdfforms.fields_of(data)
        except Exception as exc:  # noqa: BLE001
            raise ValueError(str(exc)[:300]) from exc
    try:
        return _call("form", data, "", "application/pdf")
    except SandboxUnavailable as exc:
        raise ValueError(str(exc).split(": ", 1)[-1] if "FormError" in str(exc) else could_not("read the form of", "read", exc)) from exc


def form_fill(data: bytes, values: dict) -> bytes:
    """A filled-in copy of a PDF form (pdfforms.fill). ValueError: a value that does not fit, or not possible."""
    from . import pdfforms
    if direct():
        try:
            return pdfforms.fill(data, values)
        except Exception as exc:  # noqa: BLE001
            raise ValueError(str(exc)[:300]) from exc
    try:
        out = _call("form_fill", data, "", "application/pdf", opt=json.dumps(values, ensure_ascii=False))
    except SandboxUnavailable as exc:
        raise ValueError(str(exc).split(": ", 1)[-1] if "FormError" in str(exc) else could_not("fill in", "filled in", exc)) from exc
    return base64.b64decode(out["pdf"])


def health() -> tuple[bool, str]:
    try:
        r = httpx.get(f"{url()}/health", timeout=10)
        return r.status_code == 200, f"HTTP {r.status_code}"
    except httpx.HTTPError as exc:
        return False, str(exc)[:200]
