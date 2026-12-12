"""Checks every SEPA transfer file (pain.001) before Docs offers it (Kristian 2026-12-11: "pain.001 gegen XSD prüfen").

Two layers:

1. **Structure check (always, built in):** the rules of the official schemas for exactly the elements Docs writes –
   order and number of the elements, the data types and patterns of ISO 20022 (pain.001.001.09 and .03: IBAN, BIC,
   ISO dates, amounts, text lengths), the SEPA rules of the EPC and the German banks (DK) on top (euro, service level
   SEPA, charges SLEV, the SEPA character set, 70 characters per name, one unstructured purpose of at most 140), and
   the sums (number of transactions and control sum in the group header and the payment block). Anything Docs does
   not write is refused, so a file that passes here also passes the official schemas (tests compare both).
2. **Official XSD (optional):** the schema files are not shipped. The ISO 20022 schemas say "This is a licensed
   product, which may only be redistributed upon agreement with SWIFT scrl"; the EPC and DK schemas come without a
   licence that allows passing them on. An administrator who downloads them (iso20022.org, europeanpaymentscouncil.eu,
   ebics.de) puts them into DOCS_PAIN_XSD_DIR (default <data>/xsd); Docs then validates every file against each schema
   there whose target namespace fits (xmlschema, MIT). EPC122 (SCT Inst) schemas apply to instant transfers only,
   EPC132 (SCT) schemas to the others; ISO and DK (GBIC) schemas to both.

A file that fails is not stored and not offered; the reasons go to the log of the request (it would be a bug in Docs).
Where to get the official schemas (Kristian 2026-12-12: "Ggf. Links mitliefern"): LINKS below, shown in Settings ›
Bank codes and in the help.
"""
import os
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from pathlib import Path
from xml.etree import ElementTree as ET

from . import schemas as s
from .commands import Context, command

NS = {"09": "urn:iso:std:iso:20022:tech:xsd:pain.001.001.09", "03": "urn:iso:std:iso:20022:tech:xsd:pain.001.001.03"}

# --- types (ISO 20022 patterns and EPC restrictions) -------------------------------------------------------------------

SEPA_CHARS = re.compile(r"[A-Za-z0-9/\-?:().,'+ ]*")
IBAN = re.compile(r"[A-Z]{2}[0-9]{2}[a-zA-Z0-9]{1,30}")
BIC = {"09": re.compile(r"[A-Z0-9]{4}[A-Z]{2}[A-Z0-9]{2}([A-Z0-9]{3})?"),  # BICFIDec2014Identifier
       "03": re.compile(r"[A-Z]{6}[A-Z2-9][A-NP-Z0-9]([A-Z0-9]{3})?")}  # BICIdentifier
NUMERIC15 = re.compile(r"[0-9]{1,15}")
ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
ISO_DATETIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})?")


def _text(n: int, sepa: bool = True, ident: bool = False):
    def check(v: str) -> str | None:
        if not 1 <= len(v) <= n:
            return f"length {len(v)}, allowed 1–{n}"
        if sepa and not SEPA_CHARS.fullmatch(v):
            return "characters outside the SEPA character set"
        if ident and (v.startswith("/") or v.endswith("/") or "//" in v):
            return "a reference must not start or end with '/' nor contain '//'"
        return None
    return check


def _pattern(rx: re.Pattern, what: str):
    return lambda v: None if rx.fullmatch(v) else f"not a valid {what}"


def _fixed(*allowed: str):
    return lambda v: None if v in allowed else f"must be {' or '.join(allowed)}"


def _date(v: str) -> str | None:
    if not ISO_DATE.fullmatch(v):
        return "not an ISO date (YYYY-MM-DD)"
    try:
        date.fromisoformat(v)
    except ValueError:
        return "not a calendar date"
    return None


def _datetime(v: str) -> str | None:
    if not ISO_DATETIME.fullmatch(v):
        return "not an ISO date and time"
    try:
        datetime.fromisoformat(v.replace("Z", "+00:00"))
    except ValueError:
        return "not a valid date and time"
    return None


def _amount(v: str) -> str | None:
    """EPC: 0.01 to 999999999.99, at most two decimals (ISO: total 18 digits, at most 5 decimals)."""
    if not re.fullmatch(r"[0-9]{1,9}(\.[0-9]{1,2})?", v):
        return "not an amount with at most 9 digits and 2 decimals"
    if Decimal(v) < Decimal("0.01"):
        return "must be at least 0.01"
    return None


