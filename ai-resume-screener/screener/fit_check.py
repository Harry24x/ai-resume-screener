"""Job advert -> requirements -> evidence -> quote check -> score."""

from . import prompts, settings
from .errors import ScreenerError
from .privacy_masking import mask
from .quote_check import quote_in_cv
from .status_rules import limit_status
from .data_models import MatchList, Report, RequirementList, Result
from .scoring import score


def check_fit(cv_text: str, job_text: str, llm, name: str = "", masking: bool = True) -> Report:
    _check_length("CV", cv_text, settings.MAX_CV_CHARS)
    _check_length("job advert", job_text, settings.MAX_JOB_CHARS)

    # Step 1 does not see the CV, so the CV cannot change what the job asks for.
    advert = llm.ask(
        prompts.EXTRACT.format(limit=settings.MAX_REQUIREMENTS),
        f"<job_advert>\n{job_text}\n</job_advert>",
        RequirementList,
    )
    found = advert.requirements
    if not found:
        raise ScreenerError("No requirements found. Is this the full job advert?")

    kept = found[: settings.MAX_REQUIREMENTS]
    numbered = {f"R{i}": item for i, item in enumerate(kept, start=1)}

    results = assess(cv_text, numbered, llm, name=name, masking=masking)
    results.dropped_requirements = len(found) - len(kept)
    results.title, results.company = advert.title.strip()[:90], advert.company.strip()[:60]
    return results


def assess(cv_text: str, numbered: dict, llm, name: str = "", masking: bool = True) -> Report:
    """Step 2: find evidence for a fixed list of requirements, check it, score it."""
    removed = {}
    if masking:
        cv_text, removed = mask(cv_text, name)

    listing = "\n".join(f"{key}: {item.text}" for key, item in numbered.items())
    matches = llm.ask(
        prompts.MATCH,
        f"<requirements>\n{listing}\n</requirements>\n\n<cv>\n{cv_text}\n</cv>",
        MatchList,
    ).matches

    by_id = {}
    for match in matches:
        by_id.setdefault(match.id, match)
    if not set(numbered) & set(by_id):
        raise ScreenerError("The AI answer did not fit the requirements. Please try again.")

    results = []
    for key, item in numbered.items():
        result = Result(id=key, requirement=item.text, kind=item.kind, status="missing",
                        category=item.category)
        match = by_id.get(key)
        if match is None:
            result.note = "The model did not assess this one."
        else:
            result.note = match.note
            if match.status != "missing":
                if quote_in_cv(match.quote, cv_text):
                    result.status, result.quote = match.status, match.quote
                else:
                    result.quote_rejected = True
                    result.note = "No matching line found in your CV."
        status, reason = limit_status(result.requirement, result.status, cv_text)
        if reason:
            result.status, result.note = status, reason
            if status == "missing":
                result.quote = ""
        results.append(result)

    return Report(score=score(results), results=results, masked=removed)


def _check_length(name: str, text: str, limit: int) -> None:
    if not text.strip():
        raise ScreenerError(f"The {name} is empty.")
    if len(text) > limit:
        raise ScreenerError(
            f"The {name} has {len(text):,} characters; the limit is {limit:,}. "
            "Please shorten it."
        )
