"""Mails as text: RFC 822 files (.eml, Python's `email`) and Outlook messages (.msg, read from their compound file with
cfb.py after Microsoft's open specification [MS-OXMSG]). Top-10 #5 of the Paperless comparison (owner 2026-12-13).

`read(data, filename)` gives what reading.read gives (text, source "mail", notes) plus `fields` (From, To, Cc, Date,
Subject, the attachments' names) and `mail` – the readable view the app shows: the headers, the body as plain text and
the attachments (name, type, size). An HTML body becomes plain text here; nothing of it is shown as HTML, so a mail
can neither run a script nor load anything from outside. Attachments are listed, not stored: a mailbox stores them as
documents of their own (mail.py). Runs where files from outside are read (the sandbox, if set up).
"""
import codecs
import email
import re
import struct
from datetime import datetime, timedelta, timezone
from email import policy
from email.message import EmailMessage
from email.utils import getaddresses, parsedate_to_datetime
from html.parser import HTMLParser

from . import cfb

MAX_BODY = 500_000
MAX_ATTACHMENTS = 200
_BLOCK = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table", "blockquote", "pre", "hr", "section", "article",
          "header", "footer", "ul", "ol", "dl", "dt", "dd", "address"}
_SKIP = {"script", "style", "head", "title", "noscript", "template", "svg", "object", "iframe", "xml"}


