"""Which part of the CV a quoted line comes from."""

import re

from .quote_location import locate

HEADINGS = {
    "Education": r"education|ausbildung|bildung|studium",
    "Experience": r"(?:work |professional )?experience|berufserfahrung|praxiserfahrung|employment",
    "Projects": r"(?:personal |academic )?projects|projekte",
    "Skills": r"(?:technical )?skills|kenntnisse|fähigkeiten|it-kenntnisse",
    "Languages": r"languages|sprachen|sprachkenntnisse",
    "Certificates": r"certificates?(?: & languages)?|certifications?|zertifikate",
    "Summary": r"summary|profile|profil",
}


def headings(cv_text: str) -> list[tuple[int, str]]:
    """(position, section) for every line that is only a heading."""
    found, position = [], 0
    for line in cv_text.split("\n"):
        plain = line.strip().strip(":").casefold()
        for name, pattern in HEADINGS.items():
            if re.fullmatch(pattern, plain):
                found.append((position, name))
                break
        position += len(line) + 1
    return found


def section_of(quote: str, cv_text: str) -> str:
    span = locate(quote, cv_text)
    if not span:
        return ""
    before = [name for position, name in headings(cv_text) if position <= span[0]]
    return before[-1] if before else ""
