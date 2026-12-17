"""Suggests clearer wording for a CV line that only partly shows a requirement.

A small LangGraph loop:  draft -> check -> done, or draft again with the reason.
The check is plain code. A suggestion may reorder and tighten a line, but it may
not add a word, a number or a claim that the line does not already contain."""

import re
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from . import prompts
from .status_rules import limit_status
from .data_models import Report, Result, Rewrite

MAX_ATTEMPTS = 3
MAX_LINES = 3  # one click stays inside the free plan's limits

# Words that carry no claim, so they may appear although the line lacks them.
_JOINING = set("""a an and the of to in on for with by from as at that which using used use
    via into including is was were are it its also
    der die das und mit von für in im auf zu bei als durch ein eine einen""".split())
# Words that limit a claim. Dropping one would make the line sound bigger.
_LIMITING = set("""basic basics learning assisted helped supported contributed team co
    course expected planned prototype grundkenntnisse unterstützt mitgearbeitet""".split())


class State(TypedDict):
    requirement: str
    line: str
    suggestion: str
    problem: str
    attempts: int


def _words(text: str) -> set[str]:
    return set(re.findall(r"[^\W\d_][\w+#]*", text.casefold()))


def _numbers(text: str) -> list[str]:
    return sorted(n.rstrip(".,") for n in re.findall(r"\d[\d.,]*%?", text))


def problem_with(line: str, suggestion: str) -> str:
    """Why the suggestion is not acceptable, or an empty string."""
    plain = lambda t: " ".join(t.casefold().split()).strip(" .•-")
    if not suggestion.strip() or plain(suggestion) == plain(line):
        return "Nothing was changed."
    added = sorted(_words(suggestion) - _words(line) - _JOINING)
    if added:
        return f"These words are not in the line: {', '.join(added)}."
    if _numbers(suggestion) != _numbers(line):
        return "Every number must be kept exactly, and none added."
    lost = sorted((_words(line) & _LIMITING) - _words(suggestion))
    if lost:
        return f"Keep these words: {', '.join(lost)}."
    return ""


def build_graph(llm):
    def draft(state: State) -> dict:
        user = f"<requirement>\n{state['requirement']}\n</requirement>\n<line>\n{state['line']}\n</line>"
        if state["problem"]:
            user += f"\n<rejected_because>\n{state['problem']}\n</rejected_because>"
        answer = llm.ask(prompts.REWRITE, user, Rewrite)
        return {"suggestion": answer.suggestion.strip(), "attempts": state["attempts"] + 1}

    def check(state: State) -> dict:
        return {"problem": problem_with(state["line"], state["suggestion"])}

    def next_step(state: State) -> str:
        if not state["problem"] or state["attempts"] >= MAX_ATTEMPTS:
            return END
        return "draft"

    graph = StateGraph(State)
    graph.add_node("draft", draft)
    graph.add_node("check", check)
    graph.add_edge(START, "draft")
    graph.add_edge("draft", "check")
    graph.add_conditional_edges("check", next_step, ["draft", END])
    return graph.compile()


def candidates(report: Report, cv_text: str) -> list[Result]:
    """Partly shown items where wording could help. A lower language level or a
    skill still being learned cannot be fixed by rewriting."""
    return [r for r in report.results
            if r.status == "partial" and r.quote
            and limit_status(r.requirement, "matched", cv_text)[0] == "matched"][:MAX_LINES]


def suggest(items: list[Result], llm) -> list[dict]:
    """One entry per item. "suggestion" is empty if no draft passed the check."""
    graph = build_graph(llm)
    out = []
    for item in items:
        line = " ".join(item.quote.split())
        end = graph.invoke({"requirement": item.requirement, "line": line,
                            "suggestion": "", "problem": "", "attempts": 0})
        out.append({"requirement": item.requirement, "line": line,
                    "suggestion": "" if end["problem"] else end["suggestion"],
                    "attempts": end["attempts"]})
    return out
