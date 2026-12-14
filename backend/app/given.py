"""What a person gives along with a file: tags, a correspondent, a document type and custom field values. They come
from the folder names of the folder script and the desktop app (Kristian 2026-12-14: „Ordnername = wert eines
festzulegenden Feldes oder Ordner = tag."; the script maps each folder level, `--levels`) and from `#Name=Wert`
markers of a forwarded mail. One place applies them for the intake link, the device upload and mail-in.

- Tags: whitespace collapsed (Unicode NFC, so a macOS folder name in decomposed form is the same word), at most
  MAX_TAGS, each cut to MAX_TAG characters, set with source "rule" like the personal drop folders' sub-folder tags.
  (Mail keeps its own #tag rules in inbox.apply: known tags set, typos forgiven, other words only suggested.)
- Correspondent and document type: an existing one of that name (any case); a document type also by its code, by the
  name the app shows for a built-in type in any of its languages ("Rechnung" is the built-in invoice) and by the
  reminder and credit-note aliases (suggest.TYPE_NAMES); else created, as tags are created from folder names.
- Custom field: the field of the document's space with that name (any case); the value is checked and converted by
  the field's type (fields.columns; a date also as 31.12.2026, a number or amount also with a decimal comma). A choice
  that is not an option yet is added to the field when the person behind the upload may define fields (administrators,
  or the sole user: the rule of field.save) and the field has room (fields.MAX_OPTIONS); else it is not set.
- What is not set comes back as a warning (code, message, field); the file is stored all the same.
- Given values count as the person's: a correspondent or type given this way is noted in suggestions["_given"], so
  applying all suggestions later never replaces it (recognition itself only writes suggestions, and the bank file
  reader sets a type only where none is set); custom field values are never written by recognition.
"""
import re
import unicodedata
from dataclasses import dataclass, field

from sqlalchemy import select

from . import models as m
from . import schemas as s
from .commands import CommandError, Context

MAX_TAGS, MAX_TAG = 10, 60  # tags given with a file: at most 10, each cut to 60 characters
MAX_FIELDS = 10  # custom field values given with a file
MAX_NAME = 120  # correspondent and document type names given with a file (the type's column holds 120)
MAX_VALUE = 200  # a custom field value given with a file (a folder name or a mail marker)
GIVEN_KEY = "_given"  # suggestions["_given"]: the document's values that were given (["correspondent", "doc_type"])

# The names the app shows for the built-in document types (frontend locales dt_<code>; a test keeps them equal), so a
# folder "Rechnung" or "Facture" is the built-in invoice and not a second type of that name.
BUILTIN_TYPE_NAMES: dict[str, tuple[str, ...]] = {
    "invoice": ("Invoice", "Rechnung", "Facture", "Factura", "Fattura", "发票", "請求書"),
    "contract": ("Contract", "Vertrag", "Contrat", "Contrato", "Contratto", "合同", "契約"),
    "letter": ("Letter", "Brief", "Courrier", "Carta", "Lettera", "信函", "手紙"),
    "receipt": ("Receipt", "Beleg", "Reçu", "Recibo", "Ricevuta", "收据", "領収書"),
    "insurance": ("Insurance", "Versicherung", "Assurance", "Seguro", "Assicurazione", "保险", "保険"),
    "tax": ("Tax", "Steuer", "Impôts", "Impuestos", "Tasse", "税务", "税務"),
    "payslip": ("Payslip", "Gehaltsabrechnung", "Fiche de paie", "Nómina", "Busta paga", "工资单", "給与明細"),
    "statement": ("Statement", "Kontoauszug", "Relevé de compte", "Extracto", "Estratto conto", "对账单", "明細書"),
    "reminder": ("Payment reminder", "Mahnung", "Rappel de paiement", "Recordatorio de pago", "Sollecito di pagamento", "催款通知", "督促状"),
    "credit_note": ("Credit note", "Gutschrift", "Avoir", "Nota de crédito", "Nota di credito", "贷项通知单", "クレジットノート"),
    "till_receipt": ("Till receipt", "Kassenbon", "Ticket de caisse", "Tique de caja", "Scontrino", "购物小票", "レシート"),
    "payment_file": ("Payment file", "Zahlungsdatei", "Fichier de paiement", "Fichero de pagos", "File di pagamento", "付款文件", "支払ファイル"),
    "other": ("Other", "Sonstiges", "Autre", "Otro", "Altro", "其他", "その他"),
}


