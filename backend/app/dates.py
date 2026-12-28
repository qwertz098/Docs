"""Dates in a document's text, found by rules (no language model): which dates a text holds and which one is the date
of the letter itself.

Forms read (top-10 #3 of the Paperless comparison, owner 2026-12-13):
- numbers with dots, slashes or dashes, also with spaces ("12.03.2025", "12. 3. 2025", "12/03/25", "2025-03-12",
  "2025/03/12", "2025. 03. 12.") and two-digit years (2000 + yy, or 1900 + yy when that would lie in the future);
- month names, full and abbreviated, in the seven languages of the app ("12. März 2025", "12 Mar 2025", "March 12,
  2025", "1er mars 2025", "12 de marzo de 2025", "12 marzo 2025", "12-Dec-24");
- Chinese and Japanese dates with 年月日 (also with Chinese numerals and the Japanese eras Reiwa, Heisei, Showa).

Slashes and dashes with day and month both 12 or less are read in the order of the installation's country
(region.date_order: month first in the USA, year first in China, Japan, Korea …, day first elsewhere); unless a country
is set in the settings such a date is "check", never "found". Dots always mean day first.

The letter date is the date the letter is written on: near the top, after a place name ("Berlin, den 3. März 2025",
"Paris, le 3 mars 2025"), after "Datum:", "Date:", "Rechnungsdatum" …, or alone on its line. Due dates, periods
("vom … bis …"), birth dates, "gültig bis", order and delivery dates and references to other letters ("Ihr Schreiben
vom …") are other dates. A date more than DOC_FUTURE_DAYS in the future is never a letter date.
"""
import bisect
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, timedelta

DOC_FUTURE_DAYS = 14  # a letter may be dated a little ahead, not more
SCAN = 8000  # characters read from the start of a text (letters say their date near the top)

_MONTH_WORDS = {
    1: "january jan januar jänner jaenner jän janvier janv enero ene gennaio gen",
    2: "february feb februar feber février fevrier févr fevr fév fev febrero febbraio",
    3: "march mar märz maerz marz mär mrz mars marzo",
    4: "april apr avril avr abril abr aprile",
    5: "may mai mayo maggio mag",
    6: "june jun juni juin junio giugno giu",
    7: "july jul juli juillet juil julio luglio lug",
    8: "august aug août aout agosto ago",
    9: "september sep sept septembre septiembre setiembre set settembre",
    10: "october oct oktober okt octobre octubre ottobre ott",
    11: "november nov novembre noviembre",
    12: "december dec dezember dez décembre decembre déc diciembre dic dicembre",
}
MONTHS: dict[str, int] = {w: n for n, words in _MONTH_WORDS.items() for w in words.split()}
_MONTH = r"(?<![^\W\d_])(" + "|".join(sorted(map(re.escape, MONTHS), key=len, reverse=True)) + r")(?![^\W\d_])\.?"

_NUMERIC = re.compile(r"(?<![\d.,/\-])(?<!\d[./\-]\s)(\d{1,4})\s?([./\-])\s?(\d{1,2})\s?\2\s?(\d{1,4})(?!\d)(?![./\-]\s?\d)")
# Whitespace runs are possessive (`\s*+`): they never give back what they took, so a digit or month name followed by
# thousands of blanks costs one pass over them instead of trying every split (fable review 6b, 1: two adjacent `\s*` took
# minutes on a few kilobytes). Nothing but whitespace can stand between them, so the matches are the same.
_DAY_MONTH = re.compile(r"(?<![\d.,/])(\d{1,2})(?:st|nd|rd|th|er|ère|re|°|o|\.)?\s*+(?:of\s++|de\s++|-|/)?\s*+" + _MONTH +
                        r"(?:\s*+,)?\s*+(?:(?:de|del)\s++)?(?:(\d{4})|([-/'’])\s?(\d{2}))(?![\d.,]\d)", re.I)
_MONTH_DAY = re.compile(_MONTH + r"\s*+(\d{1,2})(?:st|nd|rd|th)?(?:\s*+,)?\s++(\d{4})(?!\d)", re.I)
_HAN = "〇○零一二三四五六七八九十"
_CJK = re.compile(r"(\d{4}|[〇○零一二三四五六七八九]{4})\s{0,3}年\s{0,3}(\d{1,2}|[一二三四五六七八九十]{1,3})\s{0,3}月\s{0,3}"
                  r"(\d{1,2}|[一二三四五六七八九十]{1,3})\s{0,3}[日号號]")
