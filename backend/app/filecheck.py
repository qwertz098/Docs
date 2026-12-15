"""Taken from MiniERP (backend/app/services/filecheck.py, same owner) for the Docs core.

Sicherheitsprüfung für Dateien von außen (Uploads, Mailanhänge, Webabrufe), bevor sie gelesen oder abgelegt werden.

Die Prüfung liest nur Bytes (Dateianfang, Schlüsselwörter, Inhaltsverzeichnis von ZIP-Archiven) und parst nichts mit
großen Bibliotheken; das eigentliche Lesen (PDF-Text, Bilder, XML) kommt erst nach einem sauberen Ergebnis.
Optional scannt ClamAV (clamd über TCP, CLAMAV_HOST). Ergebnis:
- clean: ablegen und weiterverarbeiten
- suspicious: in die Quarantäne, ein Administrator gibt frei oder verwirft
- rejected: gar nicht annehmen (ausführbare Dateien, Virenfund, Archivbombe)
"""
import io
import re
import socket
import struct
import zipfile
import zlib
from dataclasses import dataclass, field

from .config import settings
from .i18n import tr

CLEAN, SUSPICIOUS, REJECTED = "clean", "suspicious", "rejected"
_RANK = {CLEAN: 0, SUSPICIOUS: 1, REJECTED: 2}

# Endungen, die nie angenommen werden (ausführbar oder Skript), unabhängig vom Inhalt
BLOCKED_EXT = {
    "exe", "com", "scr", "pif", "bat", "cmd", "ps1", "psm1", "vbs", "vbe", "js", "jse", "wsf", "wsh", "hta", "lnk", "msi",
    "msp", "dll", "cpl", "jar", "sh", "app", "reg", "scf", "iso", "img", "vhd", "vhdx", "appx", "msix", "application", "gadget",
}
# Endungen, deren Inhalt nicht geprüft werden kann, die aber im Betrieb vorkommen (CAD, Text, Daten)
KNOWN_EXT = {
    "pdf", "png", "jpg", "jpeg", "gif", "webp", "tif", "tiff", "bmp", "heic", "heif",
    "txt", "csv", "md", "xml", "json", "yaml", "yml", "eml", "msg",
    "docx", "xlsx", "pptx", "odt", "ods", "odp", "doc", "xls", "ppt", "rtf",
    "zip", "step", "stp", "igs", "iges", "dxf", "dwg", "stl", "x_t", "sat", "3mf",
}
MACRO_EXT = {"docm", "xlsm", "pptm", "dotm", "xltm", "potm", "xlsb"}

# Media types of the KNOWN_EXT files, for the share menu of the phone (Web Share Target `accept`). Android matches a
# shared file by its media type; the extensions are listed too for apps that send a generic type. Files with macros,
# web pages and unknown types are not offered (they would only land in the quarantine); programs never.
SHARE_MIME: dict[str, tuple[str, ...]] = {
    "pdf": ("application/pdf",), "png": ("image/png",), "jpg": ("image/jpeg",), "jpeg": ("image/jpeg",), "gif": ("image/gif",),
    "webp": ("image/webp",), "tif": ("image/tiff",), "tiff": ("image/tiff",), "bmp": ("image/bmp",), "heic": ("image/heic",),
    "heif": ("image/heif",), "txt": ("text/plain",), "csv": ("text/csv",), "md": ("text/markdown",),
    "xml": ("application/xml", "text/xml"), "json": ("application/json",), "yaml": ("application/yaml",), "yml": ("application/yaml",),
    "eml": ("message/rfc822",), "msg": ("application/vnd.ms-outlook",),
    "docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document",),
    "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",),
    "pptx": ("application/vnd.openxmlformats-officedocument.presentationml.presentation",),
    "odt": ("application/vnd.oasis.opendocument.text",), "ods": ("application/vnd.oasis.opendocument.spreadsheet",),
    "odp": ("application/vnd.oasis.opendocument.presentation",), "doc": ("application/msword",), "xls": ("application/vnd.ms-excel",),
    "ppt": ("application/vnd.ms-powerpoint",), "rtf": ("application/rtf", "text/rtf"), "zip": ("application/zip",),
    "step": ("model/step",), "stp": ("model/step",), "igs": ("model/iges",), "iges": ("model/iges",), "dxf": ("image/vnd.dxf",),
    "dwg": ("image/vnd.dwg",), "stl": ("model/stl",), "x_t": (), "sat": (), "3mf": ("model/3mf",),
}


