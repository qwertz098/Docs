"""A readable PDF of an XML e-invoice: the working version of an XRechnung or other UBL/CII invoice kept as a pure XML
file (owner 2026-12-17, choice „Ja, als Arbeitsversion“ for „Ansichts-PDF für XRechnungen“).

An XML invoice has no pages: until now people saw it as the table of document.einvoice and downloaded or sent the XML.
Docs now lays the invoice out on A4 pages with a template of its own – seller, recipient, number, dates, references,
lines, taxes, totals, payment, the plausibility warnings – and keeps that PDF as the document's working version, so it
is viewed, downloaded and sent like every other document. No XSLT stylesheet and no Saxon (MPL-2.0, not in the licence
list): the values come from werkbank-einvoice, read in the sandbox like every file from outside (working.build).

Every page says that it was made by Docs from the XML data and that the XML file is what counts; the XML stays the
document's original, bit for bit. The labels follow the seller's country (German for DE/AT/CH/LI, French, Italian,
Spanish, Chinese, Japanese for theirs, else English); amounts and dates are written as the invoice gives them, with
the number format of that language. Latin script with the PDF standard font Helvetica (Windows-1252); Chinese and
Japanese text with the Noto font when it is installed (cjk.py), else such characters show as "?".
"""
from datetime import date

from . import reply
from .reply import MM, PAGE_H, PAGE_W

TEMPLATE = 1  # a higher number makes every e-invoice working version again (working.key_of)

