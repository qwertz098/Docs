"""XML from outside (Office parts, electronic invoices, bank files, WebDAV answers), parsed without a DTD.

The parser itself refuses a document type declaration: expat reports it after decoding, whatever the encoding (UTF-8,
UTF-16 with or without a byte order mark, Latin-1 …), so no internal entity is ever declared or expanded and nothing
external is fetched. A check of the raw bytes for "<!DOCTYPE" missed a UTF-16 file (fable review 6b, 8). Without a DTD
the only entities are the five predefined ones and character references, which expand to one character each, so the
tree can only be as large as its input; the number of elements is capped as well (each costs some 100 bytes of memory).
"""
from xml.etree import ElementTree as ET

MAX_ELEMENTS = 3_000_000


class Refused(ValueError):
    pass


class _NoDTD(ET.TreeBuilder):
    def doctype(self, name, pubid, system):  # called by the parser for any <!DOCTYPE …>, before its internal subset
        raise Refused("XML with a DTD or entities is not read")


def parse(data: bytes, max_elements: int = MAX_ELEMENTS) -> ET.Element:
    """The root element. Refused: a DTD, or more elements than `max_elements` (counted from the "<" in the input, an
    upper bound); ET.ParseError: not well-formed, or in an encoding the parser does not know."""
    if data.count(b"<") > max_elements:
        raise Refused(f"XML with more than {max_elements:,} elements is not read")
    parser = ET.XMLParser(target=_NoDTD())
    try:
        parser.feed(data)
        return parser.close()
    except Refused:
        raise
    except (ValueError, LookupError) as exc:  # an encoding the parser does not know ("multi-byte encodings …")
        raise ET.ParseError(f"cannot be read: {exc}") from None
