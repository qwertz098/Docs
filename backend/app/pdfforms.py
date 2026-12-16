"""Filling in PDF forms in Docs (owner 2026-12-15: „ausfüllen schon umgesetzt?“ – „dann pdf formular“).

A PDF with form fields (AcroForm) is filled in on the document page; Docs writes the values into a copy and stores it as
the document's next version: the empty form stays as it was, as the version before (originals are never changed). The
copy is marked as made by Docs (`derived` {how: form}). Values are written as the PDF's own field values (/V) with an
appearance pypdf draws for text fields and NeedAppearances set, so viewers show them; boxes and radio buttons take one of
their own states. Signature fields, push buttons and read-only fields are shown but not filled; XFA-only forms are not
supported (their fields are not AcroForm fields).

Reading and writing run in the reader child process or the sandbox (sandbox_server `form`, `form_fill`): the PDF came
from outside.
"""
import io
from typing import Any

MAX_FIELDS = 500
MAX_VALUE = 5000

FF_READONLY = 1
FF_MULTILINE = 1 << 12
FF_NOTOGGLEOFF = 1 << 14
FF_RADIO = 1 << 15
FF_PUSHBUTTON = 1 << 16
FF_COMBO = 1 << 17


class FormError(ValueError):
    pass


def _reader(data: bytes):
    from pypdf import PdfReader
    r = PdfReader(io.BytesIO(data))
    if r.is_encrypted:
        if not r.decrypt(""):
            raise FormError("The PDF is protected by a password.")
        raise FormError("The PDF is protected (print or copy limits): Docs does not write into it.")
    return r


def _text(x: Any) -> str:
    return str(x if x is not None else "").replace("\x00", "").strip()


def _terminals(reader) -> list[tuple[str, Any, dict]]:
    """The fields that hold a value: (full name, field object, inherited {FT, Ff, DA}), in the form's order. A field's
    widgets are its kids without a name of their own (or the field itself)."""
    cat = reader.root_object if hasattr(reader, "root_object") else reader.trailer["/Root"]  # a reader or a writer
    root = cat.get("/AcroForm")
    root = root.get_object() if root is not None else None
    out: list[tuple[str, Any, dict]] = []
    seen: set[int] = set()

    def walk(ref, prefix: str, inherited: dict, depth: int) -> None:
        if depth > 20 or len(out) >= MAX_FIELDS:
            return
        obj = ref.get_object()
        key = id(obj)
        if key in seen:
            return
        seen.add(key)
        own = {k: obj[k] for k in ("/FT", "/Ff", "/DA") if k in obj}
        inh = {**inherited, **own}
        t = _text(obj.get("/T"))
        name = f"{prefix}.{t}" if prefix and t else (t or prefix)
        named = [k for k in (obj.get("/Kids") or []) if "/T" in k.get_object()]
        if named:
            for k in named:
                walk(k, name, inh, depth + 1)
            return
        if name:
            out.append((name, obj, inh))

    for f in (root or {}).get("/Fields") or []:
        walk(f, "", {}, 0)
    return out


def _widgets(obj) -> list:
    kids = [k.get_object() for k in obj.get("/Kids") or []]
    return kids or [obj]


def _states(obj) -> list[str]:
    """The "on" states of a box or radio group (from the widgets' appearance dictionaries)."""
    out: list[str] = []
    for w in _widgets(obj):
        ap = (w.get("/AP") or {}).get("/N") or {}
        for name in getattr(ap, "keys", lambda: [])():
            if name != "/Off" and str(name)[1:] not in out:
                out.append(str(name)[1:])
    return out