def _decimal(v: str) -> str | None:
    if not re.fullmatch(r"[0-9]{1,16}(\.[0-9]{1,2})?", v):
        return "not a decimal sum with at most 2 decimals"
    return None


# --- structure: element -> [(child, min, max, check or None for a complex element)] -------------------------------------

UNBOUNDED = 10 ** 9


def _schema(version: str) -> dict[str, list[tuple[str, int, int]]]:
    bic = "BICFI" if version == "09" else "BIC"
    return {
        "Document": [("CstmrCdtTrfInitn", 1, 1)],
        "CstmrCdtTrfInitn": [("GrpHdr", 1, 1), ("PmtInf", 1, UNBOUNDED)],
        "GrpHdr": [("MsgId", 1, 1), ("CreDtTm", 1, 1), ("NbOfTxs", 1, 1), ("CtrlSum", 1, 1), ("InitgPty", 1, 1)],
        "InitgPty": [("Nm", 1, 1)],
        "PmtInf": [("PmtInfId", 1, 1), ("PmtMtd", 1, 1), ("BtchBookg", 0, 1), ("NbOfTxs", 1, 1), ("CtrlSum", 1, 1),
                   ("PmtTpInf", 1, 1), ("ReqdExctnDt", 1, 1), ("Dbtr", 1, 1), ("DbtrAcct", 1, 1), ("DbtrAgt", 1, 1),
                   ("ChrgBr", 1, 1), ("CdtTrfTxInf", 1, UNBOUNDED)],
        "PmtTpInf": [("SvcLvl", 1, 1), ("LclInstrm", 0, 1)],
        "SvcLvl": [("Cd", 1, 1)],
        "LclInstrm": [("Cd", 1, 1)],
        "ReqdExctnDt": [("Dt", 1, 1)] if version == "09" else [],
        "Dbtr": [("Nm", 1, 1)],
        "Cdtr": [("Nm", 1, 1)],
        "DbtrAcct": [("Id", 1, 1)],
        "CdtrAcct": [("Id", 1, 1)],
        "Id": [("IBAN", 1, 1)],
        "DbtrAgt": [("FinInstnId", 1, 1)],
        "CdtrAgt": [("FinInstnId", 1, 1)],
        "FinInstnId": [(bic, 0, 1), ("Othr", 0, 1)],
        "Othr": [("Id", 1, 1)],
        "CdtTrfTxInf": [("PmtId", 1, 1), ("Amt", 1, 1), ("CdtrAgt", 0, 1), ("Cdtr", 1, 1), ("CdtrAcct", 1, 1), ("RmtInf", 0, 1)],
        "PmtId": [("EndToEndId", 1, 1)],
        "Amt": [("InstdAmt", 1, 1)],
        "RmtInf": [("Ustrd", 1, 1)],
    }


def _leaf_checks(version: str) -> dict[str, object]:
    return {
        "MsgId": _text(35, ident=True), "PmtInfId": _text(35, ident=True), "EndToEndId": _text(35, ident=True),
        "CreDtTm": _datetime, "NbOfTxs": _pattern(NUMERIC15, "number of transactions"), "CtrlSum": _decimal,
        "Nm": _text(70), "Ustrd": _text(140), "PmtMtd": _fixed("TRF"), "BtchBookg": _fixed("true", "false"),
        "IBAN": _pattern(IBAN, "IBAN"), "BICFI": _pattern(BIC["09"], "BIC"), "BIC": _pattern(BIC["03"], "BIC"),
        "ChrgBr": _fixed("SLEV"), "InstdAmt": _amount, "Dt": _date, "Cd": _text(35),
        "ReqdExctnDt": _date if version == "03" else None,
    }


