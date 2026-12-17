import pytest

from screener.quote_check import quote_in_cv

CV = """Skills: Python, JavaScript, C++
• Built a REST API with FastAPI and
  PostgreSQL for a full-
  stack app.
Werkstudent in der Softwareentwick-
lung (Prüfung von Schnittstellen)"""


@pytest.mark.parametrize("quote", [
    "Built a REST API with FastAPI and PostgreSQL",  # line break
    "built a rest api",                              # capitals
    "full-stack app",                                # hyphen kept
    "Softwareentwicklung",                           # hyphen removed
    "Prüfung von Schnittstellen",                    # German
    "C++",
    "Python, JavaScript, C++.",
])
def test_real_quotes_are_accepted(quote):
    assert quote_in_cv(quote, CV)


@pytest.mark.parametrize("quote", [
    "Built a GraphQL API",  # invented
    "Java",                 # only inside JavaScript
    "C",                    # too short
    "",
    "Python ... FastAPI",   # joined pieces
])
def test_invented_quotes_are_rejected(quote):
    assert not quote_in_cv(quote, CV)
