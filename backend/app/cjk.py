"""Chinese and Japanese replies as real PDFs (Kristian 2026-12-12, „Alle ok“).

The standard PDF fonts (Helvetica, reply.py) have no Chinese or Japanese characters. For those letters Docs uses Noto
Sans CJK (SIL Open Font License 1.1, https://github.com/notofonts/noto-cjk): the region subsets Noto Sans SC (Chinese)
and Noto Sans JP (Japanese) of the official release Sans2.004, each pinned by SHA-256 and size. They are not part of
the image or the app (8 and 4.5 MB): a server loads one when an administrator says so (Administration › Text recognition and
fonts, command `fonts.install`); the desktop app's own Docs ("only this computer", DOCS_LOCAL_APP=desktop) loads it by
itself the first time such a reply is made. Nothing about the letter goes anywhere: only the font file is fetched.

Only the glyphs a letter uses are embedded (subset with fontTools, MIT), converted to TrueType outlines (cu2qu, part of
fontTools) and embedded as a CIDFontType2 (FontFile2, CIDToGIDMap Identity) under a Type0 font with Identity-H and a
ToUnicode map – the form every PDF reader draws the same – so the text can also be searched and copied. Without the
font (not loaded yet, no network, a character the font does not have) the reply stays a text file, as before.

DOCS_FONTS_DIR: where the fonts are kept (default <data>/fonts); DOCS_FONTS_URL: an own mirror (https only)."""
import hashlib
import io
import os
import random
import re
import string
from dataclasses import dataclass
from pathlib import Path

import httpx

from . import schemas as s
from .commands import CommandError, Context, command
from .config import settings

RELEASE = "Sans2.004"
DEFAULT_URL = f"https://raw.githubusercontent.com/notofonts/noto-cjk/{RELEASE}/Sans/SubsetOTF"
LICENCE = "OFL-1.1"


@dataclass(frozen=True)
class Pin:
    path: str  # below DEFAULT_URL
    file: str
    sha256: str
    size: int
    name: str


FONTS: dict[str, Pin] = {
    "zh": Pin("SC/NotoSansSC-Regular.otf", "NotoSansSC-Regular.otf",
              "faa6c9df652116dde789d351359f3d7e5d2285a2b2a1f04a2d7244df706d5ea9", 8331336, "Noto Sans SC"),
    "ja": Pin("JP/NotoSansJP-Regular.otf", "NotoSansJP-Regular.otf",
              "dff723ba59d57d136764a04b9b2d03205544f7cd785a711442d6d2d085ac5073", 4533028, "Noto Sans JP"),
}
TRANSPORT: httpx.BaseTransport | None = None  # tests: a mocked download

_KANA = re.compile(r"[぀-ヿㇰ-ㇿｦ-ﾟ]")
_HAN = re.compile(r"[㐀-䶿一-鿿豈-﫿　-〿＀-￯]")


def fonts_dir() -> Path:
    raw = os.environ.get("DOCS_FONTS_DIR", "").strip()
    return Path(raw) if raw else Path(settings.data_dir) / "fonts"


def base_url() -> str:
    url = os.environ.get("DOCS_FONTS_URL", "").strip() or DEFAULT_URL
    if not url.startswith("https://"):
        raise CommandError("DOCS_FONTS_URL must start with https://", 400, code="bad_url")
    return url.rstrip("/")


def automatic() -> bool:
    """The desktop app's own Docs loads the font by itself; a server only when an administrator says so."""
    return os.environ.get("DOCS_LOCAL_APP", "").strip() == "desktop"


def script_of(text: str, language: str | None = None) -> str | None:
    """Which font a text needs: "ja" (kana, or Han characters in a Japanese letter), "zh" (Han characters), or None."""
    if _KANA.search(text):
        return "ja"
    if _HAN.search(text):
        return "ja" if (language or "").startswith("ja") else "zh"
    return None


_checked: dict[str, float] = {}


