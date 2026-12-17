"""Checks that a quoted piece of evidence really is in the CV."""

import re
import unicodedata

_SAME_CHARS = str.maketrans({
    "’": "'", "‘": "'", "“": '"', "”": '"', "„": '"',
    "–": "-", "—": "-", "‑": "-", "•": " ",
})


def normalise(text: str) -> str:
    """Remove differences that come from PDF layout, not from wording."""
    text = unicodedata.normalize("NFKC", text).translate(_SAME_CHARS)
    return " ".join(text.casefold().split())


def quote_in_cv(quote: str, cv_text: str) -> bool:
    wanted = normalise(quote).strip(" .,;:")
    if len(wanted) < 2:
        return False
    # Whole words only, so "Java" is not found inside "JavaScript".
    pattern = rf"(?<!\w){re.escape(wanted)}(?![\w+#])"
    # A PDF line can end in a hyphen: "develop-\nment" or "full-\nstack".
    variants = (
        cv_text,
        re.sub(r"-\n\s*", "", cv_text),
        re.sub(r"-\n\s*", "-", cv_text),
    )
    return any(re.search(pattern, normalise(v)) for v in variants)
