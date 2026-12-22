"""Look at a file without storing it (`file.inspect`, ERP link of 2026-12-13): the ERP checks and reads a file – an
e-invoice above all – before it decides whether it belongs to a business record. The op `text` reads what an upload
reads: PDFs, pictures, Office files, mails (.eml, .msg, with their headers as `fields`); a password-protected PDF
answers `locked`. Nothing stays behind: no document,
no quarantine entry, no file on disk; the history only notes that a file was inspected (which ops, its size, the
check's verdict), nothing of its content.

Everything that touches the file runs through sandbox.py, i.e. in the sandbox when one is set up. Fail closed: the
check runs first, always; when the sandbox cannot check the file it is `suspicious` with the reason, and the other ops
are skipped unless the check is `clean`.
"""
import base64

from pydantic import BaseModel, Field

from . import filecheck, sandbox
from .auditlog import audit
from .commands import CommandError, Context, command
from .config import settings

OPS = ("check", "text", "read", "einvoice")
AMOUNTS = ("gross", "net", "both")


class InspectIn(BaseModel):
    filename: str = Field(max_length=255)
    content_base64: str = Field(description="File content, base64")
    content_type: str | None = None
    ops: list[str] = Field(["check"], description="check | text | read | einvoice (the check always runs first)")
    amounts: str | None = Field(None, description="For op read, which total the app wants: gross (with tax) | net (without) – `amount` is "
                                                  "then that one, or missing when the text does not tell – or both: `amount_gross` and "
                                                  "`amount_net` instead of `amount`. Left out: `amount` is the total as read, "
                                                  "marked `check` when it may be net")


class InspectCheck(BaseModel):
    status: str = Field(description="clean | suspicious | rejected (nothing is put into the quarantine here)")
    reasons: list[str] = []
    kind: str | None = Field(None, description="What the file is (pdf, xml, png, …)")


class InspectOut(BaseModel):
    filename: str
    size_bytes: int
    check: InspectCheck
    text: dict | None = Field(None, description="op text: {text, source, pages, notes}; a mail (.eml, .msg) also `fields` "
                                                "(mail_from, mail_to, mail_cc, mail_date, mail_subject, mail_attachments), "
                                                "a PDF that needs its password `locked: true` (no text; nothing is unlocked here)")
    read: dict | None = Field(None, description="op read: what Docs recognises in the text (title, date, amount, IBAN, correspondent, "
                                                "type …) as suggestions, nothing learned or stored")
    einvoice: dict | None = Field(None, description="op einvoice: {result, warnings, warning_codes} (shape of MiniERP's reader), or "
                                                    "{error: {code, detail}}: no_einvoice | unsupported_format | unreadable_xml")
    skipped: list[str] = Field([], description="Ops not run because the check was not clean")


@command("file.inspect", "Check and read a file without storing anything (check, text, read, einvoice); in the sandbox when one is set "
         "up, fail closed. With einvoice as the only op, an invoice that cannot be read answers 422 (no_einvoice, unsupported_format, "
         "unreadable_xml)", input=InspectIn, output=InspectOut, method="POST", path="/files/inspect")
