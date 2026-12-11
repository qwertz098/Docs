"""Small workflows (standalone Docs; documents owned by an ERP are left to the ERP).

First workflow, "invoice to pay":
- An invoice with an amount that is not marked paid gets the status tags `unpaid` and `todo` and its due date (from the
  suggestions) when it is filed or its suggestions are applied.
- `document.mark_paid` (button in the UI, link in the reminder mail, MCP) sets `paid`, the paid date, and removes
  `unpaid` and `todo`.
- Reminders: once a day for invoices due within `DOCS_REMIND_DAYS` days or overdue, by mail when SMTP is set up
  (`DOCS_SMTP_*`, `DOCS_NOTIFY_EMAIL`), with a signed link valid for 30 days that marks exactly this invoice paid.
"""
import hashlib
import hmac
import os
import smtplib
import time
from datetime import date, timedelta
from email.message import EmailMessage

from sqlalchemy import select

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command
from .config import settings

LINK_DAYS = 30


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def has_tag(d: m.Document, name: str) -> bool:
    return any(t.name == name and t.kind == "status" for t in d.tags)


def on_filed(ctx: Context, d: m.Document) -> None:
    """Called after filing or applying suggestions."""
    from .service import tag_document
    if d.owner_app != "docs" or not d.doc_type or d.doc_type.code != "invoice" or d.amount is None:
        return
    if has_tag(d, "paid") or has_tag(d, "unpaid"):
        return
    due = (d.suggestions or {}).get("due_date", {})
    if d.due_date is None and isinstance(due, dict) and due.get("value"):
        try:
            d.due_date = date.fromisoformat(str(due["value"]))
        except ValueError:
            pass
    tag_document(ctx, s.TagChangeIn(id=d.id, add=["unpaid", "todo"], source="rule"))


class PaidIn(s.BaseModel):
    id: str
    paid_on: date | None = s.Field(None, description="Default today")


@command("document.mark_paid", "Mark an invoice paid (sets the tag paid and the paid date, removes unpaid and todo)",
         input=PaidIn, output=s.DocumentDetail, method="POST", path="/documents/{id}/paid", kind="write")
def mark_paid(ctx: Context, p: PaidIn) -> s.DocumentDetail:
    from .service import _doc, audit, detail, tag_document
    d = _doc(ctx, p.id)
    if d.owner_app != "docs":
        raise CommandError("Payments of ERP documents are kept in the ERP.", 409)
    paid_on = (p.paid_on or date.today()).isoformat()
    d.fields = {**(d.fields or {}), "paid_on": paid_on}
    out = tag_document(ctx, s.TagChangeIn(id=d.id, add=["paid"], remove=["unpaid", "todo"], source="user"))
    audit(ctx.session, ctx.actor, "paid", d.id, {"paid_on": paid_on, "via": ctx.via})
    return detail(d) if out is None else out


# --- signed links in mails ---------------------------------------------------------------------------------

def _key() -> bytes:
    from .auth import _secret
    return hashlib.sha256(b"action:" + _secret()).digest()


def action_token(doc_id: str, action: str = "paid", days: int = LINK_DAYS) -> str:
    exp = str(int(time.time()) + days * 86400)
    sig = hmac.new(_key(), f"{doc_id}|{action}|{exp}".encode(), hashlib.sha256).hexdigest()[:32]
    return f"{doc_id}.{action}.{exp}.{sig}"


def read_token(token: str) -> tuple[str, str] | None:
    try:
        doc_id, action, exp, sig = token.split(".")
    except ValueError:
        return None
    good = hmac.new(_key(), f"{doc_id}|{action}|{exp}".encode(), hashlib.sha256).hexdigest()[:32]
    if not hmac.compare_digest(sig, good) or int(exp) < time.time():
        return None
    return doc_id, action


# --- reminders ----------------------------------------------------------------------------------------------------

def smtp_ready() -> bool:
    return bool(_env("DOCS_SMTP_HOST") and _env("DOCS_NOTIFY_EMAIL"))


def send_mail(to: str, subject: str, text: str) -> None:
    msg = EmailMessage()
    msg["From"] = _env("DOCS_SMTP_FROM") or to
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(text)
    port = int(_env("DOCS_SMTP_PORT", "587"))
    with smtplib.SMTP(_env("DOCS_SMTP_HOST"), port, timeout=30) as smtp:
        if _env("DOCS_SMTP_STARTTLS", "1") == "1":
            smtp.starttls()
        if _env("DOCS_SMTP_USER"):
            smtp.login(_env("DOCS_SMTP_USER"), _env("DOCS_SMTP_PASSWORD"))
        smtp.send_message(msg)


def due_invoices(session, today: date | None = None) -> list[m.Document]:
    today = today or date.today()
    days = int(_env("DOCS_REMIND_DAYS", "3"))
    out = []
    for d in session.scalars(select(m.Document).where(m.Document.deleted_at.is_(None), m.Document.due_date.is_not(None))):
        if has_tag(d, "unpaid") and d.due_date <= today + timedelta(days=days) and (d.fields or {}).get("reminded_on") != today.isoformat():
            out.append(d)
    return out


def remind(session, today: date | None = None) -> int:
    """One mail with all invoices due soon or overdue; each with its 'paid' link. Returns how many were listed."""
    today = today or date.today()
    docs = due_invoices(session, today)
    if not docs or not smtp_ready():
        return 0
    base = _env("DOCS_PUBLIC_URL", "http://127.0.0.1:8090").rstrip("/")
    lines = []
    for d in sorted(docs, key=lambda x: x.due_date):
        state = "überfällig" if d.due_date < today else "fällig"
        amount = f"{float(d.amount):.2f} {d.currency or 'EUR'}".replace(".", ",") if d.amount is not None else ""
        lines.append(f"- {d.title} ({d.correspondent.name if d.correspondent else ''}), {amount}, {state} am {d.due_date:%d.%m.%Y}\n"
                     f"  Ist bezahlt: {base}/act/{action_token(d.id)}\n  Ansehen: {base}/documents/{d.id}")
    send_mail(_env("DOCS_NOTIFY_EMAIL"), f"Docs: {len(docs)} Rechnung(en) zu bezahlen",
              "Diese Rechnungen sind bald fällig oder überfällig:\n\n" + "\n\n".join(lines) +
              f"\n\nDie Links gelten {LINK_DAYS} Tage und markieren nur die jeweilige Rechnung als bezahlt.\n")
    for d in docs:
        d.fields = {**(d.fields or {}), "reminded_on": today.isoformat()}
    session.commit()
    return len(docs)
