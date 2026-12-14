"""Objects: a property, a vehicle … that bundles its documents by a tag and keeps its costs roughly (Kristian
2026-12-12: „Mach Objekte draus. Autos wäre z.B. auch ein Thema“; „Nur einfach Sachen bündeln und grob die Kosten
führen.“). Deliberately simple: no renting, no tenants, no bookkeeping; programs that do more (an ERP, a landlord
app) read objects, their documents and the recognised costs through the API and MCP.

- An object has a kind (property, vehicle, or one an administrator adds), a name, an address (property) or a plate
  (vehicle), an optional reference size (living area in m² for a property; a vehicle's odometer readings come from
  its workshop bills) and its own tag, created with it (an existing label of that name is taken over). It lives in a
  space: who may read or write the space (groups included) may read or write the object.
- Every document of that space that carries the tag belongs to the object. From each of them Docs reads the amount,
  the period (an accounting period on the letter, else the document date), the cost category and, for vehicles, the
  odometer reading – as a proposal a person confirms, corrects or marks as "not a cost". What a person decided is
  never deleted by Docs: when the document leaves the object, its cost is set aside (detached) and comes back with
  the tag; only a proposal nobody decided on goes.
- The cost category is suggested by the words of the category (preset per kind), and learned per space from the
  confirmed costs like tags are (masterdata.pool, `costs`); visible and correctable in Settings › Learned
  (`cost:<kind>:<category>`). Learned words never cross spaces.
- Costs per year and category: a cost whose period spans several years is split by days; per m² (living area) and
  per 100 km (odometer readings of the year) where the reference is known. CSV export of the table or of every cost.
"""
import csv
import io
import re
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, select
from sqlalchemy.orm import Mapped, mapped_column

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command
from .db import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


# Kinds that come with Docs. A category: key (stable, the UI translates the built-in ones), English name (fallback),
# words it is recognised by (any of them; words of 5 letters and more also inside longer words: "Stromrechnung").
KINDS: dict[str, dict] = {
    "property": {"name": "Property", "reference": "area", "categories": [
        ("electricity", "Electricity", "strom stromrechnung kwh stromverbrauch electricity"),
        ("gas", "Gas", "erdgas gasverbrauch gasrechnung gaslieferung"),
        ("water", "Water / sewage", "wasser abwasser trinkwasser schmutzwasser niederschlagswasser wasserzähler water sewage"),
        ("heating", "Heating", "heizung heizkosten heizöl heizoel fernwärme fernwaerme pellets wärmepumpe heating"),
        ("waste", "Waste", "müll muell abfall müllabfuhr restmüll biotonne abfallgebühr abfallgebuehr waste"),
        ("street_cleaning", "Street cleaning", "straßenreinigung strassenreinigung winterdienst"),
        ("property_tax", "Property tax", "grundsteuer grundbesitzabgaben grundabgaben"),
        ("insurance", "Insurance", "versicherung wohngebäudeversicherung wohngebaeudeversicherung hausratversicherung insurance"),
        ("repair", "Repair / maintenance", "reparatur wartung handwerker instandhaltung schornsteinfeger repair maintenance"),
    ]},
    "vehicle": {"name": "Vehicle", "reference": "odometer", "categories": [
        ("fuel", "Fuel / charging", "tankstelle kraftstoff diesel benzin super ladestrom ladevorgang ladesäule ladesaeule fuel charging"),
        ("insurance", "Insurance", "versicherung kfz-versicherung haftpflicht teilkasko vollkasko insurance"),
        ("vehicle_tax", "Vehicle tax", "kraftfahrzeugsteuer kfz-steuer hauptzollamt"),
        ("workshop", "Workshop / maintenance", "werkstatt inspektion ölwechsel oelwechsel reparatur wartung workshop"),
        ("inspection", "MOT / inspection", "hauptuntersuchung tüv tuev dekra abgasuntersuchung"),
        ("tyres", "Tyres", "reifen reifenwechsel winterreifen sommerreifen tyres tires"),
        ("parking", "Parking / tolls", "parken parkhaus parkgebühr parkgebuehr parkschein maut vignette toll parking"),
        ("financing", "Financing / leasing", "leasing leasingrate finanzierung darlehen kreditrate"),
    ]},
}
STATES = ("proposed", "confirmed", "ignored")