LABELS: dict[str, dict[str, str]] = {
    "en": {"invoice": "Invoice", "credit_note": "Credit note", "banner": "View of an electronic invoice ({fmt}), made by Docs from its XML data. The XML file is the invoice that counts.",
           "number": "Number", "issue_date": "Date", "due_date": "Due", "buyer_reference": "Buyer reference", "order_reference": "Order",
           "recipient": "Invoice to", "vat_id": "VAT ID", "tax_number": "Tax number", "pos": "Pos.", "item": "Item", "qty": "Qty",
           "unit": "Unit", "unit_price": "Unit price", "rate": "VAT", "net": "Net", "tax_on": "VAT {rate} on {basis}", "total_net": "Total net",
           "total_tax": "VAT", "total_gross": "Total", "total_due": "Amount due", "payment": "Payment", "terms": "Terms",
           "checks": "Notes from the check", "page": "Page {n} of {total}", "machine": "machine-made by Docs from the XML file"},
    "de": {"invoice": "Rechnung", "credit_note": "Gutschrift", "banner": "Ansicht einer E-Rechnung ({fmt}), von Docs aus ihren XML-Daten erstellt. Maßgeblich ist die XML-Datei.",
           "number": "Nummer", "issue_date": "Datum", "due_date": "Fällig", "buyer_reference": "Käuferreferenz", "order_reference": "Bestellung",
           "recipient": "Rechnungsempfänger", "vat_id": "USt-IdNr.", "tax_number": "Steuernummer", "pos": "Pos.", "item": "Bezeichnung", "qty": "Menge",
           "unit": "Einheit", "unit_price": "Einzelpreis", "rate": "USt", "net": "Netto", "tax_on": "USt {rate} auf {basis}", "total_net": "Summe netto",
           "total_tax": "Umsatzsteuer", "total_gross": "Gesamt", "total_due": "Zahlbetrag", "payment": "Zahlung", "terms": "Bedingungen",
           "checks": "Hinweise der Prüfung", "page": "Seite {n} von {total}", "machine": "maschinell von Docs aus der XML-Datei erstellt"},
    "fr": {"invoice": "Facture", "credit_note": "Avoir", "banner": "Vue d’une facture électronique ({fmt}), créée par Docs à partir de ses données XML. Le fichier XML fait foi.",
           "number": "Numéro", "issue_date": "Date", "due_date": "Échéance", "buyer_reference": "Référence acheteur", "order_reference": "Commande",
           "recipient": "Facturé à", "vat_id": "N° TVA", "tax_number": "N° fiscal", "pos": "Pos.", "item": "Désignation", "qty": "Qté",
           "unit": "Unité", "unit_price": "Prix unitaire", "rate": "TVA", "net": "HT", "tax_on": "TVA {rate} sur {basis}", "total_net": "Total HT",
           "total_tax": "TVA", "total_gross": "Total TTC", "total_due": "Montant dû", "payment": "Paiement", "terms": "Conditions",
           "checks": "Remarques du contrôle", "page": "Page {n} sur {total}", "machine": "créé automatiquement par Docs à partir du fichier XML"},
    "it": {"invoice": "Fattura", "credit_note": "Nota di credito", "banner": "Vista di una fattura elettronica ({fmt}), creata da Docs dai suoi dati XML. Fa fede il file XML.",
           "number": "Numero", "issue_date": "Data", "due_date": "Scadenza", "buyer_reference": "Riferimento acquirente", "order_reference": "Ordine",
           "recipient": "Fatturato a", "vat_id": "P. IVA", "tax_number": "Codice fiscale", "pos": "Pos.", "item": "Descrizione", "qty": "Qtà",
           "unit": "Unità", "unit_price": "Prezzo unitario", "rate": "IVA", "net": "Imponibile", "tax_on": "IVA {rate} su {basis}", "total_net": "Totale imponibile",
           "total_tax": "IVA", "total_gross": "Totale", "total_due": "Importo dovuto", "payment": "Pagamento", "terms": "Condizioni",
           "checks": "Note del controllo", "page": "Pagina {n} di {total}", "machine": "creato automaticamente da Docs dal file XML"},
    "es": {"invoice": "Factura", "credit_note": "Abono", "banner": "Vista de una factura electrónica ({fmt}), creada por Docs a partir de sus datos XML. El archivo XML es el que vale.",
           "number": "Número", "issue_date": "Fecha", "due_date": "Vencimiento", "buyer_reference": "Referencia del comprador", "order_reference": "Pedido",
           "recipient": "Facturado a", "vat_id": "NIF-IVA", "tax_number": "NIF", "pos": "Pos.", "item": "Descripción", "qty": "Cant.",
           "unit": "Unidad", "unit_price": "Precio unitario", "rate": "IVA", "net": "Neto", "tax_on": "IVA {rate} sobre {basis}", "total_net": "Total neto",
           "total_tax": "IVA", "total_gross": "Total", "total_due": "Importe a pagar", "payment": "Pago", "terms": "Condiciones",
           "checks": "Observaciones de la comprobación", "page": "Página {n} de {total}", "machine": "creado automáticamente por Docs a partir del archivo XML"},
    "zh": {"invoice": "发票", "credit_note": "贷项通知单", "banner": "电子发票（{fmt}）的视图，由 Docs 根据其 XML 数据生成。以 XML 文件为准。",
           "number": "编号", "issue_date": "日期", "due_date": "到期日", "buyer_reference": "买方参考", "order_reference": "订单",
           "recipient": "收票方", "vat_id": "增值税号", "tax_number": "税号", "pos": "序号", "item": "项目", "qty": "数量",
           "unit": "单位", "unit_price": "单价", "rate": "税率", "net": "净额", "tax_on": "税 {rate}，基数 {basis}", "total_net": "净额合计",
           "total_tax": "税额", "total_gross": "总计", "total_due": "应付金额", "payment": "付款", "terms": "条件",
           "checks": "检查提示", "page": "第 {n} 页，共 {total} 页", "machine": "由 Docs 根据 XML 文件自动生成"},
    "ja": {"invoice": "請求書", "credit_note": "貸方票", "banner": "電子請求書（{fmt}）の表示。Docs が XML データから作成しました。XML ファイルが正本です。",
           "number": "番号", "issue_date": "日付", "due_date": "支払期日", "buyer_reference": "購入者参照", "order_reference": "注文",
           "recipient": "請求先", "vat_id": "VAT 番号", "tax_number": "税番号", "pos": "No.", "item": "品目", "qty": "数量",
           "unit": "単位", "unit_price": "単価", "rate": "税率", "net": "税抜", "tax_on": "税 {rate}（対象 {basis}）", "total_net": "税抜合計",
           "total_tax": "税額", "total_gross": "合計", "total_due": "支払額", "payment": "支払", "terms": "条件",
           "checks": "チェックの注意", "page": "{n} / {total} ページ", "machine": "Docs が XML ファイルから自動作成"},
}
COUNTRY_LANG = {"DE": "de", "AT": "de", "CH": "de", "LI": "de", "FR": "fr", "MC": "fr", "IT": "it", "SM": "it", "ES": "es",
                "CN": "zh", "JP": "ja"}