_ERA = re.compile(r"(令和|平成|昭和)\s{0,3}(\d{1,2}|元)\s{0,3}年\s{0,3}(\d{1,2})\s{0,3}月\s{0,3}(\d{1,2})\s{0,3}日")
ERA_START = {"令和": 2018, "平成": 1988, "昭和": 1925}

# Words before a date that make it the letter's date (the end of the text before it, case folded)
_W = r"(?<![^\W\d_])"
_LETTER = re.compile(
    _W + r"(?:datum|date|dated|fecha|data|"
    r"rechnungsdatum|belegdatum|briefdatum|ausstellungsdatum|bescheiddatum|ausgestellt\s+am|erstellt\s+am|"
    r"invoice\s+date|date\s+of\s+(?:issue|invoice|the\s+letter)|issue\s+date|issued(?:\s+on)?|"
    r"date\s+de\s+(?:la\s+)?facture|date\s+d['’]émission|fait\s+le|"
    r"fecha\s+de\s+(?:la\s+)?(?:factura|emisión|emision)|data\s+(?:della\s+)?fattura|data\s+di\s+emissione)\s*+[:.]?\s*+$|(?:日付|日期|発行日|開票日|开票日期|作成日|請求日|发票日期)\s*+[:：]?\s*+$", re.I)
# A place before the date: "Berlin, den", "Paris, le", "Madrid,", "Roma, lì", "München, Montag," – at most four words
# that start with a capital letter, and no salutation ("Sehr geehrte Frau Muster, am …")
_PLACE = re.compile(r"^\s*+([^\W\d_][^\n,:;\d]{0,40}),(?:\s*+[^\W\d_]{2,12}\.?,)?\s*+(?:den|der|le|el|il|lì|li|am|a)?\s*+$", re.I)
_SALUTATION = re.compile(r"(?<![^\W\d_])(?:sehr|liebe|lieber|hallo|dear|hello|hi|madame|monsieur|cher|chère|estimad[oa]s?|"
                         r"querid[oa]|gentile|egregi[oa]|caro|cara|gentili)(?![^\W\d_])", re.I)
# Words before a date that make it a due date
_DUE = re.compile(
    _W + r"(?:fällig(?:keit)?(?:sdatum)?|faellig|zahlbar|zahlungsziel|bitte\s+bis|zahlung\s+bis|due(?:\s+date)?|payable|pay\s+by|"
    r"payment\s+(?:due|by)|échéance|echeance|date\s+limite|à\s+payer|a\s+payer|vencimiento|pagadero|pagar\s+antes|"
    r"scadenza|da\s+pagare\s+entro|pagabile|"
    r"(?:zahl\w*|überweis\w*|pay|payer|pagar|pagare|pagamento|paiement|pago)\b[^\n\d]{0,20}(?:bis|by|before|avant|antes|entro))\b[^\n\d]{0,25}$|(?:支払期限|支払期日|お支払い期限|到期日|付款期限|缴费期限)\s*[:：]?\s*$", re.I)
# Words before a date that make it some other date: periods, birth, validity, order, delivery, references, deadlines
_OTHER = re.compile(
    _W + r"(?:(?:leistungs|abrechnungs|liefer|lieferungs|versand|bestell|geburts|buchungs|wert|valuta|eingangs|druck|"
    r"zustell|ablauf|kündigungs|vertrags|anfangs|end|start|beginn)(?:zeitraum|datum)|zeitraum|periode|period|période|periodo|"
    r"geboren|geb\.|date\s+of\s+birth|birth\s*date|birthday|born|né|née|nacimiento|nacido|nacida|nascita|nato|nata|"
    r"gültig|gueltig|valid|expir\w*|valable|validité|válid\w*|valido|validità|scade\w*|"
    r"bestell\w*|order(?:ed)?(?:\s+date)?|commande|pedido|ordine|auftrag(?:s)?|"
    r"(?:schreiben|brief|nachricht|mail|e-mail|anfrage|antrag|angebot)\s+vom|letter\s+(?:of|dated)|"
    r"lettre\s+du|courrier\s+du|carta\s+del|lettera\s+del|offre\s+du|"
    r"liefer\w*|delivery|delivered|livraison|livré|entrega|entregado|consegna|consegnato|geliefert|versand\w*|shipped|"
    r"leistung\w*|service\s+date|"
    r"beginn|start|ende|kündigung\w*|termination|laufzeit|versicherungsbeginn|vertragsbeginn|"
    r"seit|since|ab|desde|dès|depuis|bis(?:\s+(?:zum|spätestens|spaetestens))?|spätestens|spaetestens|until|till|"
    r"jusqu['’]au|avant\s+le|au\s+plus\s+tard|hasta(?:\s+el)?|antes\s+del?|entro\s+il|fino\s+al|non\s+oltre\s+il|"
    r"frist|deadline|stichtag|zum)\b[^\n\d]{0,25}$|(?:生年月日|出生日期|出生|有効期限|有效期|期限|截止|至|まで|から)\s*[:：]?\s*$", re.I)