# The CSV export in the reader's language (sixth review, 8). Words the app has too are the app's own (src/locales:
# obCategory, obTotal, obCat_<key> …; tests/test_review6.py keeps them equal); built-in categories by their key, the
# ones an administrator added as written.
CSV_WORDS: dict[str, dict[str, str]] = {
    "category": {"en": "Cost category", "de": "Kostenart", "fr": "Catégorie de coût", "es": "Categoría de coste", "it": "Categoria di costo", "zh": "费用类别", "ja": "費用区分"},
    "total": {"en": "Total", "de": "Summe", "fr": "Total", "es": "Total", "it": "Totale", "zh": "合计", "ja": "合計"},
    "per_m2": {"en": "per m²", "de": "je m²", "fr": "par m²", "es": "por m²", "it": "per m²", "zh": "每平方米", "ja": "m² あたり"},
    "per_100km": {"en": "per 100 km", "de": "je 100 km", "fr": "aux 100 km", "es": "por 100 km", "it": "per 100 km", "zh": "每 100 公里", "ja": "100 km あたり"},
    "km": {"en": "Kilometres driven", "de": "Gefahrene Kilometer", "fr": "Kilomètres parcourus", "es": "Kilómetros recorridos", "it": "Chilometri percorsi", "zh": "行驶公里数", "ja": "走行距離（km）"},
    "title": {"en": "Title", "de": "Titel", "fr": "Titre", "es": "Título", "it": "Titolo", "zh": "标题", "ja": "タイトル"},
    "period_from": {"en": "Period from", "de": "Zeitraum von", "fr": "Période du", "es": "Periodo desde", "it": "Periodo dal", "zh": "期间开始", "ja": "期間（開始）"},
    "period_to": {"en": "Period to", "de": "Zeitraum bis", "fr": "Période au", "es": "Periodo hasta", "it": "Periodo al", "zh": "期间结束", "ja": "期間（終了）"},
    "amount": {"en": "Amount", "de": "Betrag", "fr": "Montant", "es": "Importe", "it": "Importo", "zh": "金额", "ja": "金額"},
    "odometer": {"en": "Odometer (km)", "de": "Kilometerstand", "fr": "Kilométrage", "es": "Kilometraje", "it": "Chilometraggio", "zh": "里程表读数（km）", "ja": "走行距離計（km）"},
    "proposed": {"en": "to confirm", "de": "zu bestätigen", "fr": "à confirmer", "es": "por confirmar", "it": "da confermare", "zh": "待确认", "ja": "確認待ち"},
    "confirmed": {"en": "confirmed", "de": "bestätigt", "fr": "confirmé", "es": "confirmado", "it": "confermato", "zh": "已确认", "ja": "確認済み"},
    "ignored": {"en": "not a cost", "de": "keine Kosten", "fr": "pas un coût", "es": "no es un coste", "it": "non è un costo", "zh": "不是费用", "ja": "費用ではない"},
    "document_id": {"en": "Document ID", "de": "Dokument-ID", "fr": "ID du document", "es": "ID del documento", "it": "ID documento", "zh": "文档 ID", "ja": "文書 ID"},
    "currency": {"en": "Currency", "de": "Währung", "fr": "Devise", "es": "Moneda", "it": "Valuta", "zh": "货币", "ja": "通貨"},
    "state": {"en": "State", "de": "Status", "fr": "État", "es": "Estado", "it": "Stato", "zh": "状态", "ja": "状態"},
    "file_table": {"en": "table", "de": "Tabelle", "fr": "tableau", "es": "tabla", "it": "tabella", "zh": "表格", "ja": "表"},
    "file_costs": {"en": "costs", "de": "Kosten", "fr": "coûts", "es": "costes", "it": "costi", "zh": "费用", "ja": "費用"},
}
CATEGORY_NAMES: dict[str, dict[str, str]] = {
    "electricity": {"en": "Electricity", "de": "Strom", "fr": "Électricité", "es": "Electricidad", "it": "Elettricità", "zh": "电费", "ja": "電気"},
    "gas": {"en": "Gas", "de": "Gas", "fr": "Gaz", "es": "Gas", "it": "Gas", "zh": "燃气", "ja": "ガス"},
    "water": {"en": "Water / sewage", "de": "Wasser/Abwasser", "fr": "Eau / assainissement", "es": "Agua / alcantarillado", "it": "Acqua / fognatura", "zh": "水费 / 污水", "ja": "上下水道"},
    "heating": {"en": "Heating", "de": "Heizung", "fr": "Chauffage", "es": "Calefacción", "it": "Riscaldamento", "zh": "供暖", "ja": "暖房"},
    "waste": {"en": "Waste", "de": "Müll", "fr": "Ordures ménagères", "es": "Basuras", "it": "Rifiuti", "zh": "垃圾费", "ja": "ごみ"},
    "street_cleaning": {"en": "Street cleaning", "de": "Straßenreinigung", "fr": "Nettoyage des rues", "es": "Limpieza viaria", "it": "Pulizia strade", "zh": "街道清扫", "ja": "道路清掃"},
    "property_tax": {"en": "Property tax", "de": "Grundsteuer", "fr": "Taxe foncière", "es": "IBI (impuesto sobre bienes inmuebles)", "it": "IMU (imposta sugli immobili)", "zh": "房产税", "ja": "固定資産税"},
    "insurance": {"en": "Insurance", "de": "Versicherung", "fr": "Assurance", "es": "Seguro", "it": "Assicurazione", "zh": "保险", "ja": "保険"},
    "repair": {"en": "Repair / maintenance", "de": "Reparatur/Wartung", "fr": "Réparation / entretien", "es": "Reparación / mantenimiento", "it": "Riparazione / manutenzione", "zh": "维修 / 保养", "ja": "修理・メンテナンス"},
    "fuel": {"en": "Fuel / charging", "de": "Kraftstoff/Laden", "fr": "Carburant / recharge", "es": "Combustible / carga", "it": "Carburante / ricarica", "zh": "燃油 / 充电", "ja": "燃料・充電"},
    "vehicle_tax": {"en": "Vehicle tax", "de": "Kfz-Steuer", "fr": "Taxe sur les véhicules", "es": "Impuesto de circulación", "it": "Bollo auto", "zh": "车船税", "ja": "自動車税"},
    "workshop": {"en": "Workshop / maintenance", "de": "Werkstatt/Wartung", "fr": "Garage / entretien", "es": "Taller / mantenimiento", "it": "Officina / manutenzione", "zh": "修理厂 / 保养", "ja": "整備工場・メンテナンス"},
    "inspection": {"en": "MOT / inspection", "de": "TÜV/HU", "fr": "Contrôle technique", "es": "ITV", "it": "Revisione", "zh": "年检", "ja": "車検"},
    "tyres": {"en": "Tyres", "de": "Reifen", "fr": "Pneus", "es": "Neumáticos", "it": "Pneumatici", "zh": "轮胎", "ja": "タイヤ"},
    "parking": {"en": "Parking / tolls", "de": "Parken/Maut", "fr": "Stationnement / péages", "es": "Aparcamiento / peajes", "it": "Parcheggio / pedaggi", "zh": "停车 / 通行费", "ja": "駐車場・通行料"},
    "financing": {"en": "Financing / leasing", "de": "Finanzierung/Leasing", "fr": "Financement / leasing", "es": "Financiación / leasing", "it": "Finanziamento / leasing", "zh": "贷款 / 租赁", "ja": "ローン・リース"},
}
REFERENCES = ("area", "odometer")
GROUP = {"en": "Objects", "de": "Objekte", "fr": "Objets", "es": "Objetos", "it": "Oggetti", "zh": "对象", "ja": "オブジェクト"}


class ObjectKind(Base):
    __tablename__ = "object_kind"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    reference: Mapped[str | None] = mapped_column(String(10))  # area | odometer | None: what costs are related to
    categories: Mapped[list] = mapped_column(JSON, default=list)  # [{"key", "name", "match", "builtin"}]
    builtin: Mapped[bool | None] = mapped_column(Boolean)


class Obj(Base):
    __tablename__ = "docs_object"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    space_id: Mapped[str] = mapped_column(ForeignKey("space.id", ondelete="RESTRICT"), index=True)
    kind_id: Mapped[str] = mapped_column(ForeignKey("object_kind.id", ondelete="RESTRICT"))
    name: Mapped[str] = mapped_column(String(120))
    address: Mapped[str | None] = mapped_column(String(300))  # property
    plate: Mapped[str | None] = mapped_column(String(20))  # vehicle
    area: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))  # living area in m² (property)
    tag_id: Mapped[str | None] = mapped_column(ForeignKey("tag.id", ondelete="SET NULL"))
    note: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class ObjectCost(Base):
    """What Docs read from one document of an object: a proposal until a person confirms it (or marks it as no cost)."""
    __tablename__ = "object_cost"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    object_id: Mapped[str] = mapped_column(ForeignKey("docs_object.id", ondelete="CASCADE"), index=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), index=True)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    currency: Mapped[str | None] = mapped_column(String(3))
    period_from: Mapped[date | None] = mapped_column(Date)
    period_to: Mapped[date | None] = mapped_column(Date)
    category: Mapped[str | None] = mapped_column(String(40))
    odometer: Mapped[int | None] = mapped_column(Integer)
    state: Mapped[str] = mapped_column(String(10), default="proposed")  # proposed | confirmed | ignored
    suggested: Mapped[dict | None] = mapped_column(JSON)  # what Docs read: category with why (rule | name | learned, words), period, …
    decided_by: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    # Set while the document does not belong to the object (tag taken off, moved to another space): a person's decision
    # (confirmed, ignored) is kept but neither counted nor shown, and comes back unchanged with the tag (sixth review, 6).
    detached_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (UniqueConstraint("object_id", "document_id", name="uq_object_cost"),)