# UN/ECE Recommendation 20 codes most invoices use; any other code is shown as it is
UNITS = {"C62": {"de": "Stk", "en": "pc", "fr": "pce", "it": "pz", "es": "ud"}, "H87": {"de": "Stk", "en": "pc", "fr": "pce", "it": "pz", "es": "ud"},
         "EA": {"de": "Stk", "en": "ea"}, "HUR": {"de": "Std", "en": "h", "fr": "h", "it": "h", "es": "h"}, "DAY": {"de": "Tag", "en": "day", "fr": "jour", "it": "giorno", "es": "día"},
         "MON": {"de": "Monat", "en": "month", "fr": "mois", "it": "mese", "es": "mes"}, "ANN": {"de": "Jahr", "en": "year", "fr": "an", "it": "anno", "es": "año"},
         "KGM": {"": "kg"}, "GRM": {"": "g"}, "TNE": {"": "t"}, "MTR": {"": "m"}, "KMT": {"": "km"}, "MTK": {"": "m²"}, "MTQ": {"": "m³"},
         "LTR": {"": "l"}, "KWH": {"": "kWh"}, "SET": {"de": "Satz", "en": "set"}, "LS": {"de": "pauschal", "en": "lump sum", "fr": "forfait", "it": "forfait", "es": "global"},
         "P1": {"": "%"}, "MIN": {"": "min"}, "XPP": {"de": "Pck", "en": "pkg"}}
FORMATS = {"cii": "UN/CEFACT CII", "ubl": "UBL"}


def language_of(r: dict) -> str:
    country = ((r.get("seller") or {}).get("country") or "").strip().upper()
    return COUNTRY_LANG.get(country, "en")


def _num(v, lang: str, digits: int = 2) -> str:
    if not isinstance(v, (int, float)):
        return ""
    s = f"{v:,.{digits}f}"
    if lang in ("de", "it", "es"):
        return s.replace(",", "\0").replace(".", ",").replace("\0", ".")
    if lang == "fr":
        return s.replace(",", "\u202f").replace(".", ",")
    return s


def _qty(v, lang: str) -> str:
    if not isinstance(v, (int, float)):
        return ""
    digits = 0 if float(v).is_integer() else min(4, len(f"{v:g}".split(".")[-1]))
    return _num(v, lang, digits)


def _rate(v, lang: str) -> str:
    return f"{_qty(v, lang)} %" if isinstance(v, (int, float)) else ""


def _date(v, lang: str) -> str:
    try:
        return reply.fmt_date(date.fromisoformat(str(v)), lang) if v else ""
    except ValueError:
        return str(v)


def _unit(code, lang: str) -> str:
    names = UNITS.get(str(code or "").upper())
    if not names:
        return str(code or "")
    return names.get(lang) or names.get("") or names.get("en") or str(code)