# Between two dates of a period: "12.03.2025 - 11.04.2025", "vom 1. bis 31. März", "du … au …"
_RANGE = re.compile(r"^\s*+(?:-|–|—|~|～|至|bis(?:\s+zum)?|to|until|till|au|al|hasta(?:\s+el)?|fino\s+al|a|à|から)\s*+$", re.I)
_GAP = 40  # characters between two dates that can still be a period's "bis", "-", "to" …
_NEAR = 200  # characters of a line around a date that are looked at (a long line costs no more than a short one)
MAX_DATES = 5000  # dates taken from one text (a statement with thousands of bookings: the first ones are enough)
WINDOW = 200_000  # characters searched for a due date or a given date (some 60 pages; the whole text took seconds)


@dataclass
class Found:
    """One date in a text. `value` is the date as read; `alternatives` the other readings of a numeric date whose day
    and month could be swapped; `ambiguous` whether the order was a guess."""
    value: date
    start: int
    end: int
    text: str
    ambiguous: bool = False
    alternatives: list[date] = field(default_factory=list)
    kind: str = "date"  # letter | due | other | date
    score: float = 0.0


def _han_number(s: str) -> int:
    """A Chinese numeral up to 31 ("十二" 12, "二十" 20, "三十一" 31) or a year written digit by digit ("二〇二五")."""
    if s.isdigit():
        return int(s)
    digits = {c: i for i, c in enumerate("〇一二三四五六七八九")} | {"○": 0, "零": 0}
    if "十" not in s:
        return int("".join(str(digits[c]) for c in s))
    tens, _, ones = s.partition("十")
    return (digits[tens] if tens else 1) * 10 + (digits[ones] if ones else 0)


def _year(y: str, today: date) -> int:
    n = int(y)
    if len(y) <= 2:
        n += 2000 if 2000 + n <= today.year + 1 else 1900
    return n


def _make(y: int, mo: int, d: int) -> date | None:
    if not 1900 <= y <= 2100:
        return None
    try:
        return date(y, mo, d)
    except ValueError:
        return None


def _numeric(m: re.Match, order: str, sure: bool, today: date) -> Found | None:
    a, sep, b, c = m.group(1), m.group(2), m.group(3), m.group(4)
    if len(a) == 4:  # year first: 2025-03-12, 2025/03/12, 2025. 03. 12.
        if len(c) > 2:
            return None
        v = _make(int(a), int(b), int(c))
        return Found(v, m.start(), m.end(), m.group(0)) if v else None
    if len(a) == 3 or len(c) not in (2, 4):
        return None
    y = _year(c, today)
    dm, md = _make(y, int(b), int(a)), _make(y, int(a), int(b))
    if sep == ".":  # dots: day first everywhere
        return Found(dm, m.start(), m.end(), m.group(0)) if dm else None
    first = md if order == "MDY" else dm
    other = dm if order == "MDY" else md
    if first is None and other is None:
        return None
    if first is None or other is None or first == other:
        v = first or other
        return Found(v, m.start(), m.end(), m.group(0)) if v else None
    return Found(first, m.start(), m.end(), m.group(0), ambiguous=not sure, alternatives=[other])


def find(text: str, order: str = "DMY", sure: bool = False, today: date | None = None, limit: int = SCAN) -> list[Found]:
    """Every date in the first `limit` characters of a text, in the order they occur. `order`: how numeric dates with
    slashes or dashes are read (DMY, MDY or YMD; YMD countries write the year first, so a year-last date there is read
    day first); `sure`: whether that order is known (a country set in the settings) – else such a date whose day and
    month could be swapped is `ambiguous`."""
    today = today or date.today()
    t = unicodedata.normalize("NFKC", (text or "")[:limit])
    out = _scan(t, order, sure, today)
    _classify(t, out, today)
    return out


