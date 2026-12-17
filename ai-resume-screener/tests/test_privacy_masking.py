import pytest

from screener.privacy_masking import guess_name, mask
from screener.fit_check import check_fit

CV = """Alex Beispiel | Lebenslauf
Musterstraße 12a, 93047 Regensburg
alex.beispiel@example.com | +49 170 1234567 | github.com/alexb
Geburtsdatum: 01.02.2003 | Staatsangehörigkeit: indisch
Werkstudent 10/2023 - 03/2025, 2019 - 2021, Python 3.12, 200000 rows
Alex built a FastAPI service."""


def test_personal_details_are_removed():
    text, found = mask(CV)
    for secret in ["Alex", "Beispiel", "Musterstraße", "93047", "@", "1234567", "github",
                   "01.02.2003", "indisch"]:
        assert secret not in text
    assert found == {"EMAIL": 1, "LINK": 1, "PHONE": 1, "ADDRESS": 1, "CITY": 1,
                     "PERSONAL": 2, "NAME": 2}


def test_dates_and_skills_stay():
    text, _ = mask(CV)
    for keep in ["10/2023 - 03/2025", "2019 - 2021", "Python 3.12", "200000 rows", "FastAPI"]:
        assert keep in text


@pytest.mark.parametrize("first", ["Lebenslauf", "Software Developer", "Curriculum Vitae", ""])
def test_headings_are_not_taken_for_names(first):
    assert guess_name(first) == ""


def test_given_name_is_used():
    text, _ = mask("CV\nWork of priya at X", name="Priya")
    assert "priya" not in text


def test_model_only_receives_the_masked_cv(fake_llm):
    llm = fake_llm([("FastAPI", "must")], [("R1", "matched", "built a FastAPI service")])
    report = check_fit(CV, "job", llm)
    sent = llm.calls[1][1]
    assert "example.com" not in sent and "[EMAIL]" in sent
    assert report.results[0].status == "matched" and report.masked["EMAIL"] == 1


@pytest.mark.parametrize("line", [
    "Spring 6, Spring Boot 3", "Monitoring 24 servers", "trained on 50000 Images",
    "processed, 20000 Records per day",
])
def test_technical_text_is_not_taken_for_an_address(line):
    assert mask("CV\n" + line)[0] == "CV\n" + line


@pytest.mark.parametrize("address", [
    "Dr.-Beispiel Straße 1, 12345 Musterstadt", "Regensburger Str. 5 | 93047 Regensburg",
    "Gartenweg 3\nD-10115 Berlin",
])
def test_address_formats(address):
    text, found = mask("CV\n" + address)
    assert found == {"ADDRESS": 1, "CITY": 1}
    assert not any(c.isdigit() for c in text)