def clean(value, limit: int) -> str:
    """A name as given: Unicode NFC, whitespace collapsed, cut to `limit` characters."""
    return " ".join(unicodedata.normalize("NFC", str(value or "")).split())[:limit]


def _fold(value) -> str:
    return clean(value, 1000).casefold()


@dataclass
class Given:
    tags: list[str] = field(default_factory=list)
    correspondent: str | None = None
    doc_type: str | None = None
    fields: dict[str, tuple[str, str]] = field(default_factory=dict)  # folded name → (name, value), in the given order
    warnings: list[dict] = field(default_factory=list)  # what was refused while reading the entries

    def __bool__(self) -> bool:
        return bool(self.tags or self.correspondent or self.doc_type or self.fields)


def warning(code: str, message: str, name: str | None = None) -> dict:
    return {"code": code, "message": message, "field": name}


def add_field(g: Given, name: str, value: str) -> None:
    """One custom field value (the last one given for a name wins); refused entries become warnings."""
    name, value = clean(name, 80), clean(value, MAX_VALUE)
    if not name:
        g.warnings.append(warning("bad_field", "A field value is given as Name=Value."))
    elif not value:
        g.warnings.append(warning("empty_value", f"{name}: no value.", name))
    elif len(g.fields) >= MAX_FIELDS and _fold(name) not in g.fields:
        g.warnings.append(warning("too_many_fields", f"{name}: at most {MAX_FIELDS} field values per file.", name))
    else:
        g.fields[_fold(name)] = (name, value)


# Where a folder level or a mail marker `#Name=Wert` goes, by its key (English and German); any other name is a
# custom field. The folder script has the same keys for `--levels` (plus field:<Name>/feld:<Name> and skip/ignorieren).
TARGETS = {"tag": "tag", "tags": "tag", "schlagwort": "tag", "correspondent": "correspondent", "korrespondent": "correspondent",
           "type": "doc_type", "doctype": "doc_type", "dokumentart": "doc_type"}


def target_of(name: str) -> str | None:
    """"tag", "correspondent" or "doc_type" for a built-in key, None for a custom field's name."""
    return TARGETS.get(_fold(name))


def from_markers(pairs: list[tuple[str, str]]) -> Given:
    """`#Name=Wert` markers of a mail (inbox.markers): correspondent, document type and custom fields. #tag=… goes with
    the mail's other #tags (inbox.markers), which keep their own rules."""
    g = Given()
    for name, value in pairs:
        kind = target_of(name)
        if kind in ("correspondent", "doc_type") and not clean(value, MAX_NAME):
            g.warnings.append(warning("empty_value", f"{name}: no value.", name))
        elif kind == "correspondent":
            g.correspondent = clean(value, MAX_NAME)
        elif kind == "doc_type":
            g.doc_type = clean(value, MAX_NAME)
        elif kind is None:
            add_field(g, name, value)
    return g


MAX_LEVELS = 20  # entries of `levels`


def levels_of(text: str | None) -> list[tuple[str, str | None]]:
    """`levels` as the folder script gives it ("korrespondent,feld:Jahr"): one (target, field name) per folder level
    from the start folder down; targets tag, correspondent, doc_type, field, skip. CommandError 400 for an unknown key."""
    out: list[tuple[str, str | None]] = []
    for raw in [x for x in (text or "").split(",")][:MAX_LEVELS] if (text or "").strip() else []:
        key, _, name = clean(raw, 200).partition(":")
        k = _fold(key)
        if k in ("field", "feld") and clean(name, 80):
            out.append(("field", clean(name, 80)))
        elif k in ("skip", "ignorieren"):
            out.append(("skip", None))
        elif not name and k in TARGETS:
            out.append((TARGETS[k], None))
        else:
            raise CommandError(f"levels: „{clean(raw, 80)}“ is not tag, correspondent, type, field:<name> or skip "
                               "(schlagwort, korrespondent, dokumentart, feld:<Name>, ignorieren).", 400, code="bad_levels")
    return out