def _scan(t: str, order: str, sure: bool, today: date) -> list[Found]:
    """The dates of a (normalised) text without their kind, in the order they occur; at most MAX_DATES. Where two
    readings overlap the first pattern wins (eras, 年月日, month names, then numbers)."""
    out: list[Found] = []
    starts: list[int] = []  # the spans taken so far, sorted; they never overlap, so their ends are sorted too
    ends: list[int] = []

    def add(f: Found | None) -> None:
        if f is None:
            return
        i = bisect.bisect_left(starts, f.end)  # of the spans that start before f ends only the last can reach into f
        if i and ends[i - 1] > f.start:
            return
        starts.insert(i, f.start)
        ends.insert(i, f.end)
        out.append(f)

    def matches(rx: re.Pattern):
        for m in rx.finditer(t):
            if len(out) >= MAX_DATES:
                return
            yield m

    for m in matches(_ERA):
        n = 1 if m.group(2) == "元" else int(m.group(2))
        v = _make(ERA_START[m.group(1)] + n, int(m.group(3)), int(m.group(4)))
        add(Found(v, m.start(), m.end(), m.group(0)) if v else None)
    for m in matches(_CJK):
        v = _make(_han_number(m.group(1)), _han_number(m.group(2)), _han_number(m.group(3)))
        add(Found(v, m.start(), m.end(), m.group(0)) if v else None)
    for m in matches(_DAY_MONTH):
        y = m.group(3) or m.group(5)
        v = _make(_year(y, today), MONTHS[m.group(2).lower()], int(m.group(1)))
        add(Found(v, m.start(), m.end(), m.group(0)) if v else None)
    for m in matches(_MONTH_DAY):
        v = _make(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2)))
        add(Found(v, m.start(), m.end(), m.group(0)) if v else None)
    for m in matches(_NUMERIC):
        add(_numeric(m, order, sure, today))
    out.sort(key=lambda f: f.start)
    return out


def _place(prefix: str) -> bool:
    """The text before a date on its line is a place: "Berlin, den", "Paris, le", "Frankfurt am Main,"."""
    m = _PLACE.match(prefix)
    if m is None or _SALUTATION.search(prefix):
        return False
    words = m.group(1).split()
    return len(words) <= 4 and words[0][:1].isupper()


_CONTENT = re.compile(r"[^ \t,]")  # the first thing on a line that is not blank (the line's own newline at the latest)
_LETTERS = re.compile(r"[^\W\d_]{3}")


def _classify(t: str, found: list[Found], today: date) -> None:
    """Set `kind` and `score` of every date from the words before it, its place in the text and its neighbours. Every
    look is bounded (_NEAR, _GAP, 80 characters before), so a long line full of dates costs no more than short ones."""
    lines_before = 0
    pos = 0
    line_start = 0
    lead: dict[int, int] = {}  # line start -> where its first non-blank character is
    for i, f in enumerate(found):
        nl = t.rfind("\n", pos, f.start)
        if nl >= 0:
            line_start = nl + 1
        lines_before += t.count("\n", pos, f.start)
        pos = f.start
        prev_end = found[i - 1].end if i and found[i - 1].end > line_start else line_start
        before = t[max(prev_end, f.start - 80):f.start]
        line_end = t.find("\n", f.end, f.end + _NEAR)
        after = t[f.end:line_end if line_end >= 0 else f.end + _NEAR]
        if line_start not in lead:
            c = _CONTENT.search(t, line_start)
            lead[line_start] = c.start() if c else len(t)
        alone = lead[line_start] >= f.start and not _LETTERS.search(after)
        if not re.search(r"[^\W\d_]", before) and line_start > 0:  # a label in the line above ("Datum\n12.03.2025")
            lo = max(0, line_start - 1 - _NEAR)
            up = t.rfind("\n", lo, line_start - 1)
            if up >= 0 or lo == 0:
                above = t[up + 1:line_start - 1]
                if len(above.strip()) <= 40 and not re.search(r"\d", above):
                    before = above.strip() + " "
        low = before.lower()
        in_range = bool(i and f.start - found[i - 1].end <= _GAP and _RANGE.match(t[found[i - 1].end:f.start])) or \
            bool(i + 1 < len(found) and found[i + 1].start - f.end <= _GAP and _RANGE.match(t[f.end:found[i + 1].start]))
        score = 0.0
        if lines_before < 15 or f.start < 800:
            score += 2  # the header block
        if alone:
            score += 1  # alone on its line (right aligned under the address)
        if in_range:
            f.kind, score = "other", score - 10
        elif _DUE.search(low):
            f.kind, score = "due", score - 10
        elif _OTHER.search(low):
            f.kind, score = "other", score - 10
        elif _LETTER.search(low) or (f.start - line_start <= _NEAR and _place(t[line_start:f.start])):
            f.kind, score = "letter", score + 6
        if f.value > today + timedelta(days=DOC_FUTURE_DAYS):
            score -= 20  # never the date of a letter
        f.score = score - f.start / 100_000  # equal scores: the earlier date


