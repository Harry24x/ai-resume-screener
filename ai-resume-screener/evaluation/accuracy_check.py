"""Compares the model's statuses with hand-written labels.

    python -m evaluation.accuracy_check

Fill the "label" column of labels.csv first: matched, partial or missing.
Label from the CV yourself, before you look at any model output."""

import argparse
import sys
import time

import pandas as pd

from screener.fit_check import assess

from .shared import HERE, make_llm, numbered

STATUSES = ["matched", "partial", "missing"]


def load_labels(path) -> pd.DataFrame:
    # sep=None also reads the ";" files that German Excel writes.
    table = pd.read_csv(path, sep=None, engine="python", encoding="utf-8-sig",
                        keep_default_na=False)
    table["label"] = table["label"].str.strip().str.lower()
    bad = table[~table["label"].isin(STATUSES)]
    if not bad.empty:
        sys.exit(f"{len(bad)} rows have no valid label ({', '.join(STATUSES)}). "
                 f"First case: {bad.iloc[0]['case']}")
    return table


def predict(table: pd.DataFrame, llm, pause: float = 0) -> pd.DataFrame:
    table = table.copy()
    for case, rows in table.groupby("case", sort=False):
        cv = (HERE / "cvs" / f"{case}.txt").read_text(encoding="utf-8")
        report = assess(cv, numbered(rows["requirement"]), llm, masking=True)
        table.loc[rows.index, "predicted"] = [r.status for r in report.results]
        table.loc[rows.index, "quote_rejected"] = [r.quote_rejected for r in report.results]
        time.sleep(pause)
    return table


def summarise(table: pd.DataFrame) -> tuple[float, pd.DataFrame, pd.DataFrame]:
    accuracy = float((table["label"] == table["predicted"]).mean())
    confusion = pd.crosstab(table["label"], table["predicted"]).reindex(
        index=STATUSES, columns=STATUSES, fill_value=0
    )
    right = pd.Series({s: confusion.loc[s, s] for s in STATUSES})
    per_status = pd.DataFrame({
        "precision": right / confusion.sum(axis=0).replace(0, float("nan")),
        "recall": right / confusion.sum(axis=1).replace(0, float("nan")),
    }).round(2)
    return accuracy, confusion, per_status


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-accuracy", type=float, default=0.0, help="fail below this (0 to 1)")
    parser.add_argument("--pause", type=float, default=10, help="seconds between CVs")
    args = parser.parse_args()

    table = load_labels(HERE / "labels.csv")
    table = predict(table, make_llm(), args.pause)
    accuracy, confusion, per_status = summarise(table)

    print(f"\nPairs: {len(table)}   Accuracy: {accuracy:.0%}   "
          f"Rejected quotes: {int(table['quote_rejected'].sum())}\n")
    print("Rows = your label, columns = model\n", confusion, "\n")
    print(per_status, "\n")
    wrong = table[table["label"] != table["predicted"]]
    if not wrong.empty:
        print(wrong[["case", "requirement", "label", "predicted"]].to_string(index=False))
    table.to_csv(HERE / "results.csv", index=False)
    if accuracy < args.min_accuracy:
        sys.exit(1)


if __name__ == "__main__":
    main()
