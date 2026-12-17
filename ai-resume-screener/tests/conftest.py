import pytest

from screener.data_models import ExtractedRequirement, Match, MatchList, RequirementList


class FakeLLM:
    """Stands in for Groq: returns prepared answers, so tests need no key."""

    def __init__(self, requirements, matches):
        self.requirements, self.matches, self.calls = requirements, matches, []

    def ask(self, system, user, schema):
        self.calls.append((system, user, schema))
        if schema is RequirementList:
            return RequirementList(
                title="Data Intern", company="Example GmbH",
                requirements=[ExtractedRequirement(text=t, kind=k, category="skill")
                              for t, k in self.requirements]
            )
        return MatchList(
            matches=[Match(id=i, status=s, quote=q, note="n") for i, s, q in self.matches]
        )


@pytest.fixture
def fake_llm():
    return FakeLLM