def share_accept() -> list[str]:
    """What the share menu offers to Docs: the media types and extensions of the files Docs stores without a doubt
    (KNOWN_EXT). The web app's manifest has the same list (frontend/share-accept.json, checked by a test)."""
    mimes = sorted({t for ext in KNOWN_EXT for t in SHARE_MIME.get(ext, ())})
    return mimes + sorted(f".{ext}" for ext in KNOWN_EXT)

ZIP_MAX_ENTRIES = 2000
ZIP_MAX_TOTAL = 500 * 1024 * 1024  # entpackte Größe insgesamt
ZIP_MAX_RATIO = 200  # entpackt : gepackt je Eintrag


@dataclass
class CheckResult:
    status: str = CLEAN
    kind: str = "unknown"  # erkannter Inhalt (pdf, png, zip, ooxml, ole, text, ...)
    findings: list[str] = field(default_factory=list)  # alle Befunde, auch reine Hinweise
    reasons: list[str] = field(default_factory=list)  # nur die Befunde, die das Ergebnis verschärft haben
    scanner: str | None = None  # z. B. "ClamAV 1.4.1/27000" oder None, wenn nicht gescannt
    # A web page held only for its possible script content: with a renderer it is stored as a PDF instead (render.py)
    web_page: bool = False
    # The PDF the renderer made of it, and that PDF's own check (filing.check_file; never serialised)
    rendered: tuple | None = field(default=None, repr=False, compare=False)

    def raise_to(self, status: str, finding: str) -> None:
        self.findings.append(finding)
        self.reasons.append(finding)
        if _RANK[status] > _RANK[self.status]:
            self.status = status

    def as_dict(self) -> dict:
        return {"status": self.status, "kind": self.kind, "findings": list(self.findings), "reasons": list(self.reasons), "scanner": self.scanner,
                **({"web_page": True} if self.web_page else {})}


def _ext(filename: str) -> str:
    name = (filename or "").lower().rsplit("/", 1)[-1]
    return name.rsplit(".", 1)[-1] if "." in name else ""