def installed(lang: str) -> Path | None:
    """The font file when it is there and is the pinned one (checksum checked once per change of the file)."""
    pin = FONTS.get(lang)
    if pin is None:
        return None
    path = fonts_dir() / pin.file
    try:
        st = path.stat()
    except OSError:
        return None
    if st.st_size != pin.size:
        return None
    if _checked.get(str(path)) != st.st_mtime:
        if hashlib.sha256(path.read_bytes()).hexdigest() != pin.sha256:
            return None
        _checked[str(path)] = st.st_mtime
    return path


def install(lang: str) -> Path:
    """Downloads the pinned font (https, checksum and size checked) into fonts_dir()."""
    pin = FONTS.get(lang)
    if pin is None:
        raise CommandError("Unknown font.", 404, code="not_found")
    have = installed(lang)
    if have is not None:
        return have
    target = fonts_dir()
    try:
        target.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise CommandError(f"{target}: {exc}", 409, code="fonts_read_only") from exc
    url = f"{base_url()}/{pin.path}"
    try:
        with httpx.Client(transport=TRANSPORT, timeout=120, follow_redirects=False) as c:
            r = c.get(url)
    except httpx.HTTPError as exc:
        raise CommandError(f"The font could not be loaded: {exc}", 502, code="font_download") from exc
    data = r.content
    if r.status_code != 200 or len(data) != pin.size or hashlib.sha256(data).hexdigest() != pin.sha256:
        raise CommandError("The font that came is not the pinned one (checksum); nothing was stored.", 502, code="font_checksum")
    tmp = target / (pin.file + ".part")
    tmp.write_bytes(data)
    os.replace(tmp, target / pin.file)
    licence = Path(__file__).parent / "data" / "noto-cjk-OFL.txt"  # the font's licence goes with it
    (target / "Noto-CJK-LICENSE-OFL.txt").write_text(licence.read_text(encoding="utf-8"), encoding="utf-8")
    return target / pin.file


# --- the embedded font ------------------------------------------------------------------------------------------------

@dataclass
class Embedded:
    """A subset of the font for one letter: the TrueType bytes, char -> glyph id, glyph id -> width (1/1000 em)."""
    data: bytes
    cids: dict[str, int]
    widths: dict[int, int]
    name: str
    bbox: tuple[int, int, int, int]
    ascent: int
    descent: int

    def width(self, text: str, size: float) -> float:
        return sum(self.widths.get(self.cids.get(ch, 0), 1000) for ch in text) * size / 1000

    def encode(self, text: str) -> bytes:
        return b"<" + "".join(f"{self.cids.get(ch, 0):04X}" for ch in text).encode() + b">"


def covers(path: Path, text: str) -> bool:
    """Does the font have every character of the text (line breaks and tabs aside)?"""
    from fontTools.ttLib import TTFont
    cmap = TTFont(str(path), lazy=True).getBestCmap()
    return all(ord(ch) in cmap for ch in set(text) if ch not in "\r\n\t")


def _to_truetype(font) -> None:
    """CFF outlines → TrueType (quadratic) outlines, as fontTools' otf2ttf recipe: a CIDFontType2 with Identity
    CIDToGIDMap needs no CID/GID mapping, which PDF readers handle differently for CID-keyed CFF."""
    from fontTools.pens.cu2quPen import Cu2QuPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.ttLib import newTable
    order = font.getGlyphOrder()
    gs = font.getGlyphSet()
    glyphs = {}
    for name in order:
        pen = TTGlyphPen(gs)
        gs[name].draw(Cu2QuPen(pen, 1.0, reverse_direction=True))
        glyphs[name] = pen.glyph()
    font["loca"] = newTable("loca")
    font["glyf"] = glyf = newTable("glyf")
    glyf.glyphOrder = order
    glyf.glyphs = glyphs
    for tag in ("CFF ", "VORG"):
        if tag in font:
            del font[tag]
    glyf.compile(font)
    hmtx = font["hmtx"]
    for name, g in glyf.glyphs.items():
        hmtx[name] = (hmtx[name][0], getattr(g, "xMin", 0))
    maxp = newTable("maxp")
    maxp.tableVersion = 0x00010000
    for attr in ("maxZones", "maxTwilightPoints", "maxStorage", "maxFunctionDefs", "maxInstructionDefs", "maxStackElements",
                 "maxSizeOfInstructions", "maxComponentElements"):
        setattr(maxp, attr, 1 if attr == "maxZones" else 0)
    font["maxp"] = maxp
    maxp.compile(font)
    post = font["post"]
    post.formatType = 3.0
    font.sfntVersion = "\x00\x01\x00\x00"


