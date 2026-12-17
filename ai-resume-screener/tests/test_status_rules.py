import pytest

from screener.fit_check import check_fit
from screener.status_rules import cv_level, limit_status

CV = """Jane Doe
Built a REST API with FastAPI
AI & APIs: Prompt Engineering, RAG
(learning), LangChain (learning)
Tools: Basic use of Docker, Git
Languages: German B1 (B2 course in progress), English C2, Hindi (native)"""


@pytest.mark.parametrize("requirement, expected", [
    ("German B1", "matched"),
    ("German B2", "partial"),             # one level below; a running course is not the level
    ("German C1", "missing"),             # two levels below
    ("Fluent German", "missing"),
    ("Good German skills", "partial"),
    ("Fluent English", "matched"),
    ("German C1 or English C1", "matched"),
    ("German C1 and English C1", "missing"),
    ("German B1/B2", "matched"),
    ("RAG", "partial"),                   # marker on the next PDF line
    ("Experience with LangChain", "partial"),
    ("Docker", "partial"),
    ("Git", "matched"),
    ("FastAPI", "matched"),
    ("REST API development", "matched"),  # no rule applies
])
def test_rules_lower_the_status(requirement, expected):
    assert limit_status(requirement, "matched", CV)[0] == expected


def test_rules_never_raise_a_status():
    assert limit_status("German B1", "missing", CV) == ("missing", "")
    assert limit_status("Fluent English", "partial", CV) == ("partial", "")


def test_unknown_level_is_left_to_the_model():
    assert cv_level("German", "Worked in Germany") is None
    assert limit_status("German C1", "matched", "Speaks German daily")[0] == "matched"


def test_generous_model_cannot_give_full_score(fake_llm):
    llm = fake_llm(
        [("German C1", "must"), ("Docker", "must"), ("REST API", "must")],
        [("R1", "matched", "German B1"), ("R2", "matched", "Basic use of Docker"),
         ("R3", "matched", "Built a REST API")],
    )
    report = check_fit(CV, "A job advert", llm, masking=False)
    assert [r.status for r in report.results] == ["missing", "partial", "matched"]
    assert report.results[0].quote == ""
    assert report.score == 50


def test_basic_on_another_thing_does_not_spill_over():
    cv = "Built a FastAPI service with basic login. Basic Docker use."
    assert limit_status("FastAPI", "matched", cv)[0] == "matched"
    assert limit_status("Docker", "matched", cv)[0] == "partial"
