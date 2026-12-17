import pytest

from screener import settings
from screener.errors import ScreenerError
from screener.fit_check import check_fit
from screener.data_models import Result
from screener.scoring import score

CV = "Built APIs with FastAPI. Basic Docker use."
REQS = [("FastAPI", "must"), ("Docker", "must"), ("Kubernetes", "nice")]


def test_report_and_score(fake_llm):
    llm = fake_llm(REQS, [
        ("R1", "matched", "Built APIs with FastAPI"),
        ("R2", "partial", "Basic Docker use"),
        ("R3", "missing", ""),
    ])
    report = check_fit(CV, "job", llm)
    assert [r.status for r in report.results] == ["matched", "partial", "missing"]
    assert report.score == 60  # (2 + 1 + 0) of 5


def test_invented_evidence_counts_as_missing(fake_llm):
    llm = fake_llm(REQS, [("R1", "matched", "Five years of Kubernetes")])
    report = check_fit(CV, "job", llm)
    first = report.results[0]
    assert (first.status, first.quote, first.quote_rejected) == ("missing", "", True)
    assert report.score == 0


def test_skipped_requirement_is_missing_and_unknown_id_ignored(fake_llm):
    llm = fake_llm(REQS, [("R1", "matched", "FastAPI"), ("R9", "matched", "Docker")])
    report = check_fit(CV, "job", llm)
    assert len(report.results) == 3
    assert report.results[1].status == "missing"


def test_first_call_never_sees_the_cv(fake_llm):
    llm = fake_llm(REQS, [("R1", "missing", "")])
    check_fit(CV, "job", llm)
    assert CV not in llm.calls[0][1]


def test_too_many_requirements_are_reported(fake_llm):
    many = [(f"skill {i}", "must") for i in range(settings.MAX_REQUIREMENTS + 3)]
    report = check_fit(CV, "job", fake_llm(many, [("R1", "missing", "")]))
    assert report.dropped_requirements == 3


@pytest.mark.parametrize("cv, job", [
    ("", "job"),
    ("cv", "  "),
    ("x" * (settings.MAX_CV_CHARS + 1), "job"),
    ("cv", "x" * (settings.MAX_JOB_CHARS + 1)),
])
def test_bad_input_is_rejected_before_any_call(fake_llm, cv, job):
    llm = fake_llm(REQS, [])
    with pytest.raises(ScreenerError):
        check_fit(cv, job, llm)
    assert llm.calls == []


def test_score_of_nothing_is_zero():
    assert score([]) == 0
    assert score([Result(id="R1", requirement="x", kind="nice", status="matched")]) == 100