def sniff(data: bytes) -> str:
    """Inhaltsart aus den ersten Bytes, nicht aus Endung oder angegebenem Typ."""
    head = data[:16]
    if head.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):  # old Office or an Outlook message; before the loose PDF search:
        return "ole"  # a small PDF attached to an Outlook message can lie in its first kilobyte
    if head.startswith(b"%PDF") or b"%PDF-" in data[:1024]:
        return "pdf"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if head[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    if head[:4] in (b"II*\x00", b"MM\x00*"):
        return "tiff"
    if head[:2] == b"BM":
        return "bmp"
    if data[4:12] in (b"ftypheic", b"ftypheix", b"ftypmif1", b"ftypmsf1", b"ftypheif"):
        return "heic"
    if head.startswith(b"MZ"):
        return "pe"  # Windows-Programm oder DLL
    if head.startswith(b"\x7fELF"):
        return "elf"
    if head[:4] in (b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf", b"\xce\xfa\xed\xfe", b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"):
        return "macho"
    if head.startswith(b"PK\x03\x04") or head.startswith(b"PK\x05\x06"):
        return "zip"
    if head.startswith(b"Rar!") or head.startswith(b"7z\xbc\xaf\x27\x1c") or head.startswith(b"\x1f\x8b"):
        return "archive"
    if head.startswith(b"AC10"):
        return "dwg"
    if head.startswith(b"#!"):
        return "script"
    if head.startswith(b"{\\rtf"):
        return "rtf"
    if _looks_text(data[:4096]):
        return "text"
    return "unknown"


def _looks_text(chunk: bytes) -> bool:
    if not chunk:
        return False
    if chunk.startswith((b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff")):
        return True
    if b"\x00" in chunk:
        return False
    printable = sum(32 <= b < 127 or b in (9, 10, 13) or b >= 128 for b in chunk)
    return printable / len(chunk) > 0.95


# aktive Inhalte in PDF-Dateien (Namen können mit #xx kodiert sein, z. B. /J#61vaScript)
_PDF_ACTIVE = {
    "JavaScript": "PDF contains JavaScript.", "JS": "PDF contains JavaScript.", "Launch": "PDF can start programs (Launch action).",
    "EmbeddedFile": "PDF contains embedded files.", "RichMedia": "PDF contains embedded media (RichMedia).",
    "XFA": "PDF contains an XFA form.", "SubmitForm": "PDF can send form data (SubmitForm).", "ImportData": "PDF can import data (ImportData).",
    "OnInstantiate": "PDF contains a 3D model with a script.",
}
# An embedded file is marked by its file specification (/EF), the document's list of them (/EmbeddedFiles) or a portfolio
# (/Collection); the /Type /EmbeddedFile of the file stream itself is optional. A portfolio of PDFs with JavaScript had
# none and was stored as clean (PDF corpus run 2026-12-15, Cabinet of Horrors digitally_signed_3D_Portfolio.pdf). /EF
# counts with a dictionary or a reference after it: the usage rights of a Reader-enabled form name /EF[/Create …] too.
_PDF_EMBEDDED = {"EmbeddedFile", "EmbeddedFiles", "Collection"}
_PDF_EF = re.compile(rb"/EF\s*(?:<<|\d+\s+\d+\s+R)")
_PDF_NAME = re.compile(rb"/([A-Za-z0-9#]+)")


def _pdf_names(data: bytes) -> set[str]:
    out = set()
    for raw in _PDF_NAME.findall(data):
        if b"#" in raw:
            try:
                raw = re.sub(rb"#([0-9A-Fa-f]{2})", lambda mm: bytes([int(mm.group(1), 16)]), raw)
            except ValueError:
                continue
        out.add(raw.decode("latin-1"))
    return out


_PDF_STREAM = re.compile(rb"(?<![A-Za-z])stream\r?\n")
_PDF_OBJSTM_MAX = 50 * 1024 * 1024


def _pdf_outside_streams(data: bytes) -> tuple[bytes, bool]:
    """The PDF without the bodies of its streams, and whether every object stream could be read.

    Stream bodies are images, fonts and page contents: binary data in which a name like /JS turns up by chance (a
    phone scan of a few pages hits it often). Objects – and so actions like /JavaScript – only live outside streams or
    inside object streams; those are inflated (FlateDecode) or kept as they are (no filter) and checked as well."""
    parts, pos, readable = [], 0, True
    while True:
        mm = _PDF_STREAM.search(data, pos)
        if mm is None:
            parts.append(data[pos:])
            break
        head = data[pos:mm.start()]
        parts.append(head)
        end = data.find(b"endstream", mm.end())
        if end < 0:  # damaged: check the rest as it is
            parts.append(data[mm.start():])
            break
        dict_names = _pdf_names(head)
        if "ObjStm" in dict_names:
            body = data[mm.end():end]
            filters = dict_names & {"FlateDecode", "Fl", "LZWDecode", "ASCII85Decode", "ASCIIHexDecode", "RunLengthDecode", "DCTDecode"}
            if not filters:
                parts.append(body)
            elif filters <= {"FlateDecode", "Fl"}:
                try:
                    parts.append(zlib.decompressobj().decompress(body, _PDF_OBJSTM_MAX))
                except zlib.error:
                    readable = False
            else:
                readable = False
        pos = end + len(b"endstream")
    return b"\n".join(parts), readable


_PDF_FILESPEC = re.compile(rb"/(?:UF|F)\s*\(([^()]{1,120})\)")


def _pdf_literal(raw: bytes) -> str:
    """PDF-Zeichenkette in Klammern: Escapes wie \\055 (oktal) oder \\n auflösen."""
    def one(mm: re.Match) -> bytes:
        g = mm.group(1)
        return bytes([int(g, 8) & 0xFF]) if g[:1].isdigit() else g
    return re.sub(rb"\\([0-7]{1,3}|.)", one, raw, flags=re.S).decode("latin-1")


def _only_einvoice_xml(data: bytes) -> bool:
    """ZUGFeRD/Factur-X/XRechnung betten die Rechnung als XML ein; das ist erwünscht und kein aktiver Inhalt."""
    files = {_pdf_literal(f).lower() for f in _PDF_FILESPEC.findall(data)}
    if files:
        return all(f.endswith(".xml") for f in files)
    low = data.lower()
    return any(k in low for k in (b"factur-x", b"zugferd", b"xrechnung"))


def _pdf_object_names(data: bytes) -> set[str] | None:
    """Keys and name values of every object the PDF's cross-reference lists, objects inside object streams included
    (pypdf). None when the file cannot be parsed."""
    try:
        from pypdf import PdfReader
        from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject, NameObject
        reader = PdfReader(io.BytesIO(data), strict=False)
        ids = {(n, g) for g, table in reader.xref.items() for n in table} | {(n, 0) for n in reader.xref_objStm}
        out: set[str] = set()

        def walk(o, depth=0):
            if depth > 30:
                return
            if isinstance(o, NameObject):
                out.add(str(o)[1:])
            elif isinstance(o, DictionaryObject):
                for k, v in o.items():
                    out.add(str(k)[1:])
                    walk(v, depth + 1)
            elif isinstance(o, ArrayObject):
                for v in o:
                    walk(v, depth + 1)
        walk(reader.trailer)
        for n, g in list(ids)[:200_000]:
            try:
                walk(reader.get_object(IndirectObject(n, g, reader)))
            except Exception:  # noqa: BLE001 – a broken object: the raw check still sees it
                continue
        return out
    except Exception:  # noqa: BLE001
        return None


def _check_pdf(data: bytes, res: CheckResult) -> None:
    skeleton, objstm_read = _pdf_outside_streams(data)
    structured = _pdf_object_names(data)
    # Names outside stream bodies, plus every object pypdf finds; a file pypdf cannot read is checked byte by byte.
    names = _pdf_names(skeleton) | (structured if structured is not None else _pdf_names(data))
    seen = set()
    found = names & _PDF_EMBEDDED
    if _PDF_EF.search(skeleton) or (structured is None and _PDF_EF.search(data)) or (not objstm_read and "EF" in names):
        found.add("EF")
    names -= _PDF_EMBEDDED
    if found:
        if "Collection" not in found and _only_einvoice_xml(data):
            res.findings.append(tr("PDF contains an embedded XML file (electronic invoice)."))
        else:
            names.add("EmbeddedFile")
    for name, msg in _PDF_ACTIVE.items():
        if name in names and msg not in seen:
            seen.add(msg)
            res.raise_to(SUSPICIOUS, tr(msg))
    if "OpenAction" in names and ("JavaScript" in names or "JS" in names or "Launch" in names):
        res.raise_to(SUSPICIOUS, tr("PDF runs an action when opened."))
    if "ObjStm" in names and not objstm_read and not seen:
        # Objektströme sind normal, aber dort können Schlüsselwörter komprimiert versteckt sein; der Virenscanner prüft sie.
        res.findings.append(tr("PDF uses compressed object streams; keywords inside them are only checked by the virus scanner."))
    if "Encrypt" in names:
        res.findings.append(tr("PDF is encrypted; its content could not be checked."))


def _check_zip(data: bytes, filename: str, res: CheckResult) -> None:
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
        infos = zf.infolist()
    except (zipfile.BadZipFile, ValueError, struct.error):
        res.raise_to(SUSPICIOUS, tr("Damaged ZIP archive."))
        return
    names = [i.filename for i in infos]
    if "[Content_Types].xml" in names or "mimetype" in names:
        res.kind = "office"
        if any(n.lower().endswith("vbaproject.bin") for n in names) or any(n.lower().endswith(".bin") and "activex" in n.lower() for n in names):
            res.raise_to(SUSPICIOUS, tr("Office file contains macros or ActiveX controls."))
        if any("externallinks" in n.lower() or n.lower().endswith("oleobject1.bin") for n in names):
            res.raise_to(SUSPICIOUS, tr("Office file contains embedded objects or external links."))
    if len(infos) > ZIP_MAX_ENTRIES:
        res.raise_to(REJECTED, tr("Archive has more than {0} entries.", ZIP_MAX_ENTRIES))
        return
    total = 0
    for i in infos:
        total += i.file_size
        if i.compress_size and i.file_size / max(i.compress_size, 1) > ZIP_MAX_RATIO and i.file_size > 10 * 1024 * 1024:
            res.raise_to(REJECTED, tr("Archive looks like a decompression bomb."))
            return
        if i.flag_bits & 0x1:
            res.raise_to(SUSPICIOUS, tr("Archive contains encrypted entries that cannot be checked."))
        inner = _ext(i.filename)
        if inner in BLOCKED_EXT:
            res.raise_to(SUSPICIOUS, tr("Archive contains a program or script ({0}).", i.filename[:80]))
        elif inner in ("zip", "rar", "7z", "gz"):
            res.findings.append(tr("Archive contains another archive ({0}); its content was not checked.", i.filename[:80]))
        if ".." in i.filename.replace("\\", "/").split("/") or i.filename.startswith(("/", "\\")):
            res.raise_to(SUSPICIOUS, tr("Archive contains unsafe paths."))
    if total > ZIP_MAX_TOTAL:
        res.raise_to(REJECTED, tr("Archive would unpack to more than {0} MB.", ZIP_MAX_TOTAL // (1024 * 1024)))


# --- ClamAV (clamd, INSTREAM) ----------------------------------------------------------------

def _clamd(data: bytes) -> tuple[str, str]:
    """Rückgabe (Ergebnis, Version). Ergebnis 'OK' oder der Name des Fundes. Wirft OSError, wenn clamd nicht erreichbar ist."""
    host, port = settings.clamav_host, settings.clamav_port
    with socket.create_connection((host, port), timeout=settings.clamav_timeout_s) as s:
        s.settimeout(settings.clamav_timeout_s)
        s.sendall(b"zINSTREAM\0")
        view = memoryview(data)
        for off in range(0, len(data), 64 * 1024):
            chunk = view[off:off + 64 * 1024]
            s.sendall(struct.pack("!L", len(chunk)) + chunk)
        s.sendall(struct.pack("!L", 0))
        answer = _read_all(s).decode("utf-8", "replace").strip("\0\n ")
    version = ""
    try:
        with socket.create_connection((host, port), timeout=settings.clamav_timeout_s) as s:
            s.sendall(b"zVERSION\0")
            version = _read_all(s).decode("utf-8", "replace").strip("\0\n ")
    except OSError:
        pass
    # Antwort: "stream: OK" oder "stream: Eicar-Signature FOUND" oder "INSTREAM size limit exceeded. ERROR"
    if answer.endswith("FOUND"):
        return answer.split(":", 1)[-1].replace("FOUND", "").strip(), version
    if answer.endswith("OK"):
        return "OK", version
    raise OSError(answer or "empty answer")


def _read_all(s: socket.socket) -> bytes:
    buf = b""
    while True:
        part = s.recv(4096)
        if not part:
            return buf
        buf += part
        if buf.endswith(b"\0") or buf.endswith(b"\n"):
            return buf


def scan_enabled() -> bool:
    return bool(settings.clamav_host)


# --- Gesamtprüfung -----------------------------------------------------------------------------

def check(data: bytes, filename: str, declared_type: str | None = None) -> CheckResult:
    res = CheckResult()
    ext = _ext(filename)
    kind = sniff(data)
    res.kind = kind
    if ext in BLOCKED_EXT:
        res.raise_to(REJECTED, tr("Files of type .{0} are not accepted (programs and scripts).", ext))
    if kind in ("pe", "elf", "macho", "script"):
        res.raise_to(REJECTED, tr("The file is a program or script, not a document."))
    if ext in MACRO_EXT:
        res.raise_to(SUSPICIOUS, tr("Office file type with macros (.{0}).", ext))
    # Endung und Inhalt passen nicht zusammen (z. B. „rechnung.pdf“, die keine PDF ist)
    expect = {"pdf": "pdf", "png": "png", "jpg": "jpeg", "jpeg": "jpeg", "gif": "gif", "webp": "webp", "tif": "tiff", "tiff": "tiff"}
    if ext in expect and kind != expect[ext] and kind not in ("pe", "elf", "macho", "script"):
        res.raise_to(SUSPICIOUS, tr("The file name ends in .{0}, but the content is {1}.", ext, kind))
    if kind == "pdf":
        _check_pdf(data, res)
    elif kind == "zip":
        _check_zip(data, filename, res)
    elif kind == "ole" and ext not in ("msg",):
        res.raise_to(SUSPICIOUS, tr("Old Office format; macros cannot be ruled out."))
    elif kind == "archive":
        res.raise_to(SUSPICIOUS, tr("Compressed archive that cannot be checked (RAR, 7z, gzip)."))
    elif kind == "rtf" and (b"\\object" in data or b"\\objdata" in data):
        res.raise_to(SUSPICIOUS, tr("RTF document contains embedded objects."))
    elif kind == "text" and ext in ("html", "htm", "svg", "xhtml") or (kind == "text" and re.search(rb"<\s*script", data[:200_000], re.I)):
        res.raise_to(SUSPICIOUS, tr("Web page or graphic with possible script content."))
        res.web_page = ext != "svg"
    elif kind == "unknown" and ext not in KNOWN_EXT:
        res.raise_to(SUSPICIOUS, tr("Unknown file type; the content could not be checked."))
    if res.status != REJECTED and scan_enabled():
        try:
            verdict, version = _clamd(data)
            res.scanner = version if version.startswith("ClamAV") else (f"ClamAV {version}".strip() if version else "ClamAV")
            if verdict != "OK":
                res.raise_to(REJECTED, tr("Virus scanner found: {0}.", verdict))
        except OSError as exc:
            res.raise_to(SUSPICIOUS, tr("Virus scanner not reachable ({0}); the file was not scanned.", str(exc)[:80]))
    elif res.status != REJECTED:
        res.findings.append(tr("No virus scan (no scanner configured)."))
    return res


# Für die Auslieferung: nur diese Arten dürfen im Browser angezeigt werden, alles andere kommt als Download.
INLINE_TYPES = {"application/pdf", "image/png", "image/jpeg", "image/gif", "image/webp"}


def safe_headers(content_type: str | None, filename: str, inline: bool = True) -> tuple[str, dict[str, str]]:
    """Medientyp und Kopfzeilen für die Auslieferung einer Datei aus fremder Quelle.
    HTML, SVG und Unbekanntes werden nie im Browser angezeigt (sonst liefe fremdes Skript unter unserer Adresse)."""
    from urllib.parse import quote
    ctype = (content_type or "application/octet-stream").split(";", 1)[0].strip().lower()
    show = inline and ctype in INLINE_TYPES
    media = ctype if show else "application/octet-stream"
    headers = {
        "Content-Disposition": f"{'inline' if show else 'attachment'}; filename*=UTF-8''{quote(filename or 'datei')}",
        "X-Content-Type-Options": "nosniff",
    }
    if media != "application/pdf":  # der PDF-Betrachter im Browser verträgt keine Sandbox-Richtlinie
        headers["Content-Security-Policy"] = "default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'; sandbox"
    return media, headers
