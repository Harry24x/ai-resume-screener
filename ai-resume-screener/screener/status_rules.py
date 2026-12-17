"""Checks done by code after the model has answered.

The model can be generous: it may count German B1 for a job that asks for C1,
or give full credit for a skill the CV marks as "(learning)". These rules only
ever lower a status. They never raise one."""

import re

RANK = {"missing": 0, "partial": 1, "matched": 2}

LEVELS = {"a1": 1, "a2": 2, "b1": 3, "b2": 4, "c1": 5, "c2": 6}
_CV_WORDS = {"native": 7, "mother tongue": 7, "muttersprache": 7, "fluent": 5,
             "fließend": 5, "verhandlungssicher": 5}
_LANGUAGES = {
    "German": r"(?:german|deutsch(?:kenntnisse)?)",
    "English": r"(?:english|englisch(?:kenntnisse)?)",
}
_LEVEL = r"(a1|a2|b1|b2|c1|c2|native|mother tongue|muttersprache|fluent|fließend|verhandlungssicher)"

# Only a marker that clearly belongs to the item: in brackets after it, or at its
# start. "A FastAPI service with basic login" must not lower FastAPI.
_WEAK = re.compile(r"\(\s*(?:learning|basics?|beginner|grundkenntnisse)\s*\)|"
                   r"^\W*(?:[\w& ]+:\s*)?(?:basics?|beginner|currently learning|grundkenntnisse)\b",
                   re.IGNORECASE)
_FILLER = set("""a an and or of in with the to for on is experience experienced knowledge
    skills skill familiarity familiar proficiency proficient understanding exposure ability
    able good strong solid basic first hands use using tools tool""".split())


def required_level(requirement: str) -> int | None:
    text = requirement.casefold()
    explicit = [LEVELS[x] for x in re.findall(r"\b([abc][12])\b", text)]
    if explicit:
        return min(explicit)  # "B1/B2" asks for at least B1
    if re.search(r"fluent|fließend|business|very good|sehr gut|proficien|verhandlungssicher|native", text):
        return LEVELS["c1"]
    if re.search(r"\bgood\b|\bgute?\b", text):
        return LEVELS["b2"]
    if re.search(r"\bbasic|grundkenntnisse", text):
        return LEVELS["a2"]
    return None


def cv_level(language: str, cv_text: str) -> int | None:
    name, text = _LANGUAGES[language], cv_text.casefold()
    found = re.findall(rf"\b{name}\b[ \t]*(?:level|niveau)?[ \t]*[:(\-–]?[ \t]*\b{_LEVEL}\b", text)
    found += re.findall(rf"\b{_LEVEL}\b[ \t]+(?:in[ \t]+)?{name}\b", text)
    return max((LEVELS.get(x) or _CV_WORDS[x] for x in found), default=None)


def _language_check(requirement: str, cv_text: str) -> tuple[str, str] | None:
    """(highest status allowed, reason), or None if the rule does not apply."""
    asked = [l for l, pattern in _LANGUAGES.items()
             if re.search(rf"\b{pattern}\b", requirement.casefold())]
    wanted = required_level(requirement)
    if not asked or wanted is None:
        return None
    outcomes = []
    for language in asked:
        have = cv_level(language, cv_text)
        if have is None:
            continue
        gap = wanted - have
        status = "matched" if gap <= 0 else "partial" if gap == 1 else "missing"
        level = next((k.upper() for k, v in LEVELS.items() if v == have), "native")
        outcomes.append((status, f"Your CV shows {language} {level}, below the level asked."))
    if not outcomes:
        return None
    either = re.search(r"\bor\b|\boder\b|/", requirement.casefold())
    pick = max if either and len(asked) > 1 else min
    return pick(outcomes, key=lambda o: RANK[o[0]])


def _words(text: str) -> set[str]:
    return {w.strip(".") for w in re.findall(r"[\w+#.]+", text.casefold())} - {""}


def _only_learning(requirement: str, cv_text: str) -> bool:
    """True if every place in the CV that names the skill marks it as weak."""
    skill = _words(requirement) - _FILLER
    if not skill:
        return False
    joined = re.sub(r"\n\s*\(", " (", cv_text)  # "RAG\n(learning)"
    places = [c for c in re.split(r"[\n,;|•]|(?<=[.!?])\s", joined) if skill <= _words(c)]
    return bool(places) and all(_WEAK.search(c) for c in places)


def limit_status(requirement: str, status: str, cv_text: str) -> tuple[str, str]:
    """Returns the status after the rules, and a reason if it was lowered."""
    language = _language_check(requirement, cv_text)
    if language:
        allowed, reason = language
    elif _only_learning(requirement, cv_text):
        allowed, reason = "partial", "Your CV shows this only as basic or still learning."
    else:
        return status, ""
    if RANK[allowed] < RANK[status]:
        return allowed, reason
    return status, ""