def _box(widget, page) -> list[float] | None:
    """Where a widget sits on its page as it is shown (its /Rotate applied): [left, top, width, height], each a share of
    the page (0..1, from the top left), for marking the field on the page picture."""
    try:
        x1, y1, x2, y2 = (float(v) for v in widget["/Rect"])
        box = page.cropbox
        left, bottom, w, h = float(box.left), float(box.bottom), float(box.width), float(box.height)
        rot = int(page.get("/Rotate") or 0) % 360
    except Exception:  # noqa: BLE001  no usable rectangle: the field is listed without a mark
        return None
    if w <= 0 or h <= 0:
        return None
    pts = []
    for x, y in ((x1, y1), (x2, y2)):
        u, v = (x - left) / w, 1 - (y - bottom) / h  # from the top left, unturned
        pts.append({0: (u, v), 90: (1 - v, u), 180: (1 - u, 1 - v), 270: (v, 1 - u)}.get(rot, (u, v)))
    a, b = min(p[0] for p in pts), min(p[1] for p in pts)
    c, d = max(p[0] for p in pts), max(p[1] for p in pts)
    a, b, c, d = (max(0.0, min(1.0, z)) for z in (a, b, c, d))
    return [round(a, 4), round(b, 4), round(c - a, 4), round(d - b, 4)] if c > a and d > b else None


def _state_labels(f, states: list[str]) -> list[str]:
    """What a box's or radio group's choices are called: the field's /Opt (one name per widget) or a widget's tooltip;
    else the state names stay as they are (empty list)."""
    names: dict[str, str] = {}
    opt = f.get("/Opt") or []
    for i, w in enumerate(_widgets(f)):
        on = [str(k)[1:] for k in getattr((w.get("/AP") or {}).get("/N") or {}, "keys", lambda: [])() if k != "/Off"]
        if not on or on[0] in names:
            continue
        label = _text(opt[i]) if i < len(opt) else _text(w.get("/TU")) if w is not f else ""
        if label:
            names[on[0]] = label
    out = [names.get(x, x) for x in states]
    return out if out != states else []


def describe(reader) -> list[dict]:
    """The fields of a form: [{name, label, type, value, options, readonly, multiline, max_len, combo, page}]."""
    try:
        terms = _terminals(reader)
    except Exception:  # noqa: BLE001  a broken form has no fields Docs can fill
        return []
    page_of: dict[int, int] = {}
    pages_list = list(reader.pages)
    for n, p in enumerate(reader.pages):
        for a in p.get("/Annots") or []:
            try:
                page_of.setdefault(id(a.get_object()), n + 1)
            except Exception:  # noqa: BLE001
                continue
    out = []
    for name, f, inh in terms:
        ft = inh.get("/FT")
        flags = int(inh.get("/Ff") or 0)
        if ft not in ("/Tx", "/Btn", "/Ch", "/Sig") or (ft == "/Btn" and flags & FF_PUSHBUTTON):
            continue
        kind = {"/Tx": "text", "/Ch": "choice", "/Sig": "signature"}.get(ft) or ("radio" if flags & FF_RADIO else "checkbox")
        options: list[str] = []
        labels: list[str] = []  # what a choice shows; options hold what is written (an [export, shown] pair: the export value)
        if kind == "choice":
            for o in f.get("/Opt") or []:
                o = o.get_object() if hasattr(o, "get_object") else o
                pair = isinstance(o, list) and len(o) > 1
                options.append(_text(o[0] if pair else o))
                labels.append(_text(o[1] if pair else o))
        elif kind in ("checkbox", "radio"):
            options = _states(f)
            labels = _state_labels(f, options)
        value = f.get("/V")
        if isinstance(value, list):
            value = ", ".join(_text(v) for v in value)
        v = "" if kind == "signature" else _text(value)
        if kind in ("checkbox", "radio"):
            v = "" if v in ("", "/Off") else v.lstrip("/")
        pages = [page_of[id(w)] for w in _widgets(f) if id(w) in page_of]
        boxes: list[dict[str, Any]] = []
        for w in _widgets(f):
            if id(w) in page_of and len(boxes) < 50:
                box = _box(w, pages_list[page_of[id(w)] - 1])
                if box:
                    on = [str(k)[1:] for k in getattr((w.get("/AP") or {}).get("/N") or {}, "keys", lambda: [])() if k != "/Off"]
                    boxes.append({"page": page_of[id(w)], "rect": box, "state": on[0] if on and kind in ("checkbox", "radio") else None})
        out.append({"name": name, "label": _text(f.get("/TU")) or name.rsplit(".", 1)[-1], "type": kind, "value": v[:MAX_VALUE],
                    "options": options[:200], "option_labels": labels[:200] if labels != options else [], "readonly": bool(flags & FF_READONLY) or kind == "signature",
                    "multiline": bool(flags & FF_MULTILINE), "max_len": int(f["/MaxLen"]) if f.get("/MaxLen") is not None else None,
                    "combo": bool(flags & FF_COMBO), "page": min(pages) if pages else None,
                    "signed": kind == "signature" and f.get("/V") is not None, "boxes": boxes})
    return out