def inspect_file(ctx: Context, p: InspectIn) -> InspectOut:
    ops = list(dict.fromkeys(o.strip().lower() for o in p.ops if o.strip())) or ["check"]
    bad = [o for o in ops if o not in OPS]
    if bad:
        raise CommandError(f"Unknown op: {', '.join(bad)} (check, text, read, einvoice).", 400, code="bad_op")
    amounts = (p.amounts or "").strip().lower() or None
    if amounts is not None and amounts not in AMOUNTS:
        raise CommandError(f"Unknown amounts: {p.amounts} (gross, net, both).", 400, code="bad_amounts")
    try:
        data = base64.b64decode(p.content_base64, validate=True)
    except ValueError:
        raise CommandError("content_base64 is not valid base64.")
    if not data:
        raise CommandError("The file is empty.", 400, code="empty")
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise CommandError(f"The file is larger than {settings.max_upload_mb} MB.", 413, code="too_large")
    from .filing import _safe_name
    name = _safe_name(p.filename)
    res = sandbox.check(data, name, p.content_type)  # unreachable sandbox: suspicious with the reason (sandbox.check)
    out = InspectOut(filename=name, size_bytes=len(data), check=InspectCheck(status=res.status, reasons=list(res.reasons), kind=res.kind))
    rest = [o for o in ops if o != "check"]
    if res.status != filecheck.CLEAN:
        out.skipped = rest
        rest = []
    text = None
    if "text" in rest or "read" in rest:
        from . import reading
        from .filing import stored_type
        ctype = stored_type(res.kind, name, p.content_type)  # as an upload would store it: a mail as a mail
        text = sandbox.read(data, name, ctype, lang=reading.hint_for(ctx.session))
        if "text" in rest:
            out.text = {"text": text.get("text") or "", "source": text.get("source"), "pages": text.get("pages"),
                        "notes": list(text.get("notes") or [])}
            if text.get("fields"):  # a mail's headers (mailtext.py)
                out.text["fields"] = text["fields"]
            if text.get("locked"):  # a PDF that needs its password (pdflock.py): no text, nothing unlocked here
                out.text["locked"] = True
        if "read" in rest:
            from . import masterdata, suggest
            # the pool of the caller's own space: a person's default space, an app's own space (review 6a: the pool of
            # all spaces told anyone which words are distinctive for which correspondent in documents they may not read)
            sug = suggest.suggest(text.get("text") or "", masterdata.pool(ctx.session, _own_space(ctx)))
            subject = (text.get("fields") or {}).get("mail_subject")
            if subject and "title" not in sug:  # a mail is called by its subject, as on upload (filing.process_text)
                sug["title"] = {"value": str(subject)[:300], "source": "rules", "check": "found"}
            if amounts is not None:
                _choose_amounts(amounts, sug, text.get("text") or "")
            out.read = {"suggestions": {k: v for k, v in sug.items() if not k.startswith("_")}}
    if "einvoice" in rest:
        out.einvoice = _einvoice(ctx, data, name)
        if out.einvoice.get("error") and set(ops) <= {"check", "einvoice"}:  # asked for the invoice only: its error is the answer
            err = out.einvoice["error"]
            audit(ctx.session, ctx.actor, "inspect", None, {"ops": ops, "bytes": len(data), "check": res.status, "einvoice": err["code"]})
            ctx.session.commit()
            raise CommandError(err["detail"], 422, code=err["code"])
    audit(ctx.session, ctx.actor, "inspect", None, {"ops": ops, "bytes": len(data), "check": res.status})
    return out


def _choose_amounts(which: str, sug: dict, text: str) -> None:
    """The total(s) the app asked for, in place of `amount`."""
    from . import suggest
    known = suggest.gross_net(text, sug)
    sug.pop("amount", None)
    if which == "both":
        sug.update({f"amount_{k}": v for k, v in known.items()})
    elif which in known:
        sug["amount"] = known[which]


def _own_space(ctx: Context) -> str:
    """The space whose learned words a suggestion may use: an app's own space (without creating it: "" learns
    nothing), otherwise the asking person's default space (internal callers: the first administrator's)."""
    from . import apps, auth
    if ctx.how == "app":
        return apps.find_space(ctx.session, ctx.app or "") or ""
    return auth.default_space(ctx)


def _einvoice(ctx: Context, data: bytes, name: str) -> dict:
    from . import einvoice
    try:
        got = sandbox.einvoice(data, name)
    except sandbox.SandboxUnavailable as exc:  # fail closed: no answer is no invoice
        return {"error": {"code": "unreadable_xml", "detail": sandbox.could_not("read", "read", exc)}}
    if "error" in got:
        return {"error": got["error"]}
    warnings, codes = einvoice.check(got["result"], einvoice.lang_of(ctx.locale) if ctx.locale else ctx.lang)
    return {"result": got["result"], "warnings": warnings, "warning_codes": codes}