def letter_date(text: str, order: str = "DMY", sure: bool = False, today: date | None = None) -> tuple[date, bool] | None:
    """The date of the letter and whether it is sure (else "check"): None when the text holds no date but due dates and
    dates too far in the future. Unsure: the day and month could be swapped, another date of the head is as likely, or
    the text holds only other dates (a period, a birth date, a reference) – then the likeliest of those."""
    today = today or date.today()
    cands = [f for f in find(text, order, sure, today) if f.kind != "due" and f.value <= today + timedelta(days=DOC_FUTURE_DAYS)]
    if not cands:
        return None
    best = max(cands, key=lambda f: f.score)
    if best.kind == "other":  # only periods, birth dates, references …: the best of them, to be checked
        return best.value, False
    rivals = [f for f in cands if f.value != best.value and f.kind != "other" and f.score > best.score - 0.99]
    return best.value, not best.ambiguous and (best.kind == "letter" or not rivals)


def due_date(text: str, order: str = "DMY", sure: bool = False, today: date | None = None) -> tuple[date, bool] | None:
    """The first date the text calls the due date ("fällig am", "zahlbar bis", "due date", "échéance" …) and whether
    it is sure."""
    f = next((f for f in find(text, order, sure, today, limit=WINDOW) if f.kind == "due"), None)
    return (f.value, not f.ambiguous) if f else None


def occurs(text: str, value: str | date) -> bool:
    """Whether a date (ISO or date) is written in the text in any form read here (any order of day and month)."""
    try:
        v = value if isinstance(value, date) else date.fromisoformat(str(value)[:10])
    except ValueError:
        return False
    t = unicodedata.normalize("NFKC", (text or "")[:WINDOW])
    return any(v == f.value or v in f.alternatives for f in _scan(t, "DMY", False, date.today()))


# --- deadlines beyond the due date (Paperless-AI comparison item 4, 2026-12-28) --------------------------------------
# Words before a date (on its line, or a label on the line above) that make it a deadline of a kind. A payment due date
# stays the document's due date (`due_date`); a letter's own date is none. "check" unless the words are clear and the
# date's reading is sure.
DEADLINE_KINDS = ("notice", "objection", "expiry", "appointment")
_DL_WORDS: dict[str, re.Pattern] = {
    "objection": re.compile(_W + r"(?:widerspruch\w*|einspruch\w*|rechtsbehelf\w*|beschwerdefrist|klagefrist|objection|appeal|"
                                 r"opposition|contestation|recours|réclamation|reclamacion|reclamación|recurso|ricorso|opposizione|"
                                 r"異議申立|不服申立|异议|复议)", re.I),
    "notice": re.compile(_W + r"(?:k(?:ü|ue|u)ndig\w*|k(?:ü|ue)ndbar|notice\s+(?:period|deadline|by)|"
                              r"cancel(?:lation|led|ed)?\s+(?:by|before|deadline|until)|terminat\w*\s+(?:by|until|date)|résili\w*|preaviso|"
                              r"(?:fecha\s+de\s+)?baja\s+(?:hasta|antes)|disdett\w*|recesso|解約|解除|退订)", re.I),
    "expiry": re.compile(_W + r"(?:gültig\s+bis|gueltig\s+bis|gültigkeit|ablauf\w*|läuft\s+(?:\w+\s+){0,3}ab|verfall\w*|verfällt|"
                              r"garantie\w*|gewährleistung\w*|vertragsende|vertragsablauf|laufzeit\s+bis|endet\s+am|befristet\s+bis|"
                              r"valid\s+(?:until|through|thru|till)|expir\w*|warranty|guarantee|valable\s+jusqu|"
                              r"date\s+d['’]expiration|fin\s+de\s+(?:validité|contrat)|válid[oa]\s+hasta|caduc\w*|"
                              r"fin\s+del\s+contrato|valid[oa]\s+fino|scadenza\s+(?:della\s+)?(?:garanzia|carta|documento|contratto)|"
                              r"有効期限|有效期|到期日期|保証期間)", re.I),
    "appointment": re.compile(_W + r"(?:termin(?!ation)\w*|appointment|meeting|besprechung|vorstellungsgespräch|untersuchung|"
                                   r"sprechstunde|vorsprache|anhörung|verhandlung|hearing|rendez-vous|rdv|convocation|cita|"
                                   r"appuntamento|visita|予約|预约|面谈)", re.I),
}
_DL_NOT = re.compile(_W + r"(?:zahlungstermin|zahl\w*|überweis\w*|fällig\w*|due|payment|paiement|pago|pagamento|"
                          r"geboren|geb\.|birth|naissance|nacimiento|nascita|ausgestellt|issued|erstellt)", re.I)