def _texts(r: dict, lang: str, warnings: list[str]) -> str:
    """Every text the PDF shows (to pick the font)."""
    seller, buyer = r.get("seller") or {}, r.get("buyer") or {}
    parts = [*LABELS[lang].values(), *(str(v) for v in seller.values() if v), *(str(v) for v in buyer.values() if v),
             *(str(r.get(k) or "") for k in ("number", "payment_terms", "buyer_reference", "order_reference", "currency")), *warnings]
    for ln in r.get("lines") or []:
        parts += [str(ln.get(k) or "") for k in ("text", "description", "seller_item_id", "unit")]
    return " ".join(parts) + " ·–"


def render(r: dict, warnings: list[str] | None = None, lang: str | None = None) -> bytes:
    """The invoice `r` (werkbank-einvoice's dict) as an A4 PDF; `warnings`: the plausibility warnings in `lang`."""
    from . import cjk
    lang = lang if lang in LABELS else language_of(r)
    L = LABELS[lang]
    warnings = warnings or []
    font = None
    text_all = _texts(r, lang, warnings)
    try:
        text_all.encode("cp1252")
    except UnicodeEncodeError:
        _, path = cjk.font_for(text_all, lang if lang in ("zh", "ja") else None, False)
        if path is not None:
            font = cjk.embed(path, text_all)

    def width(t: str, size: float, bold: bool = False) -> float:
        return font.width(t, size) if font is not None else reply.text_width(t, size, bold)

    def wrap(t: str, size: float, w: float, bold: bool = False) -> list[str]:
        return reply.wrap(t, size, w, bold, width)

    pages: list[list[bytes]] = [[]]

    def put(x: float, y: float, t: str, size: float, bold: bool = False, grey: bool = False) -> None:
        if not t:
            return
        colour = b"0.4 g " if grey else b"0 g "
        if font is not None:
            pages[-1].append(colour + b"BT /F3 %.1f Tf %.2f %.2f Td " % (size, x, y) + font.encode(t) + b" Tj ET")
        else:
            pages[-1].append(colour + b"BT /F%d %.1f Tf %.2f %.2f Td (" % (1 if bold else 2, size, x, y) + reply._esc(t) + b") Tj ET")

    def right_text(x: float, y: float, t: str, size: float, bold: bool = False) -> None:
        put(x - width(t, size, bold), y, t, size, bold)

    def rule(x1: float, x2: float, y: float, w: float = 0.5) -> None:
        pages[-1].append(b"0.6 G %.2f w %.2f %.2f m %.2f %.2f l S" % (w, x1, y, x2, y))

    left, right = 20 * MM, PAGE_W - 20 * MM
    top, bottom = PAGE_H - 15 * MM, 22 * MM

    def banner() -> float:
        """The note on every page that this is Docs' view, not the invoice; returns the y below it."""
        text = L["banner"].format(fmt=FORMATS.get(str(r.get("format") or ""), str(r.get("format") or "XML").upper()))
        lines = wrap(text, 8, right - left - 8 * MM)
        h = 11 * len(lines) + 6
        pages[-1].append(b"0.93 g %.2f %.2f %.2f %.2f re f" % (left, top - h, right - left, h))
        y = top - 11
        for ln in lines:
            put(left + 4 * MM, y, ln, 8)
            y -= 11
        return top - h - 8 * MM

    y = banner()
    credit = _kind(r) == "credit_note"

    # seller (top left) and the title with number and dates (top right)
    seller, buyer = r.get("seller") or {}, r.get("buyer") or {}
    sy = y
    put(left, sy, str(seller.get("name") or ""), 12, True)
    sy -= 15
    for ln in _address(seller):
        put(left, sy, ln, 9)
        sy -= 11.5
    for key in ("vat_id", "tax_number"):
        if seller.get(key):
            put(left, sy, f"{L[key]} {seller[key]}", 9)
            sy -= 11.5
    if seller.get("email"):
        put(left, sy, str(seller["email"]), 9)
        sy -= 11.5
    title = L["credit_note" if credit else "invoice"]
    right_text(right, y - 4, title, 18, True)
    my = y - 26
    label_x = right - 75 * MM
    for key, value in (("number", r.get("number")), ("issue_date", _date(r.get("issue_date"), lang)),
                       ("due_date", _date(r.get("due_date"), lang)), ("buyer_reference", r.get("buyer_reference")),
                       ("order_reference", r.get("order_reference"))):
        if value:
            put(label_x, my, L[key], 9)
            right_text(right, my, str(value)[:60], 9, key == "number")
            my -= 12.5
    y = min(sy, my) - 8 * MM

    # recipient
    put(left, y, L["recipient"], 8)
    y -= 13
    if buyer.get("name"):
        put(left, y, str(buyer["name"]), 10, True)
        y -= 12.5
    for ln in _address(buyer):
        put(left, y, ln, 9)
        y -= 11.5
    if buyer.get("vat_id"):
        put(left, y, f"{L['vat_id']} {buyer['vat_id']}", 9)
        y -= 11.5
    y -= 8 * MM

    # the lines
    cur = str(r.get("currency") or "")
    cols = {"pos": left, "item": left + 12 * MM, "qty": right - 78 * MM, "unit": right - 76 * MM, "unit_price": right - 38 * MM,
            "rate": right - 24 * MM, "net": right}
    item_w = cols["qty"] - cols["item"] - 16 * MM

    def head() -> None:
        nonlocal y
        put(cols["pos"], y, L["pos"], 8, True)
        put(cols["item"], y, L["item"], 8, True)
        right_text(cols["qty"], y, L["qty"], 8, True)
        put(cols["unit"], y, L["unit"], 8, True)
        right_text(cols["unit_price"], y, L["unit_price"], 8, True)
        right_text(cols["rate"], y, L["rate"], 8, True)
        right_text(cols["net"], y, f"{L['net']} {cur}".strip(), 8, True)
        y -= 5
        rule(left, right, y, 0.8)
        y -= 12

    def new_page() -> None:
        nonlocal y
        pages.append([])
        y = banner()

    def room(h: float, with_head: bool = False) -> None:
        if y - h < bottom:
            new_page()
            if with_head:
                head()

    head()
    for ln in r.get("lines") or []:
        text = wrap(str(ln.get("text") or ""), 9, item_w, True) or [""]
        small = []
        if ln.get("seller_item_id"):
            small.append(str(ln["seller_item_id"]))
        if ln.get("description") and ln.get("description") != ln.get("text"):
            small += wrap(str(ln["description"]), 8, item_w)
        room(12.5 * len(text) + 10.5 * len(small) + 6, True)
        put(cols["pos"], y, str(ln.get("pos") or ""), 9)
        right_text(cols["qty"], y, _qty(ln.get("qty"), lang), 9)
        put(cols["unit"], y, _unit(ln.get("unit"), lang), 9)
        right_text(cols["unit_price"], y, _num(ln.get("unit_price"), lang), 9)
        right_text(cols["rate"], y, _rate(ln.get("tax_rate"), lang), 9)
        right_text(cols["net"], y, _num(ln.get("net"), lang), 9)
        for t in text:
            put(cols["item"], y, t, 9, True)
            y -= 12.5
        for t in small:
            put(cols["item"], y, t, 8, grey=True)
            y -= 10.5
        rule(left, right, y + 5, 0.3)
        y -= 8
    y -= 4

    # taxes and totals, right
    totals = r.get("totals") or {}
    rows: list[tuple[str, str, bool]] = [(L["total_net"], _num(totals.get("net"), lang), False)]
    for g in r.get("tax_groups") or []:
        rows.append((L["tax_on"].format(rate=_rate(g.get("rate"), lang), basis=_num(g.get("basis"), lang)), _num(g.get("tax"), lang), False))
    if not r.get("tax_groups"):
        rows.append((L["total_tax"], _num(totals.get("tax"), lang), False))
    rows.append((f"{L['total_gross']} {cur}".strip(), _num(totals.get("gross"), lang), True))
    if isinstance(totals.get("due"), (int, float)) and totals.get("due") != totals.get("gross"):
        rows.append((f"{L['total_due']} {cur}".strip(), _num(totals.get("due"), lang), True))
    room(14 * len(rows) + 10)
    for i, (label, value, bold) in enumerate(rows):
        if bold and (i == 0 or not rows[i - 1][2]):
            rule(right - 85 * MM, right, y + 10, 0.8)
        put(right - 85 * MM, y, label, 9.5, bold)
        right_text(right, y, value, 9.5, bold)
        y -= 14
    y -= 6 * MM

    # payment
    pay = [x for x in (r.get("payment_terms") and f"{L['terms']}: {r['payment_terms']}",
                       seller.get("iban") and f"IBAN {_iban(str(seller['iban']))}", seller.get("bic") and f"BIC {seller['bic']}") if x]
    if pay:
        room(13 + 11.5 * len(pay))
        put(left, y, L["payment"], 9, True)
        y -= 13
        for p in pay:
            for t in wrap(str(p), 9, right - left):
                room(11.5)
                put(left, y, t, 9)
                y -= 11.5
        y -= 5 * MM

    # the check's warnings
    if warnings:
        room(13 + 11.5 * len(warnings))
        put(left, y, L["checks"], 9, True)
        y -= 13
        for w in warnings:
            for i, t in enumerate(wrap(w, 9, right - left - 4 * MM)):
                room(11.5)
                put(left + (4 * MM if i else 0), y, ("– " if i == 0 else "") + t, 9)
                y -= 11.5

    # every page: what it is, and its number
    n_pages = len(pages)
    for i, cur_page in enumerate(pages, 1):
        pages_footer = L["page"].format(n=i, total=n_pages)
        cur_page.append(b"0.6 G 0.3 w %.2f %.2f m %.2f %.2f l S" % (left, bottom - 8, right, bottom - 8))
        if font is not None:
            cur_page.append(b"0.4 g BT /F3 7.5 Tf %.2f %.2f Td " % (left, bottom - 18) + font.encode(L["machine"]) + b" Tj ET")
            cur_page.append(b"0.4 g BT /F3 7.5 Tf %.2f %.2f Td " % (right - width(pages_footer, 7.5), bottom - 18) + font.encode(pages_footer) + b" Tj ET")
        else:
            cur_page.append(b"0.4 g BT /F2 7.5 Tf %.2f %.2f Td (" % (left, bottom - 18) + reply._esc(L["machine"]) + b") Tj ET")
            cur_page.append(b"0.4 g BT /F2 7.5 Tf %.2f %.2f Td (" % (right - width(pages_footer, 7.5), bottom - 18) + reply._esc(pages_footer) + b") Tj ET")
    streams = [b"\n".join(ops) for ops in pages]
    if font is not None:
        raw = cjk.pdf(streams, font)
    else:
        from .paper import _pdf
        raw = _pdf(streams)
    return _with_info(raw, f"{title} {r.get('number') or ''}".strip())


def _with_info(raw: bytes, title: str) -> bytes:
    """The PDF's document information: what it is and that a machine made it (like every working version)."""
    import io

    from pypdf import PdfReader, PdfWriter
    w = PdfWriter(clone_from=PdfReader(io.BytesIO(raw)))
    w.add_metadata({"/Title": title, "/Producer": "Docs", "/Creator": "Docs – working version: a readable view of an XML e-invoice, "
                    "laid out from its data; machine-made, the XML file is the original and the invoice that counts"})
    out = io.BytesIO()
    w.write(out)
    return out.getvalue()


def _kind(r: dict) -> str:
    from .einvoice_docs import kind_of
    return kind_of(r.get("type_code"))


def _address(p: dict) -> list[str]:
    city = " ".join(str(x) for x in (p.get("zip"), p.get("city")) if x)
    return [str(x) for x in (p.get("street"), city, p.get("country")) if x]


def _iban(v: str) -> str:
    v = v.replace(" ", "")
    return " ".join(v[i:i + 4] for i in range(0, len(v), 4))