class _Text(HTMLParser):
    """HTML to plain text: block elements end a line, list items get a bullet, cells a tab, a link keeps its address
    after the text (as text, never as a link), an image only its alt text. Scripts, styles and the head are left out."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.skip = 0
        self.href: list[str | None] = []
        self.size = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in _SKIP:
            self.skip += 1
            return
        if self.skip:
            return
        if tag in _BLOCK:
            self.out.append("\n")
        if tag == "li":
            self.out.append("• ")
        elif tag in ("td", "th"):
            self.out.append("\t")
        elif tag == "img" and a.get("alt"):
            self.out.append(f"[{a['alt']}]")
        if tag == "a":
            self.href.append(a.get("href"))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag == "a":
            self.href.pop()

    def handle_endtag(self, tag):
        if tag in _SKIP:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip:
            return
        if tag == "a" and self.href:
            href = self.href.pop()
            text = "".join(self.out[-20:])
            if href and re.match(r"(?:https?|mailto):", href, re.I) and href.split(":", 1)[-1].strip("/") not in text:
                self.out.append(f" <{href.removeprefix('mailto:')}>")
        if tag in _BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip and self.size < MAX_BODY:
            data = re.sub(r"\s+", " ", data)  # in HTML a line break in the source is a space
            self.out.append(data)
            self.size += len(data)


def html_to_text(markup: str) -> str:
    p = _Text()
    try:
        p.feed(markup[:4 * MAX_BODY])
        p.close()
    except Exception:  # noqa: BLE001  broken markup: what was read so far
        pass
    text = "".join(p.out).replace("\xa0", " ")
    # blanks around line breaks go line by line: a regex over the whole text was quadratic on a long run of tabs (one per
    # table cell) without a line break (fable review 6b, 2d: 640 kB of <td> took 21 s)
    text = "\n".join(line.strip(" \t\r\f\v") for line in re.sub(r"[ \f\v\r]+", " ", text).split("\n"))
    return re.sub(r"\n{3,}", "\n\n", text).strip()[:MAX_BODY]


def _addresses(values: list[str]) -> str:
    out = []
    for name, addr in getaddresses([v for v in values if v]):
        out.append(f"{name} <{addr}>" if name and addr else name or addr)
    return ", ".join(x for x in out if x)


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    try:
        d = parsedate_to_datetime(value)
    except (TypeError, ValueError, IndexError):
        return None
    return d.isoformat() if d else None


def _view(subject: str, sender: str, to: str, cc: str, when: str | None, body: str, kind: str, attachments: list[dict],
          notes: list[str], fmt: str) -> dict:
    fields = {"mail_from": sender, "mail_to": to, "mail_cc": cc, "mail_date": when, "mail_subject": subject,
              "mail_attachments": ", ".join(a["name"] for a in attachments)}
    fields = {k: v[:1000] for k, v in fields.items() if v}
    head = [("From", sender), ("To", to), ("Cc", cc), ("Date", when.replace("T", " ")[:16] if when else ""), ("Subject", subject)]
    text = "\n".join(f"{k}: {v}" for k, v in head if v) + "\n\n" + body
    if attachments:
        text += "\n\nAttachments: " + ", ".join(a["name"] for a in attachments)
    view = {"format": fmt, "subject": subject or None, "sender": sender or None, "to": to or None, "cc": cc or None, "date": when,
            "body": body, "body_kind": kind, "attachments": attachments}
    return {"text": text.strip()[:MAX_BODY], "source": "mail", "pages": None, "notes": notes, "fields": fields, "mail": view}


# --- RFC 822 ---------------------------------------------------------------------------------------------------------

def _content(part: EmailMessage) -> str:
    try:
        return str(part.get_content())
    except (LookupError, ValueError, AssertionError, KeyError):  # unknown charset or a broken transfer encoding
        raw = part.get_payload(decode=True)
        return raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else ""


def read_eml(data: bytes) -> dict:
    msg = email.message_from_bytes(data, policy=policy.default)
    if not isinstance(msg, EmailMessage):  # pragma: no cover - policy.default always gives one
        raise ValueError("not a mail")
    notes: list[str] = []
    kind, body = "plain", ""
    part = msg.get_body(preferencelist=("plain", "html"))
    if part is not None:
        kind = "html" if part.get_content_type() == "text/html" else "plain"
        text = _content(part)  # type: ignore[arg-type]
        body = html_to_text(text) if kind == "html" else text.replace("\r\n", "\n").strip()[:MAX_BODY]
    attachments: list[dict] = []
    for i, att in enumerate(msg.iter_attachments(), 1):
        if len(attachments) >= MAX_ATTACHMENTS:
            notes.append(f"More than {MAX_ATTACHMENTS} attachments; the rest are not listed.")
            break
        payload = att.get_payload(decode=True)
        attachments.append({"name": (att.get_filename() or f"attachment{i}")[:255], "content_type": att.get_content_type(),
                            "size": len(payload) if isinstance(payload, bytes) else 0})
    subject = str(msg.get("Subject") or "").strip()
    return _view(subject, _addresses([str(msg.get("From") or "")]), _addresses([str(x) for x in msg.get_all("To") or []]),
                 _addresses([str(x) for x in msg.get_all("Cc") or []]), _iso(str(msg.get("Date") or "")), body, kind,
                 attachments, notes, "eml")


def looks_like_mail(data: bytes) -> bool:
    """An RFC 822 message without the .eml ending: header lines first, among them From and a Date, Subject or Received."""
    head = data[:4096].split(b"\r\n\r\n", 1)[0].split(b"\n\n", 1)[0]
    names = {m.lower() for m in re.findall(rb"^([A-Za-z][A-Za-z0-9-]{1,40}):", head, re.M)}
    return b"from" in names and bool(names & {b"date", b"subject", b"received", b"message-id"}) and \
        bool(re.match(rb"[A-Za-z][A-Za-z0-9-]{1,40}:", data[:64]))


# --- Outlook (.msg) --------------------------------------------------------------------------------------------------

PT_UNICODE, PT_STRING8, PT_BINARY, PT_SYSTIME, PT_LONG = 0x001F, 0x001E, 0x0102, 0x0040, 0x0003
PR_SUBJECT, PR_BODY, PR_HTML, PR_RTF = 0x0037, 0x1000, 0x1013, 0x1009
PR_SENDER_NAME, PR_SENDER_EMAIL, PR_SENDER_SMTP, PR_SENT_REPR_NAME, PR_SENT_REPR_EMAIL = 0x0C1A, 0x0C1F, 0x5D01, 0x0042, 0x0065
PR_DISPLAY_TO, PR_DISPLAY_CC, PR_HEADERS, PR_SUBMIT_TIME, PR_DELIVERY_TIME = 0x0E04, 0x0E03, 0x007D, 0x0039, 0x0E06
PR_CODEPAGE, PR_INTERNET_CPID = 0x3FFD, 0x3FDE
PR_ATTACH_LONG_FILENAME, PR_ATTACH_FILENAME, PR_DISPLAY_NAME, PR_ATTACH_MIME, PR_ATTACH_DATA = 0x3707, 0x3704, 0x3001, 0x370E, 0x3701
PR_SMTP_ADDRESS, PR_EMAIL_ADDRESS, PR_RECIPIENT_TYPE = 0x39FE, 0x3003, 0x0C15


class _Msg:
    def __init__(self, f: cfb.CompoundFile, prefix: str = ""):
        self.f, self.prefix = f, prefix
        self.fixed = self._fixed(prefix + "__properties_version1.0", 32 if not prefix else 8)
        cp = self.fixed.get(PR_INTERNET_CPID) or self.fixed.get(PR_CODEPAGE)
        self.codepage = f"cp{cp}" if isinstance(cp, int) and cp not in (1200, 65001) else ("utf-8" if cp == 65001 else "cp1252")
        try:
            codecs.lookup(self.codepage)
        except LookupError:  # a code page Python has no codec for (fable review 6b, 3b: 99999 crashed the HTML body)
            self.codepage = "cp1252"

    def _fixed(self, path: str, header: int) -> dict[int, object]:
        """The fixed-length properties (numbers, times) of a message, attachment or recipient."""
        out: dict[int, object] = {}
        if not self.f.exists(path):
            return out
        raw = self.f.read(path)
        for off in range(header, len(raw) - 15, 16):
            tag, _flags, value = struct.unpack_from("<II8s", raw, off)
            kind, pid = tag & 0xFFFF, tag >> 16
            if kind == PT_LONG:
                out[pid] = struct.unpack_from("<i", value)[0]
            elif kind == PT_SYSTIME:
                ticks = struct.unpack_from("<Q", value)[0]
                if 0 < ticks < 2_650_467_743_990_000_000:  # before the year 9999
                    out[pid] = datetime(1601, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=ticks // 10)
        return out

    def string(self, pid: int) -> str:
        for kind, enc in ((PT_UNICODE, "utf-16-le"), (PT_STRING8, self.codepage)):
            path = f"{self.prefix}__substg1.0_{pid:04X}{kind:04X}"
            if self.f.exists(path):
                try:
                    return self.f.read(path).decode(enc, errors="replace").rstrip("\0")
                except LookupError:
                    return self.f.read(path).decode("cp1252", errors="replace").rstrip("\0")
        return ""

    def binary(self, pid: int) -> bytes | None:
        path = f"{self.prefix}__substg1.0_{pid:04X}{PT_BINARY:04X}"
        return self.f.read(path) if self.f.exists(path) else None


def decompress_rtf(data: bytes) -> bytes:
    """Compressed RTF (LZFu, [MS-OXRTFCP]) as raw RTF. ValueError when the data are not compressed RTF."""
    if len(data) < 16:
        raise ValueError("short")
    comp_size, raw_size, magic = struct.unpack_from("<III", data, 0)
    if magic == 0x414C454D:  # "MELA": stored without compression
        return data[16:16 + raw_size]
    if magic != 0x75465A4C:  # "LZFu"
        raise ValueError("not compressed RTF")
    dictionary = bytearray(b"{\\rtf1\\ansi\\mac\\deff0\\deftab720{\\fonttbl;}{\\f0\\fnil \\froman \\fswiss \\fmodern \\fscript "
                           b"\\fdecor MS Sans SerifSymbolArialTimes New RomanCourier{\\colortbl\\red0\\green0\\blue0\r\n\\par "
                           b"\\pard\\plain\\f0\\fs20\\b\\i\\u\\tab\\tx")
    dictionary = dictionary.ljust(4096, b"\0")
    pos, out = 207, bytearray()
    src, end = 16, min(len(data), comp_size + 4)
    limit = min(raw_size, cfb.MAX_STREAM)
    while src < end and len(out) < limit:
        flags = data[src]
        src += 1
        for bit in range(8):
            if src >= end or len(out) >= limit:
                break
            if flags & (1 << bit):
                if src + 1 >= end:
                    break
                ref = (data[src] << 8) | data[src + 1]
                src += 2
                offset, length = ref >> 4, (ref & 0xF) + 2
                if offset == pos:
                    return bytes(out)
                for k in range(length):
                    c = dictionary[(offset + k) % 4096]
                    out.append(c)
                    dictionary[pos] = c
                    pos = (pos + 1) % 4096
            else:
                c = data[src]
                src += 1
                out.append(c)
                dictionary[pos] = c
                pos = (pos + 1) % 4096
    return bytes(out)


_RTF_TOKEN = re.compile(rb"\\([a-zA-Z]{1,32})(-?\d{1,10})? ?|\\'([0-9a-fA-F]{2})|\\(.)|([{}])|([^\\{}\r\n]+)|[\r\n]+", re.S)
_RTF_SKIP = {b"fonttbl", b"colortbl", b"stylesheet", b"info", b"pict", b"object", b"header", b"footer", b"listtable",
             b"listoverridetable", b"rsidtbl", b"generator", b"xmlnstbl", b"themedata", b"datastore", b"latentstyles", b"mmathPr"}


def rtf_to_text(rtf: bytes, codepage: str = "cp1252") -> tuple[str, bool]:
    """Plain text of an RTF body and whether it is Outlook's wrapper around an HTML mail (\\fromhtml): then the text is
    the HTML put together again (from the \\htmltag groups and the text outside \\htmlrtf), to be read as HTML."""
    from_html = b"\\fromhtml" in rtf[:4000]
    if (cpg := re.search(rb"\\ansicpg(\d{3,5})", rtf[:4000])):  # the RTF's own code page for \\'hh, not the message's
        codepage = f"cp{int(cpg.group(1))}"
    elif codepage.lower().replace("-", "") in ("utf8", "cp65001"):
        codepage = "cp1252"
    try:
        "".encode(codepage)
    except LookupError:
        codepage = "cp1252"
    out: list[str] = []
    raw = bytearray()
    # per group: skip (a destination that is no text), html (inside an \\htmltag group), quiet (\\htmlrtf: RTF-only text)
    skip, html_group, quiet, uc = False, False, False, 1
    stack: list[tuple[bool, bool, bool, int]] = []
    star, pending = False, 0

    def put(t: str) -> None:
        if raw:
            out.append(raw.decode(codepage, errors="replace"))
            raw.clear()
        out.append(t)

    def visible() -> bool:
        return not skip and (html_group or not quiet)

    for m in _RTF_TOKEN.finditer(rtf[:cfb.MAX_STREAM]):
        word, arg, hexa, sym, brace, text = m.groups()
        if brace is not None:
            if brace == b"{":
                stack.append((skip, html_group, quiet, uc))
            elif stack:
                skip, html_group, quiet, uc = stack.pop()
            star, pending = False, 0
            continue
        if word is not None:
            if star:
                star = False
                if word == b"htmltag" and from_html and not skip:
                    html_group = True
                else:
                    skip = True
                continue
            if word in _RTF_SKIP:
                skip = True
            elif word == b"htmlrtf":
                quiet = arg != b"0"
            elif word == b"uc" and arg:
                uc = max(0, int(arg))
            elif word == b"u" and arg:
                code = int(arg) % 65536
                if visible():
                    put(chr(code))
                pending = uc
            elif word in (b"par", b"line") and visible():
                put("\n")
            elif word == b"tab" and visible():
                put("\t")
            continue
        if sym is not None:
            if sym == b"*":
                star = True
            elif sym in (b"\\", b"{", b"}") and visible():
                raw.extend(sym)
            elif sym == b"~" and visible():
                put("\xa0")
            continue
        if hexa is not None:
            if pending:
                pending -= 1
            elif visible():
                raw.append(int(hexa, 16))
            continue
        if text is not None:
            if pending:
                cut = min(pending, len(text))
                text, pending = text[cut:], pending - cut
            if text and visible():
                raw.extend(text)
    put("")
    return "".join(out), from_html


def _recipients(f: cfb.CompoundFile, prefix: str) -> tuple[str, str]:
    to: list[str] = []
    cc: list[str] = []
    for storage in f.storages(prefix):
        if not storage[len(prefix):].startswith("__recip_version1.0_"):
            continue
        r = _Msg(f, storage)
        name, addr = r.string(PR_DISPLAY_NAME), r.string(PR_SMTP_ADDRESS) or r.string(PR_EMAIL_ADDRESS)
        if addr and (len(addr) > 320 or not re.fullmatch(r"[^@\s]+@[^@\s]+", addr)):
            addr = ""  # an Exchange address (/O=…/CN=…) says nothing to a person
        one = f"{name} <{addr}>" if name and addr and name != addr else name or addr
        (cc if r.fixed.get(PR_RECIPIENT_TYPE) == 2 else to if r.fixed.get(PR_RECIPIENT_TYPE, 1) == 1 else []).append(one)
    return ", ".join(x for x in to if x), ", ".join(x for x in cc if x)


def read_msg(data: bytes) -> dict:
    f = cfb.CompoundFile(data)
    if not any(p.startswith("__substg1.0_") for p in f.paths):
        raise ValueError("not an Outlook message")
    m = _Msg(f)
    notes: list[str] = []
    headers = m.string(PR_HEADERS)
    parsed = email.message_from_string(headers, policy=policy.default) if headers else None
    subject = m.string(PR_SUBJECT).strip() or (str(parsed.get("Subject") or "").strip() if parsed else "")
    sender_addr = m.string(PR_SENDER_SMTP) or m.string(PR_SENDER_EMAIL) or m.string(PR_SENT_REPR_EMAIL)
    if sender_addr and "@" not in sender_addr:
        sender_addr = ""
    sender_name = m.string(PR_SENDER_NAME) or m.string(PR_SENT_REPR_NAME)
    sender = _addresses([str(parsed.get("From") or "")]) if parsed and parsed.get("From") else \
        (f"{sender_name} <{sender_addr}>" if sender_name and sender_addr and sender_name != sender_addr else sender_name or sender_addr)
    to, cc = _recipients(f, "")
    if parsed is not None:
        to = _addresses([str(x) for x in parsed.get_all("To") or []]) or to
        cc = _addresses([str(x) for x in parsed.get_all("Cc") or []]) or cc
    to = to or m.string(PR_DISPLAY_TO)
    cc = cc or m.string(PR_DISPLAY_CC)
    when_dt = m.fixed.get(PR_SUBMIT_TIME) or m.fixed.get(PR_DELIVERY_TIME)
    when = when_dt.isoformat() if isinstance(when_dt, datetime) else (_iso(str(parsed.get("Date") or "")) if parsed else None)
    body, kind = m.string(PR_BODY).replace("\r\n", "\n").strip(), "plain"
    if not body:
        markup = m.binary(PR_HTML)
        markup_text = markup.decode(m.codepage, errors="replace") if markup else m.string(PR_HTML)
        if markup_text:
            body, kind = html_to_text(markup_text), "html"
    if not body and (rtf := m.binary(PR_RTF)):
        try:
            text, from_html = rtf_to_text(decompress_rtf(rtf), m.codepage)
            body, kind = (html_to_text(text), "html") if from_html else (re.sub(r"\n{3,}", "\n\n", text).strip(), "rtf")
        except (ValueError, IndexError, struct.error) as exc:
            notes.append(f"The body (compressed RTF) could not be read: {exc}")
    attachments: list[dict] = []
    for storage in f.storages(""):
        if not storage.startswith("__attach_version1.0_"):
            continue
        if len(attachments) >= MAX_ATTACHMENTS:
            notes.append(f"More than {MAX_ATTACHMENTS} attachments; the rest are not listed.")
            break
        a = _Msg(f, storage)
        name = a.string(PR_ATTACH_LONG_FILENAME) or a.string(PR_ATTACH_FILENAME) or a.string(PR_DISPLAY_NAME) or f"attachment{len(attachments) + 1}"
        data_path = f"{storage}__substg1.0_{PR_ATTACH_DATA:04X}{PT_BINARY:04X}"
        embedded = f.exists(f"{storage}__substg1.0_{PR_ATTACH_DATA:04X}000D/")
        attachments.append({"name": name[:255], "content_type": "message/rfc822" if embedded else (a.string(PR_ATTACH_MIME) or "application/octet-stream"),
                            "size": f.size(data_path) if f.exists(data_path) else 0})
    return _view(subject, sender, to, cc, when, body[:MAX_BODY], kind, attachments, notes, "msg")


def msg_parts(data: bytes, limit: int) -> dict:
    """The attachments of an Outlook message as files, for a mail forwarded as an attachment (mailparts.py): {subject,
    sender, attachments: [{name, content_type, data (base64)}], dropped: [why]}. Attached messages inside it are not
    taken apart (one level); larger than `limit` bytes are named in `dropped`. ValueError: no Outlook message."""
    import base64
    f = cfb.CompoundFile(data)
    if not any(p.startswith("__substg1.0_") for p in f.paths):
        raise ValueError("not an Outlook message")
    view = read_msg(data)["mail"]
    out: list[dict] = []
    dropped: list[str] = []
    # Honest attachments fit into their message: all of them together get at most its size, and two attachments whose
    # data starts at the same sector are one (fable review 6b, 6: 200 entries on one 1 MB chain gave 200 MB of files)
    budget = len(data)
    starts: set[tuple[bool, int]] = set()
    for storage in f.storages(""):
        if not storage.startswith("__attach_version1.0_"):
            continue
        if len(out) >= MAX_ATTACHMENTS:
            dropped.append(f"more than {MAX_ATTACHMENTS} attachments")
            break
        a = _Msg(f, storage)
        name = (a.string(PR_ATTACH_LONG_FILENAME) or a.string(PR_ATTACH_FILENAME) or a.string(PR_DISPLAY_NAME) or f"attachment{len(out) + 1}")[:255]
        path = f"{storage}__substg1.0_{PR_ATTACH_DATA:04X}{PT_BINARY:04X}"
        if not f.exists(path):  # an attached message (a storage, not a stream) or a link: listed in the mail view only
            continue
        size = f.size(path)
        if size > limit:
            dropped.append(f"{name}: larger than {limit // 2**20} MB")
            continue
        if size > budget:
            dropped.append(f"{name}: the attachments are larger than the message itself")
            continue
        start = f.start(path)
        if size and start in starts:
            dropped.append(f"{name}: its data is that of another attachment")
            continue
        starts.add(start)
        budget -= size
        out.append({"name": name, "content_type": a.string(PR_ATTACH_MIME) or "application/octet-stream",
                    "data": base64.b64encode(f.read(path)).decode()})
    return {"subject": view.get("subject") or "", "sender": view.get("sender") or "", "attachments": out, "dropped": dropped}


def is_msg(data: bytes) -> bool:
    return data[:8] == cfb.SIGNATURE


def read(data: bytes, filename: str) -> dict:
    """A mail file as reading.read gives it, plus `fields` and `mail` (see the module text)."""
    if is_msg(data):
        return read_msg(data)
    return read_eml(data)