def embed(path: Path, text: str) -> Embedded:
    """The glyphs of `text` only, as a small TrueType font; the codes in the PDF are its glyph ids."""
    from fontTools import subset
    from fontTools.ttLib import TTFont
    font = TTFont(str(path))
    chars = {ch for ch in text if ch not in "\r\n\t"} | {" "}
    opts = subset.Options()
    opts.desubroutinize = True
    opts.hinting = False
    opts.layout_features = []
    opts.name_IDs = ["*"]  # keep the copyright and licence names (OFL)
    opts.notdef_outline = True
    sub = subset.Subsetter(opts)
    sub.populate(text="".join(sorted(chars)))
    sub.subset(font)
    _to_truetype(font)
    out = io.BytesIO()
    font.save(out)
    font = TTFont(io.BytesIO(out.getvalue()))
    cmap = font.getBestCmap()
    hmtx = font["hmtx"]
    upm = font["head"].unitsPerEm
    cids = {ch: font.getGlyphID(cmap[ord(ch)]) for ch in chars if ord(ch) in cmap}
    widths = {font.getGlyphID(g): round(hmtx[g][0] * 1000 / upm) for g in font.getGlyphOrder()}
    head, hhea = font["head"], font["hhea"]
    scale = 1000 / upm
    bbox = (round(head.xMin * scale), round(head.yMin * scale), round(head.xMax * scale), round(head.yMax * scale))
    tag = "".join(random.choice(string.ascii_uppercase) for _ in range(6))  # noqa: S311  (a subset tag, not a secret)
    name = tag + "+" + re.sub(r"[^A-Za-z0-9-]", "", font["name"].getDebugName(6) or "NotoSansCJK")
    return Embedded(out.getvalue(), cids, widths, name, bbox, round(hhea.ascent * scale), round(hhea.descent * scale))


def _to_unicode(e: Embedded) -> bytes:
    rows = sorted({c: ch for ch, c in e.cids.items()}.items())
    lines = ["/CIDInit /ProcSet findresource begin", "12 dict begin", "begincmap",
             "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def", "/CMapName /Adobe-Identity-UCS def",
             "/CMapType 2 def", "1 begincodespacerange", "<0000> <FFFF>", "endcodespacerange"]
    for i in range(0, len(rows), 100):
        chunk = rows[i:i + 100]
        lines.append(f"{len(chunk)} beginbfchar")
        lines += [f"<{c:04X}> <{ch.encode('utf-16-be').hex().upper()}>" for c, ch in chunk]
        lines.append("endbfchar")
    lines += ["endcmap", "CMapName currentdict /CMap defineresource pop", "end", "end"]
    return "\n".join(lines).encode()


