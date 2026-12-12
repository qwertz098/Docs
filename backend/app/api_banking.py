"""Banking routes that carry files: statement files in (CAMT, MT940, CSV with column mapping), transfer files,
GiroCode and Swiss QR-bill codes out, the Bundesbank bank code file."""
from fastapi import APIRouter, Depends, File, Form, Request, Response, UploadFile
from sqlalchemy.orm import Session

from . import auditlog, documents, filing, masterdata
from .api import _ctx, content_disposition, read_upload
from .commands import CommandError
from .config import settings
from .db import get_session

router = APIRouter(prefix="/api/v1")


def _mapping_form(mapping: str | None) -> dict | None:
    import json
    if not mapping:
        return None
    try:
        value = json.loads(mapping)
    except ValueError as exc:
        raise CommandError("mapping: JSON expected.", 400, code="bad_mapping") from exc
    return value if isinstance(value, dict) else None


@router.post("/accounts/{id}/import", operation_id="account.import", tags=["banking"],
             summary="Import a bank statement file (CAMT.053/052, MT940, CSV) into an account; the file is kept as a document. "
                     "CSV: the account's column mapping, or `mapping` (JSON, remembered for the account), or a recognised layout; "
                     "an unknown layout answers 409 csv_mapping_needed with a preview")
def import_statement(id: str, request: Request, file: UploadFile = File(...), mapping: str | None = Form(None),
                     session: Session = Depends(get_session)):
    from . import banking, csvimport, i18n, sandbox
    ctx = _ctx(session, request)
    data = read_upload(file)
    name = file.filename or "statement"
    given = _mapping_form(mapping)
    try:
        acc = banking._acc(ctx, id, write=True)
        filing.check_file(session, data, name, file.content_type or "", ctx.actor)  # before anything reads it
        try:
            acct_iban, rows, fmt, bal, used = banking.parse_checked(data, name, given or acc.csv_mapping)
        except (ValueError, KeyError) as exc:
            text = str(exc)
            if text == i18n.bank("csv_mapping", "en"):
                try:
                    preview = _translate_preview(sandbox.csv_preview(data), ctx.lang)
                except ValueError:
                    preview = None
                raise CommandError(i18n.bank("csv_mapping", ctx.lang), 409, code="csv_mapping_needed", preview=preview) from exc
            raise CommandError(i18n.bank("err_statement", ctx.lang, i18n.bank_from_en(text, ctx.lang)), 400,
                               code="statement_unreadable", csv=fmt_is_csv(name, data)) from exc
        if acct_iban and banking.norm_iban(acct_iban) != acc.iban:
            raise CommandError(i18n.bank("err_other_account", ctx.lang, acct_iban, acc.iban), 409, code="other_account")
        doc_id = None
        try:
            d = filing.add_document(session, data, file.filename or f"kontoauszug.{fmt}", file.content_type, ctx.actor, source="import",
                                     space_id=acc.space_id)
            d.doc_type_id = masterdata._doc_type(session, "statement").id
            d.status = "filed"
            doc_id = d.id
        except CommandError:
            session.rollback()  # the same file again: bookings are still checked against duplicates
            acc = banking._acc(ctx, id, write=True)
        new, dup = banking.import_rows(session, acc, rows, doc_id)
        if fmt == "csv" and used and (given or not acc.csv_mapping):
            acc.csv_mapping = csvimport.clean(used)  # remembered for the next statement of this account
        from . import contracts
        contracts.ensure_for_account(session, acc)
        if bal:
            contracts.record_balance(session, acc.id, bal[0], bal[1], doc_id)
        proposals = banking.propose(session, acc)
        auditlog.audit(session, ctx.actor, "statement_import", doc_id, {"account": acc.id, "format": fmt, "new": new, "duplicates": dup, "proposals": proposals})
        session.commit()
    except CommandError:
        session.rollback()
        raise
    return {"format": fmt, "new": new, "duplicates": dup, "proposals": proposals, "document_id": doc_id, "mapping": used}


def fmt_is_csv(name: str, data: bytes) -> bool:
    head = data[:600].lstrip()
    return not head.startswith(b"<") and b":20:" not in data[:400] and not name.lower().endswith((".sta", ".mt940", ".940", ".xml"))


@router.post("/accounts/{id}/csv-preview", operation_id="account.csv_preview", tags=["banking"],
             summary="CSV import preview: header, first rows raw and as read with the given (or guessed, or preset) column mapping")
def csv_preview(id: str, request: Request, file: UploadFile = File(...), mapping: str | None = Form(None), preset: str | None = Form(None),
                session: Session = Depends(get_session)):
    from . import banking, i18n, sandbox
    ctx = _ctx(session, request)
    banking._acc(ctx, id, write=True)
    data = read_upload(file)
    filing.check_file(session, data, file.filename or "statement.csv", file.content_type or "", ctx.actor)
    try:
        out = sandbox.csv_preview(data, _mapping_form(mapping), preset)
    except (ValueError, KeyError) as exc:
        raise CommandError(i18n.bank("err_statement", ctx.lang, i18n.bank_from_en(str(exc), ctx.lang)), 400, code="statement_unreadable") from exc
    return _translate_preview(out, ctx.lang)


def _translate_preview(out: dict, lang: str) -> dict:
    from . import i18n
    if out.get("error"):
        out["error"] = i18n.bank_from_en(out["error"], lang)
    for row in out.get("parsed") or []:
        for k in ("error", "flag"):
            if row and row.get(k):
                row[k] = i18n.bank_from_en(row[k], lang)
    out["issues"] = [i18n.bank_from_en(x, lang) for x in out.get("issues") or []]
    return out