def seed(session) -> None:
    """The built-in kinds on first start; categories added later to a built-in kind stay."""
    for code, k in KINDS.items():
        row = session.scalars(select(ObjectKind).where(ObjectKind.code == code)).first()
        cats = [{"key": key, "name": name, "match": words, "builtin": True} for key, name, words in k["categories"]]
        if row is None:
            session.add(ObjectKind(code=code, name=k["name"], reference=k["reference"], categories=cats, builtin=True))
        else:
            have = {c.get("key") for c in row.categories or []}
            missing = [c for c in cats if c["key"] not in have]
            if missing:
                row.categories = [*cats, *[c for c in row.categories or [] if not c.get("builtin")]]
    session.commit()


# --- reading a document -------------------------------------------------------------------------------------------

_D = r"(\d{1,2})\.(\d{1,2})\.(\d{2,4})|(\d{4})-(\d{2})-(\d{2})"
_RANGE = r"(?P<a>" + _D + r")\s*+(?:-|–|—|bis|to|until)\s*+(?P<b>" + _D + r")"
# The accounting period is named ("Abrechnungszeitraum", "Leistungszeitraum", "billing period"); a bare "vom … bis …" is
# taken only when no named one is on the letter, and never when it is a payment window ("zahlbar vom … bis …").
# Blanks are possessive (`\s*+`) here: a label followed by a long blank run is one pass (regex sweep, fable review 6b)
_PERIOD = re.compile(r"(?:zeitraum|periode|period)\s*+:?\s*+(?:vom|from)?\s*+" + _RANGE, re.I)
_BARE = re.compile(r"(?:vom|from)\s*+:?\s*+" + _RANGE, re.I)
_PAYMENT = re.compile(r"(?:zahlbar|zahlung|fällig|faellig|überweis|ueberweis|abbuchung|payable|payment|due)\W*(?:\w+\W+){0,2}$", re.I)
# A year only when the words say it is the one the letter is about: not "Vorjahr 2023", "Baujahr 2019", "seit dem Jahr 2020".
# "f\S{1,3}r": für, fuer, for, and "fur" or a mangled umlaut from OCR or a text layer.
_YEAR = re.compile(r"(?<![a-zäöüß])(?:kalenderjahr|abrechnungsjahr|veranlagungsjahr|beitragsjahr|erhebungsjahr|jahresabrechnung|"
                   r"f\S{1,3}r\s+das\s+jahr|for\s+the\s+year|(?:abrechnung|statement)\s+f\S{1,3}r)\s*+:?\s*+(20\d{2})\b", re.I)
_ODO = re.compile(r"(?:kilometerstand|km-stand|km\s*+-?\s*+stand|laufleistung|tachostand|odometer|mileage)[^\d\n]{0,20}"
                  r"(\d{1,3}(?:[.\s']\d{3})+|\d{1,7})", re.I)


def _date(text: str) -> date | None:
    hit = re.fullmatch(_D, text.strip())
    if not hit:
        return None
    try:
        if hit.group(1):
            y = int(hit.group(3))
            return date(y + 2000 if y < 100 else y, int(hit.group(2)), int(hit.group(1)))
        return date(int(hit.group(4)), int(hit.group(5)), int(hit.group(6)))
    except ValueError:
        return None


def read_period(text: str) -> tuple[date, date] | None:
    """An accounting period written on a letter ("Abrechnungszeitraum 01.01.2025 – 31.12.2025", "für das Jahr 2025"):
    a named period first, then a bare "vom … bis …" that is no payment window, then a year (fifth review, 8)."""
    text = text or ""
    bare = [h for h in _BARE.finditer(text) if not _PAYMENT.search(text[max(0, h.start() - 40):h.start()])]
    for hit in [*_PERIOD.finditer(text), *bare]:
        a, b = _date(hit.group("a")), _date(hit.group("b"))
        if a and b and a <= b and (b - a).days <= 3 * 366:
            return a, b
    year = _YEAR.search(text)
    if year:
        y = int(year.group(1))
        return date(y, 1, 1), date(y, 12, 31)
    return None


def read_odometer(text: str) -> int | None:
    hit = _ODO.search(text or "")
    if not hit:
        return None
    n = int(re.sub(r"\D", "", hit.group(1)))
    return n if 0 < n < 5_000_000 else None


def _cats(kind: ObjectKind | None) -> list[dict]:
    return [c for c in (kind.categories if kind else None) or [] if c.get("key")]


def kind_of(session, obj: Obj) -> ObjectKind:
    k = session.get(ObjectKind, obj.kind_id)
    if k is None:  # the foreign key keeps it; only a broken database gets here
        raise CommandError("Object kind not found.", 404, code="not_found")
    return k


def _hit(term: str, folded: str, words: set[str]) -> bool:
    return term in words or (len(term) >= 5 and term in folded)