@dataclass
class Report:
    ok: bool
    checked_with: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def structure(xml: str | bytes, version: str, instant: bool | None = None) -> list[str]:
    """The built-in check; a list of problems (empty: fine)."""
    errors: list[str] = []
    if version not in NS:
        return [f"unknown version {version}"]
    raw = xml.encode() if isinstance(xml, str) else xml
    if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
        return ["a DTD is not allowed"]
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        return [f"not well-formed XML: {exc}"]
    ns = NS[version]
    if root.tag != f"{{{ns}}}Document":
        return [f"root element must be Document in namespace {ns}"]
    tree, leaves = _schema(version), _leaf_checks(version)
    # Id is an account id (IBAN) below DbtrAcct/CdtrAcct, but a plain text below Othr (NOTPROVIDED)
    other_id = _fixed("NOTPROVIDED")

    def walk(el, path: str) -> None:
        name = _local(el.tag)
        if el.tag != f"{{{ns}}}{name}":
            errors.append(f"{path}: element in a foreign namespace")
            return
        for attr in el.attrib:
            if not (name == "InstdAmt" and attr == "Ccy"):
                errors.append(f"{path}: unexpected attribute {attr}")
        children = list(el)
        parent = path.rsplit("/", 2)[-2] if path.count("/") >= 2 else ""
        if name == "Id" and parent == "Othr":
            spec = None
        else:
            spec = tree.get(name)
        if spec is None or spec == []:  # a value
            if children:
                errors.append(f"{path}: must not contain elements")
                return
            check = other_id if (name == "Id" and parent == "Othr") else leaves.get(name)
            if check is None:
                errors.append(f"{path}: element not expected here")
                return
            problem = check((el.text or ""))  # type: ignore[operator]
            if problem:
                errors.append(f"{path}: {problem}")
            if (el.text or "") != (el.text or "").strip():
                errors.append(f"{path}: leading or trailing spaces")
            return
        if (el.text or "").strip():
            errors.append(f"{path}: text where only elements are allowed")
        i = 0
        for child_name, lo, hi in spec:
            n = 0
            while i < len(children) and _local(children[i].tag) == child_name:
                walk(children[i], f"{path}/{child_name}" + (f"[{n + 1}]" if hi > 1 else ""))
                n += 1
                i += 1
            if n < lo:
                errors.append(f"{path}: {child_name} is missing")
            if n > hi:
                errors.append(f"{path}: {child_name} more than {hi} times")
        for extra in children[i:]:
            errors.append(f"{path}: {_local(extra.tag)} not expected here (or out of order)")
        if name == "FinInstnId" and len(children) != 1:
            errors.append(f"{path}: either a BIC or Othr/Id NOTPROVIDED")

    walk(root, "/Document")
    if errors:
        return errors
    # SEPA rules and sums
    q = {"p": ns}
    total_n, total_sum = 0, Decimal(0)
    for pmt in root.iterfind("p:CstmrCdtTrfInitn/p:PmtInf", q):
        if pmt.findtext("p:PmtTpInf/p:SvcLvl/p:Cd", namespaces=q) != "SEPA":
            errors.append("PmtInf: service level must be SEPA")
        local = pmt.findtext("p:PmtTpInf/p:LclInstrm/p:Cd", namespaces=q)
        if local not in (None, "INST"):
            errors.append("PmtInf: local instrument must be INST (instant) or absent")
        if instant is not None and (local == "INST") != instant:
            errors.append("PmtInf: instant marker does not match the request")
        txs = pmt.findall("p:CdtTrfTxInf", q)
        amounts = []
        for tx in txs:
            amt = tx.find("p:Amt/p:InstdAmt", q)
            if amt is None or amt.get("Ccy") != "EUR":
                errors.append("CdtTrfTxInf: SEPA transfers are in euro only (Ccy EUR)")
            try:
                amounts.append(Decimal(amt.text or "") if amt is not None else Decimal(0))
            except InvalidOperation:
                amounts.append(Decimal(0))
        s = sum(amounts, Decimal(0))
        if pmt.findtext("p:NbOfTxs", namespaces=q) != str(len(txs)):
            errors.append("PmtInf: NbOfTxs does not match the transactions")
        if Decimal(pmt.findtext("p:CtrlSum", default="0", namespaces=q)) != s:
            errors.append("PmtInf: CtrlSum does not match the amounts")
        total_n += len(txs)
        total_sum += s
    if root.findtext("p:CstmrCdtTrfInitn/p:GrpHdr/p:NbOfTxs", namespaces=q) != str(total_n):
        errors.append("GrpHdr: NbOfTxs does not match the transactions")
    if Decimal(root.findtext("p:CstmrCdtTrfInitn/p:GrpHdr/p:CtrlSum", default="0", namespaces=q)) != total_sum:
        errors.append("GrpHdr: CtrlSum does not match the amounts")
    ids = [e.text for e in root.iter(f"{{{ns}}}EndToEndId")]
    if len(ids) != len(set(ids)):
        errors.append("EndToEndId: not unique in the file")
    return errors


# --- the official schemas, where an administrator put them --------------------------------------------------------------

def xsd_dir() -> Path:
    from .config import settings
    raw = os.environ.get("DOCS_PAIN_XSD_DIR", "").strip()
    return Path(raw) if raw else settings.data_dir / "xsd"


@lru_cache(maxsize=16)
def _load(path: str, mtime: float):
    import xmlschema
    return xmlschema.XMLSchema(path)


