"""Sandbox for files from outside (after MiniERP's sandbox_server): checks and reads files in its own container.

Start in the same image as Docs:  python -m app.sandbox_server   (port 8090)
The container has no database and no file storage and sits only in an internal network without internet (it reaches
Docs, the virus scanner and a local OCR model). Every file is handled in its own child process with limits on memory
and CPU time; if a reader crashes or hangs, only that process ends.

Steps (POST /v1/<op>?filename=…&content_type=…, file raw in the body):
- check:     safety check (filecheck, with ClamAV if DOCS_CLAMAV_HOST is set)
- read:      text, pages and notes (reading.read, OCR included)
- thumbnail: preview picture (webp, base64)
- page:      one page as a picture (webp, base64; query n and w)
- bankfile: a bank exchange file (camt.053/052, MT940, CSV statement of a recognised layout, pain.001): summary and entries
- payment_qr: payment QR codes (Swiss QR-bill, GiroCode) on the pages of a document
- einvoice: an electronic invoice (UBL, CII, or embedded in a PDF as ZUGFeRD/Factur-X): {result} or {error: {code, detail}}
- unlock:    a copy of a password-protected PDF without the protection (the password in the header X-Sandbox-Secret-B64
             as base64 of its UTF-8 bytes, never in the address; the copy as base64, or `wrong`)
- msg_parts: the attachments of an Outlook message (.msg) forwarded as an attachment (mailtext.msg_parts; `opt`: the
             size limit of one attachment)
- codes:     QR codes on the first pages (separator sheets, ASN labels) and the page count
- assemble:  new PDFs of copied pages (split, merge; pages.py): a ZIP of the sources in the body, the plan in `opt`
- archive:   the searchable archive copy of a document (archivepdf.py): pages turned as shown (`rot`), an invisible text
             layer on pages without text (`opt`: the languages, "deu+eng"); the PDF as base64
- form:      the fields of a PDF form (pdfforms.py)
- form_fill: a copy of a PDF form with the values in `opt` (JSON) filled in; the PDF as base64
- prints:    the text layer of each page and picture fingerprints of pages without one (incomplete scans, for documents
             read before these existed; no text recognition)
Pages turned for display come as `rot` ("1:90,3:180").

`run_isolated` is also what Docs itself uses without a sandbox (sandbox.py, DOCS_READ_LIMITS): the same child process
with the same limits, started from a fork server in the Docs process; text recognition is then asked back from Docs
(`ask`), so the engines set up there (Administration › AI, the agent, Tesseract) are used and their time does not count.
"""
import base64
import multiprocessing as mp
import os
import threading
import time
import traceback
from typing import Any, Callable

from fastapi import FastAPI, Header, HTTPException, Request

OPS = ("check", "read", "thumbnail", "page", "page_png", "bankfile", "payment_qr", "einvoice", "msg_parts", "unlock", "codes", "assemble",
       "prints", "archive", "form", "form_fill")  # every op `work` knows (test_review6b compares them)
START_METHOD = "forkserver"  # a clean process per file; the tests switch to "fork"
# Loaded once by the fork server, so a child costs milliseconds: the main module (else every child imports it again), the
# readers and the libraries they render and parse with
PRELOAD = ["__main__", "app.sandbox_server", "app.filecheck", "app.reading", "app.pages", "app.mailtext", "app.officetext", "app.einvoice",
           "werkbank_einvoice",
           "app.qrbill", "PIL.Image", "pypdf", "pypdfium2", "zxingcpp", "app.reader_warmup"]


def _env(name: str, default: str) -> str:
    return os.environ.get(name, default)


def _limits(mem_mb: int, cpu_s: float) -> None:
    import resource  # POSIX only (Docs on Windows reads in its own process, sandbox.limited)
    mem = mem_mb * 1024 * 1024
    cpu = max(1, int(cpu_s))
    for what, value in ((resource.RLIMIT_AS, (mem, mem)), (resource.RLIMIT_CPU, (cpu, cpu + 1)), (resource.RLIMIT_CORE, (0, 0)),
                        (resource.RLIMIT_FSIZE, (64 * 1024 * 1024, 64 * 1024 * 1024))):
        try:
            resource.setrlimit(what, value)
        except (ValueError, OSError):  # macOS has no address-space limit: CPU time and the wall clock still hold
            if what != resource.RLIMIT_AS:
                raise


def _turns(rot: str) -> dict[str, int]:
    out = {}
    for part in (rot or "").split(","):
        page, _, angle = part.partition(":")
        if page.strip().isdigit() and angle.strip().isdigit() and int(angle) % 360 in (90, 180, 270):
            out[str(int(page))] = int(angle) % 360
    return out