def suggest_category(text: str, kind: ObjectKind, learned: dict[str, list[str]]) -> dict | None:
    """{key, by: learned | rule | name, words} for the category that fits the text best, or None. Learned words count
    most (what people of this space confirmed before), then the category's words, then its name."""
    from .suggest import _fold, words as words_of
    folded = _fold(text or "")
    ws = words_of(text or "")
    best: tuple[int, dict] | None = None
    for c in _cats(kind):
        key = c["key"]
        lw = learned.get(key) or []
        hit = sorted(ws & set(lw))
        if len(lw) >= 3 and len(hit) >= max(3, len(lw) // 3):
            cand = (100 + len(hit), {"key": key, "by": "learned", "words": hit[:12]})
        else:
            terms = [t for t in _fold(c.get("match") or "").split() if t]
            found = [t for t in terms if _hit(t, folded, ws)]
            if found:
                cand = (50 + len(found), {"key": key, "by": "rule", "words": found[:12]})
            elif len(name := _fold(c.get("name") or "")) >= 3 and re.search(r"(?<![a-zäöüß0-9])" + re.escape(name) + r"(?![a-zäöüß0-9])", folded):
                cand = (40, {"key": key, "by": "name", "words": []})
            else:
                continue
        if best is None or cand[0] > best[0]:
            best = cand
    return best[1] if best else None


def learned_words(session, space_id: str | None, learn, keep, live=None) -> dict[str, dict[str, list[str]]]:
    """For masterdata.pool: kind code → category → words learned from the confirmed costs of the space's objects.
    `learn(doc_ids)` picks the distinctive words, `keep(key, doc_ids)` leaves out documents an entry was told to forget;
    `live`: the documents the pool read (trashed ones and those beyond its limit teach nothing, as for tags). A document
    counts once per category, also when it belongs to two objects of the kind (fifth review, 5)."""
    if space_id is None:
        return {}
    rows = session.execute(select(ObjectKind.code, ObjectCost.category, ObjectCost.document_id)
                           .join(Obj, Obj.id == ObjectCost.object_id).join(ObjectKind, ObjectKind.id == Obj.kind_id)
                           .join(m.Document, m.Document.id == ObjectCost.document_id)
                           .where(Obj.space_id == space_id, ObjectCost.state == "confirmed", ObjectCost.category.is_not(None),
                                  ObjectCost.detached_at.is_(None), m.Document.deleted_at.is_(None))).all()
    groups: dict[tuple[str, str], set[str]] = {}
    for code, cat, doc in rows:
        if live is None or doc in live:
            groups.setdefault((code, cat), set()).add(doc)
    out: dict[str, dict[str, list[str]]] = {}
    for (code, cat), docs in groups.items():
        w = keep(f"cost:{code}:{cat}", sorted(docs))
        if w:
            out.setdefault(code, {})[cat] = w
    return out


def _learned_for(session, obj: Obj, kind: ObjectKind) -> dict[str, list[str]]:
    from .masterdata import pool
    return (pool(session, obj.space_id).get("costs") or {}).get(kind.code) or {}


def _amount(d: m.Document) -> tuple[Decimal | None, str | None]:
    """The document's amount, else the suggested one (not yet taken over on the stack); None for what is no amount."""
    from .money import amount_or_none
    sug = d.suggestions or {}
    cur = sug["currency"].get("value") if isinstance(sug.get("currency"), dict) else None
    if d.amount is not None:
        return amount_or_none(d.amount), d.currency or cur
    v = sug["amount"].get("value") if isinstance(sug.get("amount"), dict) else None
    return amount_or_none(v), (cur or d.currency)


def _type_of(d: m.Document) -> str | None:
    """"reminder" or "credit_note" when the document is one (its type, else the suggested type), else None."""
    from .suggest import HEADING_TYPES, builtin_type
    if d.doc_type is not None:
        kind = builtin_type(d.doc_type.code, d.doc_type.name)
    else:
        sug = (d.suggestions or {}).get("doc_type")
        kind = builtin_type(sug.get("value")) if isinstance(sug, dict) else None
    return kind if kind in HEADING_TYPES else None


def _cost_amount(d: m.Document) -> tuple[Decimal | None, str | None]:
    """The amount a cost proposal takes from its document (owner 2026-12-12, „Belegaeten ok“): a credit note's as a
    negative cost – money back lowers the costs; a payment reminder's none – it repeats an invoice that is a cost already,
    so its amount would count twice (a person enters a reminder fee if it is one)."""
    amount, currency = _amount(d)
    kind = _type_of(d)
    if amount is not None and kind == "credit_note":
        amount = -abs(amount)
    elif kind == "reminder":
        amount = None
    return amount, currency


def retyped(session, d: m.Document) -> None:
    """After a document's type or amount changed (document.update): its cost proposals nobody decided on take the amount
    again (a type set to credit note turns it negative). What a person confirmed or set aside stays as it is."""
    amount, _ = _cost_amount(d)
    for c in session.scalars(select(ObjectCost).where(ObjectCost.document_id == d.id, ObjectCost.state == "proposed")):
        if c.amount != amount:
            c.amount = amount
            c.suggested = {**(c.suggested or {}), "amount": amount is not None, "doc_type": _type_of(d)}


def _read(session, obj: Obj, kind: ObjectKind, d: m.Document, learned: dict) -> ObjectCost:
    text = f"{d.title}\n{d.text or ''}"
    amount, currency = _cost_amount(d)
    period = read_period(d.text or "")
    when = d.doc_date or (d.created_at.date() if d.created_at else date.today())
    cat = suggest_category(text, kind, learned)
    odo = read_odometer(d.text or "") if kind.reference == "odometer" else None
    from .money import of_text
    return ObjectCost(object_id=obj.id, document_id=d.id, amount=amount, currency=of_text(currency),
                      period_from=period[0] if period else when, period_to=period[1] if period else when,
                      category=cat["key"] if cat else None, odometer=odo, state="proposed",
                      suggested={"category": cat, "period": "letter" if period else "date", "amount": amount is not None,
                                 "odometer": odo, "doc_type": _type_of(d)})


def documents_of(session, obj: Obj) -> list[m.Document]:
    if not obj.tag_id:
        return []
    from sqlalchemy.orm import defer, lazyload
    # the text is read only for documents new to the object (_read loads it then); tags come per page (summaries)
    q = (select(m.Document).options(defer(m.Document.text), defer(m.Document.note), lazyload(m.Document.tags))
         .join(m.DocumentTag, m.DocumentTag.document_id == m.Document.id)
         .where(m.DocumentTag.tag_id == obj.tag_id, m.Document.space_id == obj.space_id, m.Document.deleted_at.is_(None))
         .order_by(m.Document.doc_date.desc().nulls_last(), m.Document.created_at.desc()))
    return list(session.scalars(q).unique())


def sync(session, obj: Obj) -> tuple[list[m.Document], dict[str, ObjectCost]]:
    """The object's documents and a cost row for each. Writes only what changed (sixth review, 6), so a plain read
    after `sync_document` writes nothing: documents tagged since are read now (proposals); a row whose document left
    the object (tag taken off, moved to another space) is set aside (`detached_at`) when a person decided on it
    (confirmed, ignored) – never deleted, not counted, not shown – and comes back unchanged when the document carries
    the tag again; a proposal nobody decided on goes. Trashed documents keep their row (a restore brings it back) but
    do not count. Returns the rows of the object's current documents."""
    kind = kind_of(session, obj)
    docs = documents_of(session, obj)
    ids = {d.id for d in docs}
    rows = {c.document_id: c for c in session.scalars(select(ObjectCost).where(ObjectCost.object_id == obj.id))}
    for doc_id, row in list(rows.items()):
        if doc_id in ids:
            if row.detached_at is not None:
                row.detached_at = None  # the tag is back: the cost as it was
            continue
        rows.pop(doc_id)
        d = session.get(m.Document, doc_id)
        if d is not None and d.deleted_at is not None:
            continue  # in the trash: kept as it is
        if row.state == "proposed":
            session.delete(row)
        elif row.detached_at is None:
            row.detached_at = _now()
    learned = None
    for d in docs:
        if d.id not in rows:
            if learned is None:
                learned = _learned_for(session, obj, kind)
            row = _read(session, obj, kind, d, learned)
            session.add(row)
            rows[d.id] = row
    session.flush()
    return docs, rows


def sync_document(session, d: m.Document) -> None:
    """After a document's tags or space changed (document.tag, document.move): bring the objects it belongs or belonged
    to up to date now, so reading them later writes nothing."""
    tag_ids = {t.id for t in d.tags}
    q = select(Obj).where(Obj.tag_id.in_(sorted(tag_ids) or [""]) | Obj.id.in_(select(ObjectCost.object_id).where(ObjectCost.document_id == d.id)))
    for obj in session.scalars(q).all():
        sync(session, obj)


# --- costs per year and category -------------------------------------------------------------------------------------

def _split(c: ObjectCost) -> dict[int, Decimal]:
    """The amount of a cost per calendar year, split by days when its period spans several years."""
    a, b = c.period_from or c.period_to, c.period_to or c.period_from
    if c.amount is None or a is None or b is None:
        return {}
    amount = Decimal(c.amount)
    if a.year == b.year or b < a:
        return {(b if b >= a else a).year: amount}
    days = (b - a).days + 1
    out: dict[int, Decimal] = {}
    for y in range(a.year, b.year + 1):
        start, end = max(a, date(y, 1, 1)), min(b, date(y, 12, 31))
        out[y] = (amount * ((end - start).days + 1) / days).quantize(Decimal("0.01"))
    rest = amount - sum(out.values())
    out[b.year] += rest  # rounding: the parts add up to the amount
    return out


def km_per_year(readings: list[tuple[date, int]]) -> dict[int, int]:
    """Kilometres driven per calendar year from odometer readings: the last reading of the year minus the last one
    before it (or the year's first reading for the first year with readings)."""
    out: dict[int, int] = {}
    readings = sorted(readings)
    for y in sorted({d.year for d, _ in readings}):
        inside = [n for d, n in readings if d.year == y]
        before = [n for d, n in readings if d.year < y]
        start = before[-1] if before else inside[0]
        if max(inside) > start:
            out[y] = max(inside) - start
    return out


def main_currency(rows: list[ObjectCost]) -> str | None:
    """The currency most confirmed costs are in (ties: alphabetical); costs without a currency count as in it. Amounts
    in different currencies are never added up (fifth review, 7): totals, per m² / per 100 km and the cards are in this
    currency, costs in other currencies get totals of their own."""
    from collections import Counter
    n = Counter(c.currency for c in rows if c.state == "confirmed" and c.currency)
    return sorted(n.items(), key=lambda cn: (-cn[1], cn[0]))[0][0] if n else None


def _in(c: ObjectCost, currency: str | None) -> bool:
    return not c.currency or c.currency == currency


def table(session, obj: Obj, kind: ObjectKind, rows: list[ObjectCost]) -> dict:
    """{years: [...], categories: [...], values: {year: {category: amount}}, totals: {year: amount}, per_unit:
    {year: amount per m² or per 100 km}, km: {year: km}, currency, others: {currency: {year: amount}}}. Only confirmed
    costs count; values, totals and per_unit are in `currency` (main_currency), costs in another currency are not
    added to them but totalled per currency in `others`."""
    cur = main_currency(rows)
    values: dict[int, dict[str, Decimal]] = {}
    others: dict[str, dict[int, Decimal]] = {}
    used: set[str] = set()
    for c in rows:
        if c.state != "confirmed":
            continue
        if not _in(c, cur):
            for y, v in _split(c).items():
                others.setdefault(c.currency or "", {})[y] = others.get(c.currency or "", {}).get(y, Decimal(0)) + v
            continue
        key = c.category or "other"
        used.add(key)
        for y, v in _split(c).items():
            values.setdefault(y, {})
            values[y][key] = values[y].get(key, Decimal(0)) + v
    order = [c["key"] for c in _cats(kind)]
    cats = [k for k in order if k in used] + sorted(k for k in used if k not in order)
    years = sorted(set(values) | {y for o in others.values() for y in o}, reverse=True)
    totals = {y: sum(values[y].values(), Decimal(0)) for y in sorted(values, reverse=True)}
    per_unit: dict[int, float] = {}
    km: dict[int, int] = {}
    if kind.reference == "area" and obj.area:
        per_unit = {y: float((t / Decimal(obj.area)).quantize(Decimal("0.01"))) for y, t in totals.items()}
    if kind.reference == "odometer":
        readings = [(c.period_to or c.period_from, c.odometer) for c in rows if c.state == "confirmed" and c.odometer
                    and (c.period_to or c.period_from)]
        km = km_per_year(readings)  # type: ignore[arg-type]
        per_unit = {y: float((t / km[y] * 100).quantize(Decimal("0.01"))) for y, t in totals.items() if km.get(y)}
    return {"years": years, "categories": cats,
            "values": {str(y): {k: float(v) for k, v in values[y].items()} for y in totals},
            "totals": {str(y): float(t) for y, t in totals.items()}, "per_unit": {str(y): v for y, v in per_unit.items()},
            "km": {str(y): v for y, v in km.items()}, "currency": cur,
            "others": {c: {str(y): float(v) for y, v in sorted(o.items(), reverse=True)} for c, o in sorted(others.items())}}


# --- commands -------------------------------------------------------------------------------------------------------

class CategoryIn(s.BaseModel):
    key: str | None = s.Field(None, description="Stable key; empty: made from the name")
    name: str
    match: str | None = s.Field(None, description="Words it is recognised by (any of them)")


class Category(CategoryIn):
    key: str
    builtin: bool = False


class KindIn(s.BaseModel):
    id: str | None = None
    name: str
    reference: str | None = s.Field(None, description="area (living area, costs per m²) | odometer (costs per 100 km) | empty")
    categories: list[CategoryIn] = s.Field(description="Cost categories; the built-in ones of a built-in kind always stay")


class KindOut(s.BaseModel):
    id: str
    code: str
    name: str
    reference: str | None = None
    builtin: bool
    categories: list[Category]


class KindList(s.BaseModel):
    items: list[KindOut]


class ObjectIn(s.BaseModel):
    id: str | None = None
    name: str
    kind_id: str = s.Field(description="An object kind (object.kinds); not changed afterwards")
    space_id: str | None = s.Field(None, description="The space it lives in (rights = the space's rights); default: my own")
    address: str | None = s.Field(None, description="Property: the address")
    plate: str | None = s.Field(None, description="Vehicle: the number plate")
    area: float | None = s.Field(None, ge=0, le=1_000_000, description="Property: living area in m² (costs per m²)")
    note: str | None = None
    tag: str | None = s.Field(None, description="Name of its tag when it is created (default: the object's name); an existing label of that name is used")


class CostOut(s.BaseModel):
    id: str
    document_id: str
    title: str
    doc_date: date | None = None
    amount: float | None = None
    currency: str | None = None
    period_from: date | None = None
    period_to: date | None = None
    category: str | None = None
    odometer: int | None = None
    state: str = s.Field(description="proposed (to confirm) | confirmed | ignored (not a cost)")
    suggested: dict | None = s.Field(None, description="What Docs read: category with why (learned, rule, name; words), period source, "
                                      "doc_type (credit_note: the amount counts negative; reminder: no amount, it repeats an invoice)")


class ObjectOut(s.BaseModel):
    id: str
    name: str
    kind_id: str
    kind: str = s.Field(description="The kind's code (property, vehicle, …)")
    kind_name: str
    reference: str | None = None
    space_id: str
    address: str | None = None
    plate: str | None = None
    area: float | None = None
    note: str | None = None
    tag_id: str | None = None
    tag: str | None = s.Field(None, description="The tag that bundles its documents")
    documents: int = 0
    proposed: int = s.Field(0, description="Costs read from documents, waiting to be confirmed")
    currency: str | None = s.Field(None, description="The currency of this_year, last_year and the table's totals: the one most "
                                                     "confirmed costs are in; costs in other currencies are never added to them")
    this_year: float | None = None
    last_year: float | None = None
    this_year_others: dict[str, float] = s.Field({}, description="Costs of this year in other currencies, per currency")
    last_year_others: dict[str, float] = s.Field({}, description="Costs of last year in other currencies, per currency")
    writable: bool = False


class ObjectList(s.BaseModel):
    items: list[ObjectOut]


class ObjectDetail(ObjectOut):
    costs: list[CostOut]
    documents_list: list[s.DocumentSummary]
    table: dict = s.Field(description="Costs per year and category (confirmed only): years, categories, values, totals, per_unit "
                                      "(per m² or per 100 km), km – all in `currency` –, and others: costs in other currencies, "
                                      "totalled per currency and year (never added to the totals)")


class CostIn(s.BaseModel):
    id: str = s.Field(description="Cost id")
    state: str | None = s.Field(None, description="confirmed | ignored (not a cost) | proposed")
    amount: float | None = None
    currency: str | None = s.Field(None, description="ISO 4217 code (any case); empty: the object's main currency (EUR without one); "
                                                     "anything else: 400 bad_currency")
    period_from: date | None = None
    period_to: date | None = None
    category: str | None = None
    odometer: int | None = s.Field(None, ge=0, le=5_000_000)
    clear: list[str] = s.Field([], description="Fields to empty: amount, odometer, category")


class ExportIn(s.BaseModel):
    id: str = s.Field(description="Object id")
    detail: bool = s.Field(False, description="false: the table (category × year); true: every cost with its document")


class ExportOut(s.BaseModel):
    filename: str
    csv: str = s.Field(description="CSV, `;` separated, UTF-8")


def _kind_out(k: ObjectKind) -> KindOut:
    return KindOut(id=k.id, code=k.code, name=k.name, reference=k.reference, builtin=bool(k.builtin),
                   categories=[Category(key=c["key"], name=c.get("name") or c["key"], match=c.get("match"), builtin=bool(c.get("builtin")))
                               for c in _cats(k)])


def _slug(name: str) -> str:
    from .suggest import _fold
    t = _fold(name).translate(str.maketrans("äöüß", "aous"))
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")[:40] or uuid.uuid4().hex[:8]


@command("object.kinds", "Object kinds (property, vehicle, more added by administrators) with their cost categories",
         input=s.Empty, output=KindList, method="GET", path="/object-kinds", tag="object")
def list_kinds(ctx: Context, p: s.Empty) -> KindList:
    return KindList(items=[_kind_out(k) for k in ctx.session.scalars(select(ObjectKind).order_by(ObjectKind.builtin.desc(), ObjectKind.name))])


@command("object.kind_save", "Add an object kind or change one: name, reference size, cost categories (a built-in kind keeps "
         "its own categories; more can be added)", input=KindIn, output=KindOut, method="POST", path="/object-kinds",
         kind="write", tag="object", shared=True)
def save_kind(ctx: Context, p: KindIn) -> KindOut:
    if p.reference not in (None, "", *REFERENCES):
        raise CommandError("reference: area, odometer or empty.", 400, code="bad_reference")
    k = ctx.session.get(ObjectKind, p.id) if p.id else None
    if p.id and k is None:
        raise CommandError("Object kind not found.", 404, code="not_found")
    name = p.name.strip()[:80]
    if not name:
        raise CommandError("A kind needs a name.", 400, code="name_required")
    cats: list[dict] = []
    keys: set[str] = set()
    if k is not None and k.builtin:
        cats = [c for c in _cats(k) if c.get("builtin")]
        keys = {c["key"] for c in cats}
    for c in p.categories:
        key = _slug(c.key or c.name)
        if key in keys or not c.name.strip():
            continue
        keys.add(key)
        cats.append({"key": key, "name": c.name.strip()[:60], "match": (c.match or "").strip()[:300] or None, "builtin": False})
    if not cats:
        raise CommandError("A kind needs at least one cost category.", 400, code="categories_required")
    if k is None:
        code = _slug(name)
        if ctx.session.scalars(select(ObjectKind).where(ObjectKind.code == code)).first():
            code = f"{code[:30]}_{uuid.uuid4().hex[:6]}"
        k = ObjectKind(code=code, builtin=False)
        ctx.session.add(k)
    if not k.builtin:
        k.name, k.reference = name, p.reference or None
    k.categories = cats
    ctx.session.flush()
    from .auditlog import audit
    audit(ctx.session, ctx.actor, "object_kind_save", None, {"kind": k.code, "categories": len(cats)})
    return _kind_out(k)


def _get(ctx: Context, oid: str, write: bool = False) -> Obj:
    from . import auth
    o = ctx.session.get(Obj, oid)
    if o is None:
        raise CommandError("Object not found.", 404, code="object_not_found")
    try:
        auth.require(ctx, o.space_id, write=False)
    except CommandError as exc:
        raise CommandError("Object not found.", 404, code="object_not_found") from exc
    if write:
        auth.require(ctx, o.space_id, write=True)
    return o


def _year_total(rows: list[ObjectCost], year: int, currency: str | None) -> float | None:
    vals = [v for c in rows if c.state == "confirmed" and _in(c, currency) for y, v in _split(c).items() if y == year]
    return float(sum(vals, Decimal(0))) if vals else None


def _year_others(rows: list[ObjectCost], year: int, currency: str | None) -> dict[str, float]:
    out: dict[str, Decimal] = {}
    for c in rows:
        if c.state == "confirmed" and not _in(c, currency):
            for y, v in _split(c).items():
                if y == year:
                    out[c.currency or ""] = out.get(c.currency or "", Decimal(0)) + v
    return {k: float(v) for k, v in sorted(out.items())}


def _out(ctx: Context, o: Obj, docs: list[m.Document], rows: dict[str, ObjectCost]) -> dict:
    from . import auth
    k = kind_of(ctx.session, o)
    t = ctx.session.get(m.Tag, o.tag_id) if o.tag_id else None
    live = [rows[d.id] for d in docs if d.id in rows]
    y = date.today().year
    cur = main_currency(live)
    return {"id": o.id, "name": o.name, "kind_id": o.kind_id, "kind": k.code if k else "", "kind_name": k.name if k else "",
            "reference": k.reference if k else None, "space_id": o.space_id, "address": o.address, "plate": o.plate,
            "area": float(o.area) if o.area is not None else None, "note": o.note, "tag_id": o.tag_id, "tag": t.name if t else None,
            "documents": len(docs), "proposed": sum(1 for c in live if c.state == "proposed"),
            "currency": cur, "this_year": _year_total(live, y, cur), "last_year": _year_total(live, y - 1, cur),
            "this_year_others": _year_others(live, y, cur), "last_year_others": _year_others(live, y - 1, cur),
            "writable": ctx.user_id is None or o.space_id in auth.writable(ctx.session, ctx.user_id)}


@command("object.list", "Objects (properties, vehicles …) of the spaces I may read, with their tag, documents, costs to "
         "confirm and the costs of this and last year", input=s.Empty, output=ObjectList, method="GET", path="/objects", tag="object")
def list_objects(ctx: Context, p: s.Empty) -> ObjectList:
    from . import auth
    q = select(Obj).order_by(Obj.name)
    if ctx.user_id is not None:
        q = q.where(Obj.space_id.in_(auth.readable(ctx.session, ctx.user_id) or [""]))
    out = []
    for o in ctx.session.scalars(q):
        docs, rows = sync(ctx.session, o)
        out.append(ObjectOut(**_out(ctx, o, docs, rows)))
    return ObjectList(items=out)


def _cost_out(c: ObjectCost, d: m.Document) -> CostOut:
    return CostOut(id=c.id, document_id=c.document_id, title=d.title, doc_date=d.doc_date, amount=float(c.amount) if c.amount is not None else None,
                   currency=c.currency or d.currency, period_from=c.period_from, period_to=c.period_to, category=c.category,
                   odometer=c.odometer, state=c.state, suggested=c.suggested)


def _detail(ctx: Context, o: Obj) -> ObjectDetail:
    from .documents import summaries
    docs, rows = sync(ctx.session, o)
    k = kind_of(ctx.session, o)
    live = [rows[d.id] for d in docs if d.id in rows]
    by_id = {d.id: d for d in docs}
    return ObjectDetail(**_out(ctx, o, docs, rows), costs=[_cost_out(c, by_id[c.document_id]) for c in live],
                        documents_list=summaries(ctx, docs), table=table(ctx.session, o, k, live))


@command("object.get", "One object with its documents, the costs read from them (proposed, confirmed, not a cost) and its "
         "costs per year and category (per m² or per 100 km where the reference is known)", input=s.IdIn, output=ObjectDetail,
         method="GET", path="/objects/{id}", tag="object")
def get_object(ctx: Context, p: s.IdIn) -> ObjectDetail:
    return _detail(ctx, _get(ctx, p.id))


def _object_tag(ctx: Context, name: str) -> m.Tag:
    from sqlalchemy import func
    from .masterdata import forget_pool
    t = ctx.session.scalars(select(m.Tag).where(func.lower(m.Tag.name) == name.lower(), m.Tag.kind == "label", m.Tag.parent_id.is_(None))).first()
    if t is None:
        t = m.Tag(name=name[:120], kind="label", group=GROUP.get(ctx.lang, GROUP["en"]), color="#00796B")
        ctx.session.add(t)
        ctx.session.flush()
        forget_pool(all_spaces=True)
    return t


@command("object.save", "Create an object (its tag is created with it) or change it: name, address or plate, living area, note",
         input=ObjectIn, output=ObjectDetail, method="POST", path="/objects", kind="write", tag="object")
def save_object(ctx: Context, p: ObjectIn) -> ObjectDetail:
    from . import auth
    from .auditlog import audit
    name = " ".join(p.name.split())[:120]
    if not name:
        raise CommandError("An object needs a name.", 400, code="name_required")
    if p.id:
        o = _get(ctx, p.id, write=True)
        if p.space_id and p.space_id != o.space_id:
            raise CommandError("An object stays in its space.", 400, code="space_fixed")
    else:
        k = ctx.session.get(ObjectKind, p.kind_id)
        if k is None:
            raise CommandError("Object kind not found.", 404, code="not_found")
        o = Obj(kind_id=k.id, space_id=auth.owned_space(ctx, p.space_id), created_by=ctx.actor[:120])
        o.tag_id = _object_tag(ctx, " ".join((p.tag or name).split())[:120]).id
        ctx.session.add(o)
    o.name = name
    o.address = (p.address or "").strip()[:300] or None
    o.plate = (p.plate or "").strip().upper()[:20] or None
    o.area = Decimal(str(p.area)).quantize(Decimal("0.01")) if p.area else None
    o.note = (p.note or "").strip() or None
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "object_save", None, {"object": o.id, "name": o.name})
    return _detail(ctx, o)