# The word after the date, in its sentence: "wenn Sie ihn nicht bis zum 31.01.2027 kündigen", "bis 15.02. widersprechen"
_DL_BY = re.compile(_W + r"(?:bis|vor|spätestens|spaetestens|by|before|until)\b[^.!?\n]{0,24}$", re.I)
_DL_AFTER = {"notice": re.compile(_W + r"(?:ge)?k(?:ü|ue|u)ndig(?:en|t|st|ung)?\b|" + _W + r"cancel(?:led|ed)?\b", re.I),
             "objection": re.compile(_W + r"(?:widersprechen|widersprochen|widerspruch|einspruch)\b", re.I)}
# A time right after the date ("um 10:30 Uhr", "at 2:15 pm", "à 14h30", "alle 9:00", "a las 10:00")
_TIME = re.compile(r"^[\s,;-]{0,3}(?:(?:um|at|à|a\s+las|alle|ore|von|from|ab|de|dès|desde|dalle)\s*+)?"
                   r"(\d{1,2})(?:\s*[:.h]\s*(\d{2}))?\s*(uhr|h\b|am\b|pm\b|a\.m\.|p\.m\.|時|点)?", re.I)
_REL_UNITS = {"tag": "d", "tage": "d", "tagen": "d", "day": "d", "days": "d", "jour": "d", "jours": "d", "día": "d", "días": "d",
              "dias": "d", "giorno": "d", "giorni": "d", "woche": "w", "wochen": "w", "week": "w", "weeks": "w", "semaine": "w",
              "semaines": "w", "semana": "w", "semanas": "w", "settimana": "w", "settimane": "w", "monat": "m", "monats": "m",
              "monaten": "m", "month": "m", "months": "m", "mois": "m", "mes": "m", "meses": "m", "mese": "m", "mesi": "m"}
_REL_NUM = {"einem": 1, "eines": 1, "einer": 1, "ein": 1, "one": 1, "a": 1, "un": 1, "une": 1, "uno": 1, "una": 1, "zwei": 2, "two": 2,
            "deux": 2, "dos": 2, "due": 2, "drei": 3, "three": 3, "trois": 3, "tres": 3, "tre": 3, "vier": 4, "four": 4, "vierzehn": 14,
            "fourteen": 14, "sechs": 6, "six": 6}
_REL = re.compile(r"(?:innerhalb|binnen|within|dans\s+(?:un\s+)?délai\s+de|dans\s+les|dentro\s+de|en\s+un\s+plazo\s+de|entro)\s+"
                  r"(?:von\s+|de\s+|di\s+)?(\d{1,3}|" + "|".join(_REL_NUM) + r")\s+(" + "|".join(_REL_UNITS) + r")\b", re.I)
# the look ahead for a blank line stays on the next line: over a run of blank lines it would read the rest each time
_SENTENCE = re.compile(r"[^.!?\n]*(?:\n(?![^\S\n]*\n)[^.!?\n]*){0,3}[.!?]?")