def work(op: str, data: bytes, filename: str, content_type: str, n: int = 1, w: int = 1200, opt: str = "", rot: str = "", secret: str = ""):
    turns = _turns(rot)
    if op == "check":
        from . import filecheck
        return filecheck.check(data, filename, content_type).as_dict()
    if op == "read":
        from . import reading
        return reading.read(data, filename, content_type, opt or None, turns)  # opt: the language to expect
    if op == "thumbnail":
        from . import reading
        t = reading.thumbnail(data, content_type, angle=turns.get("1", 0))
        return {"webp": base64.b64encode(t).decode() if t else None}
    if op == "page":
        from . import reading
        return {"webp": base64.b64encode(reading.page_webp(data, content_type, n, w, turns.get(str(n), 0))).decode()}
    if op == "page_png":
        png, pages = page_png(data, content_type, n, turns.get(str(n), 0))
        return {"png": base64.b64encode(png).decode(), "pages": pages}
    if op == "codes":
        import json
        from . import pages as pg
        spec = json.loads(opt or "{}")
        return {"codes": pg.read_codes(data, content_type, int(spec.get("max", n)), float(spec.get("scale", 4.0)))}
    if op == "assemble":
        from . import pages as pg
        sources, outputs = pg.unpack(data, opt)
        return {"pdfs": [base64.b64encode(x).decode() for x in pg.assemble(sources, outputs)]}
    if op == "form":
        from . import pdfforms
        return pdfforms.fields_of(data)
    if op == "form_fill":
        import json
        from . import pdfforms
        return {"pdf": base64.b64encode(pdfforms.fill(data, json.loads(opt or "{}"))).decode()}
    if op == "archive":
        from . import archivepdf
        out = archivepdf.archive_pdf(data, content_type, turns, None if opt == "-" else [x for x in opt.split("+") if x])
        return {**out, "pdf": base64.b64encode(out["pdf"]).decode()}
    if op == "prints":
        from . import reading
        return reading.page_prints(data, content_type)
    if op == "bankfile":
        from . import bankfiles
        return {"file": bankfiles.read(data, filename)}
    if op == "payment_qr":
        from . import qrbill
        return {"codes": qrbill.read_document(data, content_type)}
    if op == "einvoice":
        from . import einvoice
        try:
            return {"result": einvoice.read_result(data, filename)}
        except einvoice.EInvoiceError as exc:
            return {"error": {"code": exc.code, "detail": exc.detail}}
    if op == "msg_parts":
        from . import mailtext
        return mailtext.msg_parts(data, int(opt or 0) or 50 * 1024 * 1024)
    if op == "unlock":
        from . import reading
        got = reading.unlock_pdf(data, secret)
        return {"wrong": True} if got is None else {"pdf": base64.b64encode(got[0]).decode(), "copyable": got[1]}
    raise ValueError(op)


def page_png(data: bytes, content_type: str, n: int, angle: int = 0) -> tuple[bytes, int]:
    """One page as PNG (for agents and other OCR), turned clockwise by `angle`, and the page count; ValueError for a page
    that does not exist."""
    from . import reading
    if content_type == "application/pdf":
        pages = reading.page_count(data)
        if n > pages:
            raise ValueError(f"The document has {pages} page(s).")
        return reading.render_page(data, n - 1, angle=angle), pages
    return reading.image_png(data, angle), 1


def _child(conn, op, data, filename, content_type, n, w, mem_mb, cpu_s, opt="", rot="", secret="", engine=None) -> None:
    try:
        from . import reading
        # A forked child may have copied the PDFium lock while another thread of the parent held it; this process is
        # alone with its own PDFium, so it starts with a free lock (a fork server's children have one anyway).
        reading._PDFIUM = threading.Lock()
        if engine is not None:  # text recognition is asked back from Docs (run_isolated `ask`)
            reading.ask_parent(engine, lambda req: (conn.send({"ask": req}), conn.recv())[1])
        _limits(mem_mb, cpu_s)
        conn.send({"ok": True, "result": work(op, data, filename, content_type, n, w, opt, rot, secret)})
    except MemoryError:
        conn.send({"ok": False, "error": "memory limit"})
    except BaseException as exc:  # noqa: BLE001  report everything, let nothing through
        conn.send({"ok": False, "error": f"{type(exc).__name__}: {exc}"[:300], "trace": traceback.format_exc()[-1500:]})
    finally:
        conn.close()


_preloaded = False
_preload_lock = threading.Lock()


def _context() -> Any:
    """The multiprocessing context for readers; a fork server preloads the reading modules once (first use)."""
    global _preloaded
    ctx: Any = mp.get_context(START_METHOD)  # a concrete context (fork/forkserver/spawn) has Process
    if START_METHOD == "forkserver" and not _preloaded:
        with _preload_lock:
            if not _preloaded:
                ctx.set_forkserver_preload(PRELOAD)
                _preloaded = True
    return ctx