@command("object.delete", "Delete an object with the costs read for it (its documents and its tag stay)", input=s.IdIn, output=s.Ok,
         method="DELETE", path="/objects/{id}", kind="propose", tag="object")
def delete_object(ctx: Context, p: s.IdIn) -> s.Ok:
    from .auditlog import audit
    o = _get(ctx, p.id, write=True)
    for c in ctx.session.scalars(select(ObjectCost).where(ObjectCost.object_id == o.id)):
        ctx.session.delete(c)
    audit(ctx.session, ctx.actor, "object_delete", None, {"object": o.id, "name": o.name})
    ctx.session.delete(o)
    return s.Ok()


@command("object.cost_save", "Confirm, correct or set aside a cost read from a document of an object: amount, currency, period, "
         "category, odometer; state confirmed | ignored (not a cost) | proposed. Confirmed categories are learned for the space",
         input=CostIn, output=CostOut, method="POST", path="/object-costs/{id}", kind="write", tag="object")
def save_cost(ctx: Context, p: CostIn) -> CostOut:
    from . import learned
    from .auditlog import audit
    from .masterdata import forget_pool
    c = ctx.session.get(ObjectCost, p.id)
    if c is None:
        raise CommandError("Cost not found.", 404, code="not_found")
    o = _get(ctx, c.object_id, write=True)
    k = kind_of(ctx.session, o)
    d = ctx.session.get(m.Document, c.document_id)
    if d is None:
        raise CommandError("Cost not found.", 404, code="not_found")
    if p.state is not None and p.state not in STATES:
        raise CommandError("state: confirmed, ignored or proposed.", 400, code="bad_state")
    if p.category is not None and p.category not in {x["key"] for x in _cats(k)}:
        raise CommandError("Unknown cost category for this kind.", 400, code="bad_category")
    if p.amount is not None:
        from . import money
        c.amount = money.amount(p.amount)
    if p.currency is not None:  # empty: the object's main currency (EUR without one); unknown: refused (sixth review, 3)
        from . import money
        if p.currency.strip():
            c.currency = money.required(p.currency)
        else:
            others = list(ctx.session.scalars(select(ObjectCost).where(ObjectCost.object_id == o.id, ObjectCost.id != c.id,
                                                                       ObjectCost.detached_at.is_(None))))
            c.currency = main_currency(others) or "EUR"
    if p.period_from is not None:
        c.period_from = p.period_from
    if p.period_to is not None:
        c.period_to = p.period_to
    if c.period_from and c.period_to and c.period_to < c.period_from:
        raise CommandError("The period ends before it starts.", 400, code="bad_period")
    if p.category is not None:
        c.category = p.category
    if p.odometer is not None:
        c.odometer = p.odometer
    for f in p.clear:
        if f in ("amount", "odometer", "category"):
            setattr(c, f, None)
    if p.state is not None:
        if p.state == "confirmed" and (c.amount is None or c.category is None):
            raise CommandError("A confirmed cost needs an amount and a category.", 400, code="cost_incomplete")
        if p.state == "confirmed" and c.state != "confirmed":
            sug = (c.suggested or {}).get("category") or {}
            if sug.get("by") == "learned" and sug.get("key") != c.category:  # a learned suggestion corrected
                st = learned.state(ctx.session, o.space_id)
                key = f"cost:{k.code}:{sug['key']}"
                st["corrected"][key] = int(st["corrected"].get(key) or 0) + 1
                learned._save(ctx.session, o.space_id, st)
        c.state = p.state
        c.decided_by = ctx.actor[:120]
    if c.state == "confirmed" and (c.amount is None or c.category is None):
        raise CommandError("A confirmed cost needs an amount and a category.", 400, code="cost_incomplete")
    ctx.session.flush()
    forget_pool(o.space_id)  # what was confirmed teaches the category
    audit(ctx.session, ctx.actor, "object_cost", c.document_id, {"object": o.id, "state": c.state, "category": c.category,
                                                                  "amount": str(c.amount) if c.amount is not None else None})
    return _cost_out(c, d)