def from_form(tags: list[str] | None = None, correspondent: str | None = None, doc_type: str | None = None,
              fields: list[str] | None = None, folder: str | None = None, levels: str | None = None) -> Given:
    """The form fields of an upload: repeated `tags`, `correspondent`, `doctype`, repeated `field` as Name=Value; and
    the folder script's `folder` (the file's folder below the start folder, parts split at / or \\) with `levels`
    (levels_of): each folder level goes where its entry says, deeper levels become tags."""
    plan = levels_of(levels)
    words: list[str] = list(tags or [])
    g = Given(correspondent=clean(correspondent, MAX_NAME) or None, doc_type=clean(doc_type, MAX_NAME) or None)
    for raw in fields or []:
        name, sep, value = str(raw).partition("=")
        if not sep:
            g.warnings.append(warning("bad_field", f"„{clean(raw, 80)}“: a field value is given as Name=Value."))
            continue
        add_field(g, name, value)
    parts = [p for p in (clean(x, 1000) for x in re.split(r"[/\\]", folder or "")) if p and p not in (".", "..")]
    for i, part in enumerate(parts[:MAX_LEVELS * 2]):
        kind, fname = plan[i] if i < len(plan) else ("tag", None)
        if kind == "tag":
            words.append(part)
        elif kind == "correspondent":
            g.correspondent = clean(part, MAX_NAME)
        elif kind == "doc_type":
            g.doc_type = clean(part, MAX_NAME)
        elif kind == "field" and fname:
            add_field(g, fname, part)
    names: dict[str, str] = {}
    for x in words:
        n = clean(x, MAX_TAG)
        if n:
            names.setdefault(n.casefold(), n)
    g.tags = list(names.values())[:MAX_TAGS]
    return g


# --- correspondent and document type ----------------------------------------------------------------------------

def correspondent(session, name: str) -> m.Correspondent:
    """The correspondent of this name (any case, also beyond ASCII), else a new one."""
    want = _fold(name)
    hit = next((c for c in session.scalars(select(m.Correspondent)) if _fold(c.name) == want), None)
    if hit is not None:
        return hit
    c = m.Correspondent(name=clean(name, 200))
    session.add(c)
    session.flush()
    return c


def doc_type(session, name: str) -> m.DocType:
    """The document type this name means: one of that name or code (any case), the built-in type the app shows under
    this name in any language, a person's own type for a built-in reminder or credit note; else a new type."""
    from . import suggest
    want = _fold(name)
    types = list(session.scalars(select(m.DocType)))
    hit = next((t for t in types if _fold(t.name) == want or _fold(t.code) == want), None)
    code = next((c for c, names in BUILTIN_TYPE_NAMES.items() if want in {_fold(x) for x in names}), None) or suggest.builtin_type(None, name)
    if hit is None and code:
        own = suggest.type_named(code, [(t.code, t.name) for t in types])
        hit = next((t for t in types if t.code == own), None) if own else None
    if hit is not None:
        return hit
    base = re.sub(r"[^a-z0-9]+", "_", want).strip("_")[:40] or "type"
    code, n = base, 1
    while any(t.code == code for t in types):
        n += 1
        code = f"{base[:36]}_{n}"
    t = m.DocType(code=code, name=clean(name, MAX_NAME))
    session.add(t)
    session.flush()
    return t


# --- custom fields ----------------------------------------------------------------------------------------------

_DMY = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})")
_DECIMAL_COMMA = re.compile(r"-?\d+(?:\.\d{3})*,\d+|-?\d+,\d+")


def _typed(f, value: str):
    """A folder name or mail marker as the field's type takes it (fields.columns checks it)."""
    if f.type == "date" and (mm := _DMY.fullmatch(value)):
        return f"{mm.group(3)}-{int(mm.group(2)):02d}-{int(mm.group(1)):02d}"
    if f.type in ("number", "money"):
        v = value.replace(" ", "").replace("\u00a0", "")
        if f.type == "money" and f.currency:  # "12,50 EUR" or "12,50€" in the field's own currency (another one is refused)
            marks = (f.currency, "€") if f.currency == "EUR" else (f.currency,)
            for mark in marks:
                if v.upper().endswith(mark):
                    v = v[:-len(mark)]
                elif v.upper().startswith(mark):
                    v = v[len(mark):]
        if _DECIMAL_COMMA.fullmatch(v):
            v = v.replace(".", "").replace(",", ".")
        return v
    return value


def may_define(session, user_id: str | None, space_id: str | None) -> bool:
    """Whether this person may change the field definitions of the space (field.save: administrators, or the sole
    user where they may write); nobody (an internal job) may not."""
    from . import auth, fields
    if user_id is None or space_id is None:
        return False
    if not auth.is_admin(session, user_id) and auth.several_people(session):
        return False
    try:
        fields._manage(Context(session=session, actor="rule", user_id=user_id), space_id)
    except CommandError:
        return False
    return True