def pdf(streams: list[bytes], e: Embedded) -> bytes:
    """A PDF with the letter's pages: /F1, /F2 Helvetica (bold, regular) as before, /F3 the embedded CJK font."""
    objs: list[bytes] = []
    n = len(streams)
    first_page = 9
    kids = " ".join(f"{first_page + 2 * i} 0 R" for i in range(n))
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")  # 1
    objs.append(f"<< /Type /Pages /Kids [{kids}] /Count {n} >>".encode())  # 2
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")  # 3
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")  # 4
    objs.append(f"<< /Type /Font /Subtype /Type0 /BaseFont /{e.name} /Encoding /Identity-H /DescendantFonts [6 0 R] "
                f"/ToUnicode 8 0 R >>".encode())  # 5
    w = " ".join(f"{c} [{wd}]" for c, wd in sorted(e.widths.items()))
    objs.append(f"<< /Type /Font /Subtype /CIDFontType2 /BaseFont /{e.name} /CIDSystemInfo << /Registry (Adobe) "
                f"/Ordering (Identity) /Supplement 0 >> /FontDescriptor 7 0 R /DW 1000 /W [{w}] /CIDToGIDMap /Identity >>".encode())  # 6
    objs.append(f"<< /Type /FontDescriptor /FontName /{e.name} /Flags 4 /FontBBox [{' '.join(map(str, e.bbox))}] /ItalicAngle 0 "
                f"/Ascent {e.ascent} /Descent {e.descent} /CapHeight {e.ascent} /StemV 80 /FontFile2 {first_page + 2 * n} 0 R >>"
                .encode())  # 7
    cmap = _to_unicode(e)
    objs.append(b"<< /Length %d >>\nstream\n" % len(cmap) + cmap + b"\nendstream")  # 8
    for i, st in enumerate(streams):
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.28 841.89] /Contents {first_page + 2 * i + 1} 0 R "
                    f"/Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >> >> >>".encode())
        objs.append(b"<< /Length %d >>\nstream\n" % len(st) + st + b"\nendstream")
    objs.append(b"<< /Length %d /Length1 %d >>\nstream\n" % (len(e.data), len(e.data)) + e.data + b"\nendstream")
    out, offsets = io.BytesIO(), []
    out.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    for i, o in enumerate(objs, 1):
        offsets.append(out.tell())
        out.write(b"%d 0 obj\n" % i + o + b"\nendobj\n")
    xref = out.tell()
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1))
    for off in offsets:
        out.write(b"%010d 00000 n \n" % off)
    out.write(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref))
    return out.getvalue()


def font_for(text: str, language: str | None, load: bool) -> tuple[str | None, Path | None]:
    """(script, font file) for a text: script None = Latin; font None = not there (and not loaded: `load` False or the
    download failed) or a character the font lacks."""
    lang = script_of(text, language)
    if lang is None:
        return None, None
    path = installed(lang)
    if path is None and load:
        try:
            path = install(lang)
        except CommandError:
            path = None
    if path is not None and not covers(path, text):
        path = None
    return lang, path


# --- commands -----------------------------------------------------------------------------------------------------

class FontOut(s.BaseModel):
    lang: str = s.Field(description="zh (Chinese) or ja (Japanese)")
    name: str
    installed: bool
    size_mb: float
    licence: str = LICENCE
    source: str


class FontsOut(s.BaseModel):
    fonts: list[FontOut]
    automatic: bool = s.Field(description="True in the desktop app's own Docs: a font loads by itself when a reply needs it")


class FontLangIn(s.BaseModel):
    lang: str


def _out() -> FontsOut:
    url = os.environ.get("DOCS_FONTS_URL", "").strip() or DEFAULT_URL
    return FontsOut(fonts=[FontOut(lang=k, name=p.name, installed=installed(k) is not None, size_mb=round(p.size / 1e6, 1),
                                   source=f"{url.rstrip('/')}/{p.path}") for k, p in FONTS.items()], automatic=automatic())


@command("fonts.list", "Fonts for Chinese and Japanese PDFs (Noto Sans CJK, OFL-1.1): loaded or not", input=s.Empty, output=FontsOut,
         method="GET", path="/fonts", tag="reply")
def list_fonts(ctx: Context, p: s.Empty) -> FontsOut:
    return _out()


@command("fonts.install", "Load a font for Chinese (zh) or Japanese (ja) PDFs from the pinned Noto release (administrators)",
         input=FontLangIn, output=FontsOut, method="POST", path="/fonts/{lang}", kind="write", tag="reply", admin=True, people_only=True)
def install_font(ctx: Context, p: FontLangIn) -> FontsOut:
    from .auditlog import audit
    install(p.lang)
    audit(ctx.session, ctx.actor, "font_install", None, {"lang": p.lang, "release": RELEASE})
    return _out()
