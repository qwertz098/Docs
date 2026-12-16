"""Commands for PDF forms (pdfforms.py does the reading and writing in the reader process or sandbox): the fields of
a document's form, and filling it in as the document's next version (the empty form stays as the version before)."""
from typing import Any

from . import models as m
from . import schemas as s
from . import storage
from .auditlog import audit
from .commands import CommandError, Context, command


class FieldBox(s.BaseModel):
    page: int
    rect: list[float] = s.Field(description="[left, top, width, height] as shares of the page as shown (0..1, from the top left)")
    state: str | None = s.Field(None, description="checkbox/radio: the state this box stands for")


class FormField(s.BaseModel):
    name: str = s.Field(description="The field's full name; the key in document.form_fill's values")
    label: str = s.Field(description="What the form calls it (its tooltip /TU), else the last part of its name")
    type: str = s.Field(description="text | checkbox | radio | choice | signature")
    value: str = s.Field("", description="What is in it now; a box or radio group: its state ('' = off)")
    options: list[str] = s.Field([], description="choice: its entries (the values written); checkbox/radio: its on-states")
    option_labels: list[str] = s.Field([], description="What each option is called, when that differs from its value (same order): "
                                                       "a choice's shown text, a radio group's /Opt or tooltips")
    readonly: bool = False
    multiline: bool = False
    max_len: int | None = None
    combo: bool = s.Field(False, description="choice: a drop-down that also takes own text")
    page: int | None = None
    boxes: list[FieldBox] = s.Field([], description="Where the field is on its page(s), to mark it on the page picture")
    signed: bool = s.Field(False, description="signature: it holds a signature (the filled copy no longer carries it validly)")


class FormOut(s.BaseModel):
    document_id: str
    version: int = s.Field(description="The version whose form this is (the newest)")
    fields: list[FormField]
    xfa: bool = s.Field(False, description="The PDF also has an XFA form; Docs fills the AcroForm fields only")


class FormFillIn(s.BaseModel):
    id: str
    values: dict[str, Any] = s.Field(description="Field name → text; a box: true/false (or its state); a radio group: its state")


def _form_file(ctx: Context, doc_id: str, write: bool):
    from .documents import _doc
    from .filing import main_file
    d = _doc(ctx, doc_id, write=write)
    f = main_file(d)
    if f is None or f.content_type != "application/pdf":
        raise CommandError("Only a PDF can have a form.", 400, code="no_form")
    if (d.fields or {}).get("_locked"):
        raise CommandError("The PDF is protected by a password; Docs does not write into it.", 422, code="pdf_locked")
    return d, f


@command("document.form", "The fields of a document's PDF form (name, label, type, value, choices) to fill in with document.form_fill",
         input=s.IdIn, output=FormOut, method="GET", path="/documents/{id}/form")
def form(ctx: Context, p: s.IdIn) -> FormOut:
    from . import sandbox
    d, f = _form_file(ctx, p.id, write=False)
    try:
        got = sandbox.form_fields(storage.get(f.storage_key))
    except ValueError as exc:
        raise CommandError(str(exc), 422, code="no_form") from exc
    return FormOut(document_id=d.id, version=f.version, fields=[FormField(**x) for x in got["fields"]], xfa=bool(got.get("xfa")))


@command("document.form_fill", "Fill in a document's PDF form: Docs writes the values into a copy and stores it as the document's "
         "next version (marked as made by Docs); the empty form stays as the version before. 422 for a value that does not fit",
         input=FormFillIn, output=s.DocumentDetail, method="POST", path="/documents/{id}/form", kind="write")
def form_fill(ctx: Context, p: FormFillIn) -> s.DocumentDetail:
    from . import sandbox
    from .documents import detail
    from .filing import add_version
    if not p.values:
        raise CommandError("Nothing to fill in.", code="nothing_filled")
    d, f = _form_file(ctx, p.id, write=True)
    try:
        data = sandbox.form_fill(storage.get(f.storage_key), p.values)
    except ValueError as exc:
        raise CommandError(str(exc), 422, code="form_value") from exc
    stem = f.filename.rsplit(".", 1)[0]
    name = stem if stem.endswith("(filled in)") else f"{stem} (filled in)"
    try:
        new = add_version(ctx.session, d, data, name + ".pdf", "application/pdf", ctx.actor)
    except CommandError as exc:
        if exc.code == "duplicate":
            raise CommandError("The form already holds these values.", 409, code="unchanged") from exc
        raise
    new.check_detail = {**(new.check_detail or {}), "derived": {"how": "form", "from": [
        {"document_id": d.id, "file_id": f.id, "sha256": f.sha256, "pages": []}]}}
    audit(ctx.session, ctx.actor, "form_filled", d.id, {"fields": sorted(p.values)[:100], "from_version": f.version, "version": new.version,
                                                        "via": ctx.via})
    ctx.session.flush()
    ctx.session.refresh(d)
    return detail(d)


def has_form(d: m.Document) -> int:
    """How many fields of the document's form a person can fill in (0: none, or not read since forms are known)."""
    return int((d.fields or {}).get("_form") or 0)
