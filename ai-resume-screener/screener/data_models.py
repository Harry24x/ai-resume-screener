"""The shape of the data. The same classes describe the output to the model
(as JSON Schema) and check what comes back."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

Kind = Literal["must", "nice"]
Status = Literal["matched", "partial", "missing"]
Category = Literal["skill", "experience", "domain"]


class Strict(BaseModel):
    # extra="forbid" puts "additionalProperties": false into the schema,
    # which Groq's strict mode requires. Fields have no defaults so that
    # every one of them is listed as required.
    model_config = ConfigDict(extra="forbid")


# --- what the model returns -------------------------------------------------

class ExtractedRequirement(Strict):
    text: str
    kind: Kind
    category: Category


class RequirementList(Strict):
    title: str
    company: str
    requirements: list[ExtractedRequirement]


class Match(Strict):
    id: str
    status: Status
    quote: str
    note: str


class MatchList(Strict):
    matches: list[Match]


class Rewrite(Strict):
    suggestion: str


# --- what the app shows -----------------------------------------------------

class Result(BaseModel):
    id: str
    requirement: str
    kind: Kind
    status: Status
    quote: str = ""
    note: str = ""
    quote_rejected: bool = False
    category: Category = "skill"
    found_in: str = ""  # CV section that holds the quote, filled in by code


class Report(BaseModel):
    score: int
    title: str = ""
    company: str = ""
    results: list[Result]
    dropped_requirements: int = 0
    masked: dict[str, int] = {}  # personal details removed, by kind
