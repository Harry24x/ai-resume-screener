"""The score is arithmetic, not a model's opinion."""

from .data_models import Result

WEIGHT = {"must": 2, "nice": 1}
CREDIT = {"matched": 1.0, "partial": 0.5, "missing": 0.0}


def score(results: list[Result]) -> int:
    total = sum(WEIGHT[r.kind] for r in results)
    if total == 0:
        return 0
    earned = sum(WEIGHT[r.kind] * CREDIT[r.status] for r in results)
    return int(100 * earned / total + 0.5)  # round half up
