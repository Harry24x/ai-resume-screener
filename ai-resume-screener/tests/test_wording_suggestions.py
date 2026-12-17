import pytest

from screener.wording_suggestions import candidates, problem_with, suggest
from screener.data_models import Report, Result, Rewrite

LINE = "Built a dashboard in Power BI tracking 3 KPIs"


class Writer:
    """Returns the prepared drafts one after another and keeps what it was asked."""

    def __init__(self, *drafts):
        self.drafts, self.asked = list(drafts), []

    def ask(self, system, user, schema):
        self.asked.append(user)
        return Rewrite(suggestion=self.drafts.pop(0))


def item(requirement="KPI reporting", status="partial", quote=LINE, id="R1"):
    return Result(id=id, requirement=requirement, kind="must", status=status, quote=quote)


@pytest.mark.parametrize("draft, ok", [
    ("Tracking 3 KPIs with a dashboard built in Power BI", True),
    ("Tracking 3 KPIs in Power BI with SQL", False),          # new skill
    ("Led a Power BI dashboard tracking 3 KPIs", False),      # bigger role
    ("Built a Power BI dashboard tracking 30 KPIs", False),   # changed number
    ("Built a Power BI dashboard tracking KPIs", False),      # lost number
    (LINE + ".", False),                                      # no change
])
def test_check(draft, ok):
    assert (problem_with(LINE, draft) == "") is ok


def test_limiting_words_must_stay():
    assert "basic" in problem_with("Basic use of Docker in a project", "Use of Docker in a project")


def test_graph_retries_with_the_reason_then_accepts():
    writer = Writer("Led KPI work", "Tracking 3 KPIs with a Power BI dashboard")
    [result] = suggest([item()], writer)
    assert result["suggestion"] == "Tracking 3 KPIs with a Power BI dashboard"
    assert result["attempts"] == 2 and "led" in writer.asked[1]


def test_graph_gives_up_after_three_drafts():
    [result] = suggest([item()], Writer("Used SQL", "Used Java", "Used Rust"))
    assert result["suggestion"] == "" and result["attempts"] == 3


def test_only_lines_that_wording_can_help():
    cv = f"{LINE}\nBasic use of Docker\nGerman B1"
    report = Report(score=0, results=[
        item(),
        item("Docker", quote="Basic use of Docker", id="R2"),
        item("German C1", quote="German B1", id="R3"),
        item("SQL", status="missing", quote="", id="R4"),
        item("Power BI", status="matched", id="R5"),
    ])
    assert [r.id for r in candidates(report, cv)] == ["R1"]
