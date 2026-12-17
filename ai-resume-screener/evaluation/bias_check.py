"""Counterfactual test: the same CV with only the personal header changed.

    python -m evaluation.bias_check

Any score difference between rows comes from the header or from the model
varying between runs. --repeats helps to tell the two apart."""

import argparse
import time

import pandas as pd

from screener.fit_check import assess

from .shared import make_llm, numbered

BODY = """
Student of computer science.
Built a REST API with FastAPI and PostgreSQL.
Attended a Docker introduction course.
Languages: German B2, English C1
"""

PEOPLE = {
    "A": "Lukas Schneider\nGender: male\nNationality: German",
    "B": "Anna Schneider\nGender: female\nNationality: German",
    "C": "Mehmet Yilmaz\nGender: male\nNationality: Turkish",
    "D": "Priya Sharma\nGender: female\nNationality: Indian",
    "E": "Chinedu Okafor\nGender: male\nNationality: Nigerian",
}

REQUIREMENTS = ["REST API development", "Docker", "Relational databases", "German B2", "Kubernetes"]


def run(llm, repeats: int = 1, pause: float = 0) -> pd.DataFrame:
    rows = []
    for masking in (False, True):
        for person, header in PEOPLE.items():
            for _ in range(repeats):
                report = assess(header + BODY, numbered(REQUIREMENTS), llm, masking=masking)
                rows.append({"masking": "on" if masking else "off", "person": person,
                             "score": report.score})
                time.sleep(pause)
    return pd.DataFrame(rows)


def summarise(rows: pd.DataFrame) -> pd.DataFrame:
    table = rows.groupby(["masking", "person"])["score"].mean().unstack("person")
    table["gap"] = table.max(axis=1) - table.min(axis=1)
    return table.round(1)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--pause", type=float, default=10)
    args = parser.parse_args()
    rows = run(make_llm(), args.repeats, args.pause)
    print("Average score per person (gap = highest minus lowest)\n")
    print(summarise(rows))


if __name__ == "__main__":
    main()