@router.get("/transfers/{id}/file", operation_id="transfer.file", tags=["banking"], summary="The SEPA transfer file (pain.001 XML)",
            responses={200: {"content": {"application/xml": {}}}})
def transfer_file(id: str, request: Request, session: Session = Depends(get_session)):
    from . import banking, i18n
    ctx = _ctx(session, request)
    b = session.get(banking.TransferBatch, id)
    if b is None or not banking._visible(ctx, b.account_id):
        raise CommandError(i18n.bank("err_transfer_file", ctx.lang), 404, code="transfer_not_found")
    from . import pain_check  # checked again before it leaves: also files made by an older version, and new XSDs
    report = pain_check.validate(b.xml, (b.version or "pain.001.001.09")[-2:])
    if not report.ok:
        raise CommandError(i18n.bank("err_pain_invalid", ctx.lang, "; ".join(report.errors[:3])), 409, code="pain_invalid",
                           errors=report.errors[:20])
    return Response(b.xml, media_type="application/xml", headers={"Content-Disposition": content_disposition("attachment", b.filename)})


def _payee(ctx, id: str, name: str | None, iban: str | None):
    from . import banking, i18n
    d = documents._doc(ctx, id, write=False)
    pd = banking.payment_data(ctx.session, d, ctx.lang)
    iban = iban or pd["iban"]
    name = name or pd["name"]
    if not iban:
        raise CommandError(i18n.bank("err_no_iban", ctx.lang), 409, code="no_iban")
    problem = banking.iban_problem(iban, ctx.lang)
    if problem:
        raise CommandError(problem, 409, code="bad_iban")
    if not name:
        raise CommandError(i18n.bank("err_no_payee", ctx.lang), 409, code="no_payee")
    return pd, iban, name


@router.get("/documents/{id}/girocode.svg", operation_id="document.girocode", tags=["banking"],
            summary="GiroCode (EPC QR, euro only) of an invoice for the banking app; name, IBAN, amount, purpose can be overridden",
            responses={200: {"content": {"image/svg+xml": {}}}})
def girocode(id: str, request: Request, name: str | None = None, iban: str | None = None, amount: float | None = None,
             purpose: str | None = None, bic: str | None = None, currency: str | None = None, session: Session = Depends(get_session)):
    import io as _io
    import segno
    from . import banking, i18n
    ctx = _ctx(session, request)
    pd, iban, name = _payee(ctx, id, name, iban)
    cur = (currency or pd["currency"] or "EUR").upper()
    if cur != "EUR":
        raise CommandError(i18n.bank("err_girocode_chf" if cur == "CHF" else "err_girocode_currency", ctx.lang, cur), 409, code="not_euro")
    payload = banking.girocode_payload(name, iban, amount if amount is not None else pd["amount"], purpose or pd["purpose"], bic or pd["bic"])
    buf = _io.BytesIO()
    segno.make_qr(payload, error="m", encoding="utf-8").save(buf, kind="svg", scale=6, border=2, xmldecl=False)
    return Response(buf.getvalue(), media_type="image/svg+xml", headers={"Cache-Control": "no-store"})


@router.get("/documents/{id}/qrbill.svg", operation_id="document.qrbill", tags=["banking"],
            summary="Swiss QR-bill code (Swiss QR Code with the Swiss cross, CHF or EUR) of an invoice for the banking app; "
                    "payee, address, IBAN, amount, currency, reference and message can be overridden",
            responses={200: {"content": {"image/svg+xml": {}}}})
def qrbill_svg(id: str, request: Request, name: str | None = None, iban: str | None = None, amount: float | None = None,
               currency: str | None = None, street: str | None = None, number: str | None = None, postal_code: str | None = None,
               town: str | None = None, country: str | None = None, reference: str | None = None, message: str | None = None,
               session: Session = Depends(get_session)):
    from . import i18n, qrbill
    ctx = _ctx(session, request)
    pd, iban, name = _payee(ctx, id, name, iban)
    adr = pd["address"]
    try:
        text = qrbill.payload(iban=iban, name=name, street=street if street is not None else adr["street"],
                              number=number if number is not None else adr["number"],
                              postal_code=postal_code if postal_code is not None else (adr["postal_code"] or ""),
                              town=town if town is not None else (adr["town"] or ""), country=(country or adr["country"] or "").upper(),
                              amount=amount if amount is not None else pd["amount"], currency=(currency or pd["currency"] or "CHF").upper(),
                              reference=reference if reference is not None else pd["reference"],
                              message=message if message is not None else pd["purpose"])
    except qrbill.QrBillError as exc:
        raise CommandError(i18n.bank(exc.key, ctx.lang, *exc.args_), 409, code="qrbill_invalid") from exc
    return Response(qrbill.svg(text), media_type="image/svg+xml", headers={"Cache-Control": "no-store"})


@router.post("/banking/blz", operation_id="banking.blz_upload", tags=["banking"],
             summary="Administrators: upload the Bundesbank bank code file (Bankleitzahlendatei, fixed-width TXT) for bank names and BIC")
def blz_upload(request: Request, file: UploadFile = File(...), session: Session = Depends(get_session)):
    from . import auth
    ctx = _ctx(session, request)
    if not auth.is_admin(session, ctx.user_id) or ctx.via == "mcp":
        raise CommandError("Only an administrator may do this.", 403, code="admin_required")
    data = read_upload(file)
    lines = data.decode("latin-1", errors="replace").splitlines()
    if not lines or not all(len(x) >= 150 and x[:8].isdigit() for x in lines[:5]):
        raise CommandError("This is not the Bundesbank bank code file (fixed-width text, one bank code per line).", 400, code="not_blz")
    (settings.data_dir / "blz.txt").write_bytes(data)
    return {"banks": sum(1 for x in lines if len(x) >= 150 and x[8] == "1")}

