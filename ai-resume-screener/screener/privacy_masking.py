"""Removes personal details from the CV text before it is sent to the model.

Pattern based, so it is a reduction and not a guarantee: a name that is not on
the first line, or an unusual address format, stays in the text."""

import re
from collections import Counter

# Order matters: links and emails first, so their digits are not read as phones.
_PATTERNS = [
    ("EMAIL", r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    ("LINK", r"(?:https?://|www\.)\S+|(?:linkedin\.com|github\.com|github\.io)\S*"
             r"|[\w-]+\.github\.io\S*"),
    # Starts with + or a 0 area code, so years and date ranges are left alone.
    ("PHONE", r"(?<![\w/.+])(?:\+\d{1,3}|\(?0\d{2,5}\)?)(?:[ \t\-/()]{0,3}\d){6,12}(?!\d)"),
    # A street name and house number. "ring" is left out: it would match "Spring 6".
    ("ADDRESS", r"\b(?:[A-ZÄÖÜ][\wäöüß-]*(?:stra(?:ß|ss)e|str\.|gasse|allee|weg)"
                r"|(?:[A-ZÄÖÜ][\wäöüß.-]*[ -])?(?:Straße|Strasse|Str\.|Weg|Allee|Platz))"
                r"[ \t]+\d+[ \t]?[a-z]?\b"),
    # Postcode and town, only where an address would stand, so "50000 Images" stays.
    ("CITY", r"(?m)(?:^|(?<=, )|(?<=\| ))(?:D-)?\d{5}[ \t]+[A-ZÄÖÜ][a-zäöüß-]+(?=[ \t]*(?:$|[,|•]))"),
]

# "Label: value" lines that say who a person is, not what they can do.
_PERSONAL_LINE = re.compile(
    r"(?im)\b(date of birth|born|geburtsdatum|geboren|birthplace|geburtsort|nationality|"
    r"staatsangehörigkeit|nationalität|marital status|familienstand|gender|geschlecht|"
    r"religion|konfession|age|alter)[ \t]*:[ \t]*[^\n|•,;]+"
)

_NOT_A_NAME = {
    "curriculum", "vitae", "lebenslauf", "resume", "cv", "software", "developer", "engineer",
    "student", "werkstudent", "intern", "praktikant", "profile", "profil", "data", "science",
    "computer", "skills", "kenntnisse", "machine", "learning",
}


def guess_name(text: str) -> str:
    """The start of the first line, if it looks like a person's name."""
    first = next((line.strip() for line in text.splitlines() if line.strip()), "")
    head = re.split(r"\s[-–—]\s|[|,•·]", first)[0].strip()
    words = head.split()
    looks_like_name = 2 <= len(words) <= 4 and all(
        w[0].isupper() and w.replace("-", "").replace(".", "").replace("'", "").isalpha()
        and w.casefold() not in _NOT_A_NAME
        for w in words
    )
    return head if looks_like_name else ""


def mask(text: str, name: str = "") -> tuple[str, dict[str, int]]:
    """Returns the masked text and how many items of each kind were removed."""
    found: Counter = Counter()

    for label, pattern in _PATTERNS:
        text, count = re.subn(pattern, f"[{label}]", text)
        found[label] += count

    text, count = _PERSONAL_LINE.subn(lambda m: f"{m.group(1)}: [REMOVED]", text)
    found["PERSONAL"] += count

    names = {name.strip() or guess_name(text)}
    names |= {part for n in list(names) for part in n.split() if len(part) > 2}
    for part in sorted(filter(None, names), key=len, reverse=True):
        text, count = re.subn(rf"(?i)(?<!\w){re.escape(part)}(?!\w)", "[NAME]", text)
        found["NAME"] += count

    return text, {label: n for label, n in found.items() if n}