def _reader_lang(ctx: Context) -> str:
    """The asking person's language (account.language; without sign-in the one person's), else DOCS_LANGUAGE."""
    from . import auth, notify
    u = ctx.session.get(auth.User, ctx.user_id) if ctx.user_id else auth.first_admin(ctx.session)
    return u.lang if u is not None and u.lang in notify.LANGS else notify.default_lang()


@command("object.export", "Costs of an object as CSV in the asking person's language: the table (category × year, totals, per m² or "
         "per 100 km) or every cost with its document", input=ExportIn, output=ExportOut, method="GET", path="/objects/{id}/export", tag="object")
def export(ctx: Context, p: ExportIn) -> ExportOut:
    from .views import cell
    o = _get(ctx, p.id)
    det = _detail(ctx, o)
    k = kind_of(ctx.session, o)
    lang = _reader_lang(ctx)

    def w_(key: str) -> str:
        return CSV_WORDS[key].get(lang) or CSV_WORDS[key]["en"]
    names = {c["key"]: (CATEGORY_NAMES[c["key"]].get(lang) or CATEGORY_NAMES[c["key"]]["en"]) if c.get("builtin") and c["key"] in CATEGORY_NAMES
             else c.get("name") or c["key"] for c in _cats(k)}
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    if p.detail:
        w.writerow([w_(x) for x in ("document_id", "title", "period_from", "period_to", "category", "amount", "currency", "odometer", "state")])
        for c in det.costs:
            w.writerow([cell(x) for x in (c.document_id, c.title, c.period_from or "", c.period_to or "", names.get(c.category or "", c.category or ""),
                                          c.amount if c.amount is not None else "", c.currency or "", c.odometer or "", w_(c.state))])
    else:
        t = det.table
        years = [str(y) for y in t["years"]]
        mark = f" {t['currency']}" if t["others"] and t["currency"] else ""  # several currencies: every total names its own
        w.writerow([w_("category"), *years])
        for cat in t["categories"]:
            w.writerow([cell(names.get(cat, cat)), *[t["values"].get(y, {}).get(cat, "") for y in years]])
        w.writerow([w_("total") + mark, *[t["totals"].get(y, "") for y in years]])
        for cur, by_year in t["others"].items():
            w.writerow([cell(f"{w_('total')} {cur or '?'}"), *[by_year.get(y, "") for y in years]])
        if t["per_unit"]:
            w.writerow([w_("per_m2" if k.reference == "area" else "per_100km") + mark, *[t["per_unit"].get(y, "") for y in years]])
        if t["km"]:
            w.writerow([w_("km"), *[t["km"].get(y, "") for y in years]])
    stamp = date.today().isoformat()
    safe = re.sub(r"[^\w.-]+", "_", o.name).strip("_")[:60] or "object"
    return ExportOut(filename=f"{safe}_{w_('file_costs' if p.detail else 'file_table')}_{stamp}.csv", csv=buf.getvalue())