def run_isolated(op: str, data: bytes, filename: str, content_type: str, n: int = 1, w: int = 1200, opt: str = "", rot: str = "",
                 secret: str = "", ask: Callable[[dict], dict] | None = None, engine: str | None = None) -> dict:
    """`op` in a child process with the limits DOCS_SANDBOX_MEM_MB, DOCS_SANDBOX_CPU_S and DOCS_SANDBOX_TIMEOUT_S:
    {"ok": True, "result"} or {"ok": False, "error"}. With `ask` (and `engine`, the text recognition engine) the child
    asks the caller for text recognition; the time that takes does not count against the time limit."""
    timeout = float(_env("DOCS_SANDBOX_TIMEOUT_S", "180"))
    ctx = _context()
    parent, child = ctx.Pipe(duplex=ask is not None)
    proc = ctx.Process(target=_child, args=(child, op, data, filename, content_type, n, w, int(_env("DOCS_SANDBOX_MEM_MB", "1536")),
                                            float(_env("DOCS_SANDBOX_CPU_S", "120")), opt, rot, secret,
                                            engine if ask is not None else None), daemon=True)
    proc.start()
    child.close()
    deadline = time.monotonic() + timeout
    try:
        while True:
            if not parent.poll(max(0.0, deadline - time.monotonic())):
                proc.kill()
                proc.join(5)
                return {"ok": False, "error": f"time limit ({timeout:.0f} s)"}
            try:
                msg = parent.recv()
            except EOFError:
                break
            if ask is not None and isinstance(msg, dict) and "ask" in msg:
                started = time.monotonic()
                try:
                    answer = ask(msg["ask"])
                except Exception as exc:  # noqa: BLE001  the child gets the error as an answer
                    answer = {"error": f"{type(exc).__name__}: {exc}"[:300]}
                deadline += time.monotonic() - started
                try:
                    parent.send(answer)
                except OSError:  # the child is gone; its exit code says why
                    break
                continue
            return msg
    finally:
        parent.close()
    proc.join(5)
    code = proc.exitcode
    if code is not None and code < 0:
        return {"ok": False, "error": f"reader stopped by signal {-code} (limit reached or crash)"}
    return {"ok": False, "error": f"reader ended without result (exit code {code})"}


app = FastAPI(title="Docs Sandbox", docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/health")
def health():
    return {"ok": True, "virus_scan": bool(os.environ.get("DOCS_CLAMAV_HOST")), "ocr": bool(os.environ.get("DOCS_OCR_URL"))}


@app.post("/v1/{op}")
async def process(op: str, request: Request, filename: str = "", content_type: str = "", n: int = 1, w: int = 1200, opt: str = "",
                  rot: str = "", x_sandbox_token: str | None = Header(None), x_sandbox_secret_b64: str | None = Header(None)):
    from .tokens import ascii_equal
    token = os.environ.get("DOCS_SANDBOX_TOKEN", "")
    if not token:
        raise HTTPException(503, "DOCS_SANDBOX_TOKEN is not set")
    if not ascii_equal(x_sandbox_token, token):
        raise HTTPException(401, "token")
    if op not in OPS:
        raise HTTPException(404, "op")
    data = await request.body()
    if len(data) > int(_env("DOCS_MAX_UPLOAD_MB", "100")) * 1024 * 1024:
        raise HTTPException(413, "too large")
    secret = ""
    if x_sandbox_secret_b64:
        try:
            secret = base64.b64decode(x_sandbox_secret_b64[:2000], validate=True).decode("utf-8")[:1024]
        except ValueError:  # binascii.Error and UnicodeDecodeError are ValueErrors; the text names nothing of the secret
            raise HTTPException(400, "secret") from None
    import asyncio
    from .reading import PAGE_MAX_WIDTH
    return await asyncio.to_thread(run_isolated, op, data, filename[:255], content_type[:120], max(1, n), max(200, min(w, PAGE_MAX_WIDTH)),
                                   opt[:200000] if op in ("assemble", "form_fill") else opt[:20000], rot[:20000], secret)


def main() -> None:
    import uvicorn
    if len(os.environ.get("DOCS_SANDBOX_TOKEN", "")) < 16:
        raise SystemExit("Set DOCS_SANDBOX_TOKEN (at least 16 characters, the same in Docs and the sandbox).")
    if os.environ.get("DOCS_DATABASE_URL"):
        print("Warning: DOCS_DATABASE_URL is set in the sandbox; it is not used and should be removed.", flush=True)
    _context()
    uvicorn.run(app, host="0.0.0.0", port=int(_env("DOCS_SANDBOX_PORT", "8090")), workers=1, access_log=False)


if __name__ == "__main__":
    main()