def count(reader) -> int:
    """How many fields a person can fill in (stored with the document when it is read: the document page offers the form)."""
    return len([f for f in describe(reader) if not f["readonly"]])


def fields_of(data: bytes) -> dict:
    r = _reader(data)
    return {"fields": describe(r), "xfa": "/XFA" in (r.trailer["/Root"].get("/AcroForm") or {})}


def fill(data: bytes, values: dict[str, Any]) -> bytes:
    """A copy of the PDF with the fields filled in (`values`: name → text, or for a box True/False or a state name)."""
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import NameObject, TextStringObject
    r = _reader(data)
    known = {f["name"]: f for f in describe(r)}
    checked: dict[str, Any] = {}
    for name, value in values.items():
        f = known.get(name)
        if f is None:
            raise FormError(f"No such field: {name}")
        if f["readonly"]:
            raise FormError(f"The field is read-only: {f['label']}")
        if f["type"] in ("checkbox", "radio"):
            on = f["options"][0] if f["options"] else "Yes"
            if isinstance(value, bool) or value in ("", None):
                state = on if value else "Off"
            else:
                state = str(value).lstrip("/")
                if state not in (*f["options"], "Off"):
                    raise FormError(f"{f['label']}: no such choice „{state}“")
            checked[name] = state
        else:
            v = str(value if value is not None else "")[:MAX_VALUE]
            if f["max_len"] and len(v) > f["max_len"]:
                raise FormError(f"{f['label']}: at most {f['max_len']} characters")
            if f["type"] == "choice" and f["options"] and v and v not in f["options"] and not f["combo"]:
                raise FormError(f"{f['label']}: no such choice „{v}“")
            checked[name] = v
    w = PdfWriter(clone_from=r)
    terms = {name: (obj, inh) for name, obj, inh in _terminals(w)}
    texts = {}
    for name, value in checked.items():
        obj, inh = terms[name]
        if known[name]["type"] in ("checkbox", "radio"):
            obj[NameObject("/V")] = NameObject("/" + value)
            for wd in _widgets(obj):
                ap = (wd.get("/AP") or {}).get("/N") or {}
                wd[NameObject("/AS")] = NameObject("/" + value if ("/" + value) in getattr(ap, "keys", lambda: [])() else "/Off")
        else:
            obj[NameObject("/V")] = TextStringObject(value)
            texts[name] = value
    # appearances for the text fields (pypdf draws them from /DA); viewers that draw their own are told to (NeedAppearances)
    if texts:
        for page in w.pages:
            if page.get("/Annots"):
                try:
                    w.update_page_form_field_values(page, {k: v for k, v in texts.items()}, auto_regenerate=False)
                except Exception:  # noqa: BLE001  no appearance drawn: NeedAppearances still shows the value
                    pass
    w.set_need_appearances_writer(True)
    w.add_metadata({**{k: v for k, v in (r.metadata or {}).items() if isinstance(v, str)}, "/Producer": "Docs – form filled in, a copy of the original"})
    out = io.BytesIO()
    w.write(out)
    PdfReader(io.BytesIO(out.getvalue()))  # it opens again
    return out.getvalue()
