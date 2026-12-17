"""Layout checks that code can really make on the uploaded CV.

These are simple tests of the file, not the behaviour of any particular
applicant tracking system."""

import re
from pathlib import Path

import pdfplumber
from docx import Document
from docx.oxml.ns import qn

from .cv_sections import headings

_DATE_STYLES = {
    "MM/YYYY": r"(?<![\d./])(?:0?[1-9]|1[0-2])/(?:19|20)\d\d\b",
    "MM.YYYY": r"(?<![\d./])(?:0?[1-9]|1[0-2])\.(?:19|20)\d\d\b",
    "Month YYYY": r"\b(?:jan|feb|mar|märz|apr|may|mai|jun|jul|aug|sep|oct|okt|nov|dec|dez)[a-zä]*\.? (?:19|20)\d\d\b",
}


def _two_columns(page) -> bool:
    """A second column shows as many lines resuming at the same x position."""
    lines: dict[int, list] = {}
    for word in page.extract_words():
        lines.setdefault(round(word["top"] / 3), []).append(word)
    starts: dict[int, int] = {}
    for words in lines.values():
        words.sort(key=lambda w: w["x0"])
        end = None
        for w in words:
            if (end is None or w["x0"] - end > 20) and 0.3 < w["x0"] / page.width < 0.7:
                starts[round(w["x0"] / 6)] = starts.get(round(w["x0"] / 6), 0) + 1
            end = w["x1"]
    return bool(starts) and max(starts.values()) >= max(8, 0.3 * len(lines))


def _layout(file, filename: str) -> tuple[int | None, bool, bool]:
    """(pages or None, has tables, has columns)"""
    file.seek(0)
    if Path(filename).suffix.lower() == ".pdf":
        with pdfplumber.open(file) as pdf:
            tables = any(len(t.rows) > 1 and len(t.rows[0].cells) > 1
                         for page in pdf.pages for t in page.find_tables())
            return len(pdf.pages), tables, any(_two_columns(p) for p in pdf.pages)
    document = Document(file)
    columns = any(int(c.get(qn("w:num")) or 1) > 1
                  for c in document.element.body.iter(qn("w:cols")))
    return None, bool(document.tables), columns


def analyse(file, filename: str, text: str) -> dict:
    pages, tables, columns = _layout(file, filename)
    found = {name for _, name in headings(text)}
    wanted = [n for n in ("Education", "Experience", "Skills") if n not in found]
    styles = [name for name, p in _DATE_STYLES.items() if re.search(p, text, re.IGNORECASE)]
    checks = [
        ("Selectable text", True, "Text can be read from the file."),
        ("Standard headings", not wanted,
         "Education, Experience and Skills found." if not wanted else f"Not found: {', '.join(wanted)}."),
        ("Consistent dates", len(styles) <= 1,
         "One date style." if len(styles) <= 1 else f"Mixed styles: {', '.join(styles)}."),
        ("No tables", not tables, "No tables found." if not tables else "A table was found."),
        ("Single column", not columns, "One column." if not columns else "Looks like two columns."),
        ("Email address", bool(re.search(r"[\w.+-]+@[\w-]+\.\w+", text)), "Needed so you can be contacted."),
    ]
    return {"pages": pages, "checks": [{"label": a, "ok": b, "detail": c} for a, b, c in checks]}
