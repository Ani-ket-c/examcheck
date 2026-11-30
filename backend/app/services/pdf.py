"""PDF validation and rendering via PyMuPDF (fitz).

Pattern adapted from GradeMate app/core/pdf.py but uses PyMuPDF
instead of pypdfium2 as required by the spec.
"""

from __future__ import annotations
import io
import fitz  # PyMuPDF
from dataclasses import dataclass

PDF_MAGIC = b"%PDF-"


class PdfValidationError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass
class RenderedPage:
    number: int
    png: bytes
    width: int
    height: int


def looks_like_pdf(content: bytes) -> bool:
    return content[:5] == PDF_MAGIC


def validate_pdf(content: bytes, max_bytes: int) -> int:
    """Validate uploaded PDF. Returns page count.
    
    Checks: empty, too large, not PDF, unreadable.
    """
    if not content:
        raise PdfValidationError("empty", "The uploaded file is empty.")
    if len(content) > max_bytes:
        raise PdfValidationError("too_large", f"File exceeds {max_bytes // (1024*1024)}MB limit.")
    if not looks_like_pdf(content):
        raise PdfValidationError("not_pdf", "Only PDF files are accepted.")
    try:
        doc = fitz.open(stream=content, filetype="pdf")
        count = len(doc)
        doc.close()
        return count
    except Exception:
        raise PdfValidationError("unreadable", "The PDF could not be read. Try re-scanning.")


def render_pages(content: bytes, dpi: int = 150) -> list[RenderedPage]:
    """Render all pages of a PDF to PNG images."""
    doc = fitz.open(stream=content, filetype="pdf")
    pages = []
    try:
        for i in range(len(doc)):
            page = doc[i]
            zoom = dpi / 72.0
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat)
            png_bytes = pix.tobytes("png")
            pages.append(RenderedPage(
                number=i + 1,
                png=png_bytes,
                width=pix.width,
                height=pix.height,
            ))
    finally:
        doc.close()
    return pages