def _add_option(ctx: Context, f, value: str, person: str | None) -> str | None:
    """Add a choice to a select field for a person who may define fields; the reason it was not added, else None."""
    from . import fields
    from .auditlog import audit
    if not may_define(ctx.session, person, f.space_id):
        return f"{f.name}: „{value}“ is not an option (only an administrator adds options)."
    if len(f.options or []) >= fields.MAX_OPTIONS:
        return f"{f.name}: „{value}“ is not an option and the field has {fields.MAX_OPTIONS} options already."
    f.options = [*(f.options or []), value[:fields.MAX_TEXT]]
    ctx.session.flush()
    from .auth import user_of
    audit(ctx.session, user_of(ctx.session, person).login if person else ctx.actor, "field_save", None,
          {"field": f.id, "space": f.space_id, "name": f.name, "type": f.type, "option_added": value, "via": ctx.actor})
    return None


def _set_field(ctx: Context, d: m.Document, name: str, value: str, person: str | None) -> dict | None:
    """One value on one document; a warning when it is not set."""
    from . import fields
    f = fields.field_of(ctx.session, d, name)
    if f is None:
        return warning("unknown_field", f"The space has no field „{name}“.", name)
    if f.type == "document":
        return warning("not_given", f"{f.name}: a link to a document is not given by a name.", f.name)
    v = _typed(f, value)
    if f.type == "select" and not any(_fold(o) == _fold(v) for o in f.options or []):
        why = _add_option(ctx, f, v, person)
        if why is not None:
            return warning("bad_option", why, f.name)
    try:
        before, after = fields.store(ctx, d, f, v)
    except CommandError as exc:
        return warning(exc.code or "bad_value", str(exc), f.name)
    if before != after:
        from .auditlog import audit
        audit(ctx.session, ctx.actor, "fields", d.id, {"changes": {f.name: [str(before), str(after)]}, "given": True})
    return None


# --- applying ---------------------------------------------------------------------------------------------------

def in_lang(warnings: list[dict], lang: str) -> list[dict]:
    """The warnings' messages in the reader's language (i18n.detail), as the errors of an upload."""
    from . import i18n
    return [{**w, "message": i18n.detail(w["message"], w.get("code"), lang)} for w in warnings]


def apply(ctx: Context, docs: list[m.Document], g: Given, source: str = "rule", person: str | None = None,
          tags: bool = True) -> list[dict]:
    """Put what was given on each stored document; returns the warnings (each once). `person`: who gave it (adds
    missing choices when allowed), default the caller; `tags`: False where the caller sets the tags its own way (mail)."""
    out = list(g.warnings)
    if not docs or not g:
        return out
    from . import documents, search
    person = ctx.user_id if person is None else person
    if tags and g.tags:  # existing tags as they are written (any case, also beyond ASCII, where SQLite's lower() is not)
        have: dict[str, str] = {}
        for t in ctx.session.scalars(select(m.Tag).where(m.Tag.kind == "label")):
            have.setdefault(_fold(t.name), t.name)
        g.tags = list(dict.fromkeys(have.get(_fold(x), x) for x in g.tags))
    corr = correspondent(ctx.session, g.correspondent) if g.correspondent else None
    dtype = doc_type(ctx.session, g.doc_type) if g.doc_type else None
    for d in docs:
        if tags and g.tags:
            try:
                documents.tag_document(ctx, s.TagChangeIn(id=d.id, add=g.tags, group=None, source=source))
            except CommandError as exc:  # the file is stored; what was given is only not set
                w = warning(exc.code or "not_set", str(exc))
                if w not in out:
                    out.append(w)
        if corr is not None or dtype is not None:
            mark = set((d.suggestions or {}).get(GIVEN_KEY) or [])
            if corr is not None:
                d.correspondent_id = corr.id
                mark.add("correspondent")
            if dtype is not None:
                d.doc_type_id = dtype.id
                mark.add("doc_type")
            d.suggestions = {**(d.suggestions or {}), GIVEN_KEY: sorted(mark)}
            from .auditlog import audit
            audit(ctx.session, ctx.actor, "update", d.id, {"correspondent": corr.name if corr else None,
                                                           "doc_type": dtype.code if dtype else None, "given": True})
        for name, value in g.fields.values():
            refused = _set_field(ctx, d, name, value, person)
            if refused is not None and refused not in out:
                out.append(refused)
        ctx.session.flush()
        ctx.session.expire(d, ["correspondent", "doc_type"])
        search.index(ctx.session, d)
    from .masterdata import forget_pool
    forget_pool(all_spaces=True)
    return out
