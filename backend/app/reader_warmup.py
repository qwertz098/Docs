"""Imported once by the fork server of the reader child processes (sandbox_server.PRELOAD): renders, encodes and scans
one blank page, so PDFium's fonts, Pillow's encoders and the QR reader are set up before the first child is forked
(a child's first page took some 75 ms instead of 16). Nothing here may start a thread."""
import io


def _warm() -> None:
    try:
        from pypdf import PdfWriter

        from . import pages, reading
        buf = io.BytesIO()
        w = PdfWriter()
        w.add_blank_page(width=595, height=842)
        w.write(buf)
        pdf = buf.getvalue()
        reading.thumbnail(pdf, "application/pdf")
        reading.render_page(pdf, 0, scale=0.2)
        pages.read_codes(pdf, "application/pdf", 1, 0.5)
    except Exception:  # noqa: BLE001  a missing optional library: the children set it up themselves
        pass


_warm()
