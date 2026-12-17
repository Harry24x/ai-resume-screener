"""CV file (PDF or Word) to plain text."""

import zipfile
from pathlib import Path

import pdfplumber
from docx import Document
from docx.table import Table

from .errors import ScreenerError

SUPPORTED = (".pdf", ".docx")
MAX_PAGES = 10
MAX_DOCX_BYTES = 30 * 1024 * 1024  # unpacked size; a .docx is a zip archive


def extract_text(file, filename: str) -> str:
    """file is a path or an open binary file; filename decides the format."""
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED:
        raise ScreenerError("Please use a PDF or a Word (.docx) file.")
    try:
        text = _pdf(file) if suffix == ".pdf" else _docx(file)
    except ScreenerError:
        raise
    except Exception as exc:
        raise ScreenerError(f"This file could not be read as a {suffix[1:].upper()}.") from exc

    if not text.strip():
        raise ScreenerError("No text found in the file. Scanned images are not supported.")
    return text


def _pdf(file) -> str:
    with pdfplumber.open(file) as pdf:
        if len(pdf.pages) > MAX_PAGES:
            raise ScreenerError(f"The PDF has more than {MAX_PAGES} pages.")
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


def _docx(file) -> str:
    with zipfile.ZipFile(file) as archive:
        if sum(item.file_size for item in archive.infolist()) > MAX_DOCX_BYTES:
            raise ScreenerError("The Word file is too large.")
    if hasattr(file, "seek"):
        file.seek(0)
    return "\n".join(_lines(Document(file)))


def _lines(container):
    """Paragraphs and table cells in reading order. Many CVs are built from tables."""
    for block in container.iter_inner_content():
        if isinstance(block, Table):
            for row in block.rows:
                seen = []  # a merged cell appears once per column it covers
                for cell in row.cells:
                    if cell._tc not in seen:
                        seen.append(cell._tc)
                        yield from _lines(cell)
        else:
            yield block.text
