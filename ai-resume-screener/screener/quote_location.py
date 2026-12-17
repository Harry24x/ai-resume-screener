"""Finds the quoted evidence inside the original CV text, for display only.

Quotes are taken from the redacted text, so they can contain placeholders such
as [NAME]. Those match whatever stood there. If there is no sure match, there is
no highlight. Nothing here is sent anywhere."""

import re

from .quote_check import normalise

_PLACEHOLDER = re.compile(r"\[(?:name|email|phone|link|address|city|removed)\]")
_MIN_LITERAL = 8  # real characters needed around a placeholder to be sure


def _index(text: str, hyphen: str | None) -> tuple[str, list[tuple[int, int]]]:
    """Normalised text plus, for each of its characters, the original span.

    hyphen says what to do with a word split at a line end: None keeps it as it
    is, "drop" joins without the hyphen, "keep" joins with it."""
    skip: set[int] = set()
    if hyphen:
        for m in re.finditer(r"-\n\s*", text):
            skip.update(range(m.start() + (hyphen == "keep"), m.end()))
    chars: list[str] = []
    spans: list[tuple[int, int]] = []
    for i, original in enumerate(text):
        if i in skip:
            continue
        if original.isspace():
            if chars and chars[-1] != " ":
                chars.append(" ")
                spans.append((i, i + 1))
            continue
        for c in normalise(original) or " ":
            if c == " " and (not chars or chars[-1] == " "):
                continue
            chars.append(c)
            spans.append((i, i + 1))
    return "".join(chars), spans


def locate(quote: str, text: str) -> tuple[int, int] | None:
    wanted = normalise(quote).strip(" .,;:")
    parts = _PLACEHOLDER.split(wanted)
    if len(parts) > 1:
        # A placeholder at either end has no anchor, so it is left out.
        while parts and not parts[0].strip(" .,;:|-"):
            parts.pop(0)
        while parts and not parts[-1].strip(" .,;:|-"):
            parts.pop()
        if sum(len(p.strip()) for p in parts) < _MIN_LITERAL:
            return None
        parts[0], parts[-1] = parts[0].lstrip(" .,;:|-"), parts[-1].rstrip(" .,;:|-")
    if not parts or len(parts[0] if len(parts) == 1 else wanted) < 2:
        return None
    pattern = r"(?<!\w)" + r".{1,80}?".join(map(re.escape, parts)) + r"(?![\w+#])"
    for hyphen in (None, "drop", "keep"):
        normal, spans = _index(text, hyphen)
        match = re.search(pattern, normal)
        if match:
            return spans[match.start()][0], spans[match.end() - 1][1]
    return None