def _target_ns(path: Path) -> str | None:
    head = path.read_bytes()[:20000]
    hit = re.search(rb'targetNamespace="([^"]+)"', head)
    return hit.group(1).decode() if hit else None


def schemas_for(version: str, instant: bool) -> list[Path]:
    d = xsd_dir()
    if not d.is_dir():
        return []
    out = []
    for p in sorted(d.glob("*.xsd")):
        name = p.name.upper()
        if "EPC122" in name and not instant or "EPC132" in name and instant:
            continue
        try:
            if _target_ns(p) == NS[version]:
                out.append(p)
        except OSError:
            continue
    return out


def official(xml: str | bytes, version: str, instant: bool) -> tuple[list[str], list[str]]:
    """(names of the schemas used, problems) for the official XSDs in xsd_dir()."""
    used, errors = [], []
    for p in schemas_for(version, instant):
        try:
            schema = _load(str(p), p.stat().st_mtime)
        except Exception as exc:  # a broken or incomplete schema file: say so instead of passing silently
            errors.append(f"{p.name}: the schema cannot be loaded ({str(exc)[:160]})")
            continue
        used.append(p.name)
        for e in list(schema.iter_errors(xml))[:5]:
            errors.append(f"{p.name}: {e.reason} at {e.path}")
    return used, errors


def validate(xml: str | bytes, version: str, instant: bool | None = None) -> Report:
    errors = structure(xml, version, instant)
    used, more = official(xml, version, bool(instant)) if not errors else ([], [])
    errors += more
    return Report(ok=not errors, checked_with=["structure"] + used, errors=errors)


# --- where the official schemas come from (Settings › Bank codes) ---------------------------------------------------------

LINKS = [
    {"id": "iso", "label": "ISO 20022 message catalogue (pain.001.001.09: Payments Initiation)",
     "url": "https://www.iso20022.org/iso-20022-message-definitions"},
    {"id": "iso-archive", "label": "ISO 20022 message archive (pain.001.001.03 and other older versions)",
     "url": "https://www.iso20022.org/catalogue-messages/iso-20022-messages-archive"},
    {"id": "epc-sct", "label": "EPC: SEPA Credit Transfer rulebook and implementation guidelines (EPC132-08, with XSD)",
     "url": "https://www.europeanpaymentscouncil.eu/what-we-do/sepa-credits-transfer/sepa-credit-transfer-rulebook"},
    {"id": "epc-inst", "label": "EPC: SEPA Instant Credit Transfer customer-to-PSP implementation guidelines (EPC122-16, with XSD)",
     "url": "https://www.europeanpaymentscouncil.eu/document-library/implementation-guidelines/sepa-instant-credit-transfer-scheme-customer-psp"},
    {"id": "dk", "label": "Deutsche Kreditwirtschaft: Anlage 3 des DFÜ-Abkommens (data formats, GBIC schemas)",
     "url": "https://www.ebics.de/de/datenformate"},
]


class SchemaFile(s.BaseModel):
    name: str
    version: str | None = s.Field(None, description="09 | 03 | None (another message)")
    applies: str = s.Field(description="all | instant | not_instant")
    ok: bool
    error: str | None = None


class SchemasOut(s.BaseModel):
    folder: str = s.Field(description="DOCS_PAIN_XSD_DIR")
    files: list[SchemaFile]
    links: list[dict] = s.Field(description="Official pages to download the schemas from")


@command("transfer.schemas", "pain.001 schemas: the official XSD files in DOCS_PAIN_XSD_DIR and where to download them",
         input=s.Empty, output=SchemasOut, method="GET", path="/transfers/schemas", tag="banking", admin=True)
def list_schemas(ctx: Context, p: s.Empty) -> SchemasOut:
    d = xsd_dir()
    files = []
    for f in sorted(d.glob("*.xsd")) if d.is_dir() else []:
        name = f.name.upper()
        applies = "instant" if "EPC122" in name else "not_instant" if "EPC132" in name else "all"
        try:
            ns = _target_ns(f)
            version = next((v for v, n in NS.items() if n == ns), None)
            if version:
                _load(str(f), f.stat().st_mtime)
            files.append(SchemaFile(name=f.name, version=version, applies=applies, ok=version is not None,
                                    error=None if version else "not a pain.001.001.09 or .03 schema"))
        except Exception as exc:
            files.append(SchemaFile(name=f.name, applies=applies, ok=False, error=str(exc)[:200]))
    return SchemasOut(folder=str(d), files=files, links=LINKS)
