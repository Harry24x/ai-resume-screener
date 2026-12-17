from types import SimpleNamespace as NS

import groq
import httpx
import pytest

from screener import settings
from screener.errors import ScreenerError
from screener.groq_client import GroqLLM
from screener.data_models import MatchList, RequirementList

GOOD = '{"title": "", "company": "", "requirements": [{"text": "Python", "kind": "must", "category": "skill"}]}'


def answer(content, finish="stop"):
    return NS(choices=[NS(message=NS(content=content), finish_reason=finish)])


def api_error(cls, status):
    request = httpx.Request("POST", "https://example.test")
    return cls("boom", response=httpx.Response(status, request=request), body=None)


def llm_with(*outcomes):
    used = []
    queue = list(outcomes)

    def create(**kwargs):
        used.append(kwargs["model"])
        outcome = queue.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    client = NS(chat=NS(completions=NS(create=create)))
    return GroqLLM("unused", client=client), used


def test_bad_answer_is_retried_on_the_same_model():
    llm, used = llm_with(answer("not json"), answer(GOOD))
    assert llm.ask("s", "u", RequirementList).requirements[0].text == "Python"
    assert used == [settings.PRIMARY_MODEL] * 2


def test_cut_off_answer_is_not_accepted():
    llm, used = llm_with(answer(GOOD, "length"), answer(GOOD))
    llm.ask("s", "u", RequirementList)
    assert len(used) == 2


def test_rate_limit_goes_to_the_fallback_model():
    llm, used = llm_with(api_error(groq.RateLimitError, 429), answer(GOOD))
    llm.ask("s", "u", RequirementList)
    assert used == [settings.PRIMARY_MODEL, settings.FALLBACK_MODEL]


def test_wrong_key_stops_at_once():
    llm, used = llm_with(api_error(groq.AuthenticationError, 401))
    with pytest.raises(ScreenerError, match="key"):
        llm.ask("s", "u", RequirementList)
    assert len(used) == 1


def test_limit_on_both_models_gives_a_clear_message():
    llm, _ = llm_with(*[api_error(groq.RateLimitError, 429)] * 2)
    with pytest.raises(ScreenerError, match="limit"):
        llm.ask("s", "u", RequirementList)


@pytest.mark.parametrize("schema", [RequirementList, MatchList])
def test_schemas_follow_groq_strict_rules(schema):
    def check(node):
        if isinstance(node, dict):
            if node.get("type") == "object":
                assert node["additionalProperties"] is False
                assert set(node["required"]) == set(node["properties"])
            for value in node.values():
                check(value)
        elif isinstance(node, list):
            for value in node:
                check(value)

    check(schema.model_json_schema())
