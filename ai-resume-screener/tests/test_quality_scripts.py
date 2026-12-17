import pandas as pd
import pytest

from evaluation import accuracy_check as evaluate, bias_check as bias
from evaluation.shared import HERE


def test_every_labelled_case_has_a_cv():
    table = pd.read_csv(HERE / "labels.csv")
    assert len(table) == 30
    for case in table["case"].unique():
        assert (HERE / "cvs" / f"{case}.txt").exists()


def test_unlabelled_file_is_refused(tmp_path):
    path = tmp_path / "labels.csv"
    path.write_text("case,requirement,label\nen01,Python,\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="no valid label"):
        evaluate.load_labels(path)


def test_semicolon_file_and_metrics(tmp_path, fake_llm):
    path = tmp_path / "labels.csv"
    path.write_text("case;requirement;label\nen01;Python; Matched\nen01;FastAPI;missing\n",
                    encoding="utf-8-sig")
    llm = fake_llm([], [("R1", "matched", "Python"), ("R2", "matched", "Flask")])
    table = evaluate.predict(evaluate.load_labels(path), llm)
    accuracy, confusion, per_status = evaluate.summarise(table)
    assert accuracy == 0.5
    assert confusion.loc["missing", "matched"] == 1
    assert per_status.loc["matched", "precision"] == 0.5


def test_bias_run_with_masking_sends_identical_text(fake_llm):
    llm = fake_llm([], [("R1", "matched", "REST API")])
    table = bias.summarise(bias.run(llm))
    assert list(table["gap"]) == [0, 0]
    sent = [user for _, user, _ in llm.calls]
    assert len(set(sent[5:])) == 1 and len(set(sent[:5])) == 5