def _add_months(d: date, n: int) -> date:
    y, mo = divmod(d.month - 1 + n, 12)
    y += d.year
    last = [31, 29 if y % 4 == 0 and (y % 100 != 0 or y % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mo]
    return date(y, mo + 1, min(d.day, last))


def _snippet(t: str, start: int, end: int) -> str:
    # at most this much around the date: a text can be one line with thousands of dates
    a = max(t.rfind("\n", 0, start) + 1, start - 400)
    b = t.find("\n", end, end + 400)
    line = " ".join(t[a:b if b >= 0 else end + 400].split())
    if not re.search(r"[^\W\d_]{3}", line) and a > 1:  # the date alone on its line: with its label above
        up = max(t.rfind("\n", 0, a - 1) + 1, a - 401)
        line = " ".join(t[up:a - 1].split()) + " " + line
    return line[:240]


def _time_after(t: str, end: int) -> str | None:
    m = _TIME.match(t[end:end + 40])
    if not m or (m.group(2) is None and not m.group(3)):
        return None  # a bare number after a date is no time
    h, mi = int(m.group(1)), int(m.group(2) or 0)
    suffix = (m.group(3) or "").lower().replace(".", "")
    if suffix in ("pm",) and h < 12:
        h += 12
    if suffix in ("am",) and h == 12:
        h = 0
    return f"{h:02d}:{mi:02d}" if 0 <= h <= 23 and 0 <= mi <= 59 else None


def deadlines(text: str, order: str = "DMY", sure: bool = False, today: date | None = None,
              letter: date | None = None) -> list[dict]:
    """Deadlines and appointments a text names, by rules: {kind (notice | objection | expiry | appointment), day, time
    ("HH:MM" or None), text (the line it stands on), check (found | check)}, at most one per kind, day and time, only from
    `today` on. `letter`: the letter's date, for periods counted from it ("innerhalb eines Monats" → letter + 1 month,
    always "check")."""
    today = today or date.today()
    t = unicodedata.normalize("NFKC", (text or "")[:WINDOW])
    found = find(t, order, sure, today, limit=WINDOW)
    out: dict[tuple, dict] = {}

    def add(kind: str, day: date, time: str | None, snippet: str, ok: bool) -> None:
        if day < today:
            return
        key = (kind, day, time)
        if key not in out or (ok and out[key]["check"] == "check"):
            out[key] = {"kind": kind, "day": day, "time": time, "text": snippet, "check": "found" if ok else "check"}

    prev_end = 0
    for f in found:
        start_after, prev_end = prev_end, f.end
        if f.kind in ("due", "letter"):
            continue
        a = t.rfind("\n", 0, f.start) + 1
        before = t[max(a, start_after, f.start - 120):f.start]
        if not re.search(r"[^\W\d_]{3}", before) and a > 1:  # a label on the line above ("Gültig bis\n31.12.2027")
            up = t.rfind("\n", 0, a - 1) + 1
            before = t[up:a - 1][-120:] + " "
        if _DL_NOT.search(before[-60:]):
            continue
        kind = next((k for k in ("objection", "notice", "expiry", "appointment") if _DL_WORDS[k].search(before)), None)
        if kind is None and _DL_BY.search(" ".join(t[max(start_after, f.start - 40):f.start].split()) + " "):
            rest = re.split(r"[.!?;]|\n\s*\n", t[f.end:f.end + 120], maxsplit=1)[0]
            kind = next((k for k, words in _DL_AFTER.items() if words.search(rest)), None)
        if kind is None:
            continue
        time = _time_after(t, f.end)
        add(kind, f.value, time, _snippet(t, f.start, f.end), not f.ambiguous)
    # a period counted from the letter: "Gegen diesen Bescheid kann innerhalb eines Monats nach Bekanntgabe Einspruch …"
    base = letter or (letter_date(t, order, sure, today) or (None,))[0]
    if base is not None:
        for sm in _SENTENCE.finditer(t[:WINDOW]):
            sentence = sm.group(0)
            if len(sentence) < 12 or not (rel := _REL.search(sentence)):
                continue
            kind = "objection" if _DL_WORDS["objection"].search(sentence) else "notice" if _DL_WORDS["notice"].search(sentence) else None
            if kind is None:
                continue
            raw = rel.group(1).lower()
            n = int(raw) if raw.isdigit() else _REL_NUM.get(raw, 0)
            unit = _REL_UNITS[rel.group(2).lower()]
            if not 0 < n <= 365:
                continue
            day = base + timedelta(days=n) if unit == "d" else base + timedelta(weeks=n) if unit == "w" else _add_months(base, n)
            add(kind, day, None, " ".join(sentence.split())[:240], False)
    return sorted(out.values(), key=lambda x: (x["day"], x["time"] or "", x["kind"]))
