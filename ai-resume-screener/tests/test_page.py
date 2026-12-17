import io

from docx import Document
from streamlit.testing.v1 import AppTest

import page_parts
from screener.layout_checks import analyse
from screener.quote_location import locate
from screener.data_models import Report, Result
from screener.cv_sections import section_of

CV = """Jane Doe
jane@example.com
EDUCATION
B.Sc. Computer Science 10/2023
WORK EXPERIENCE
Built a REST
API in Python
SKILLS
Docker"""


def result(n, **kwargs):
    base = {"id": f"R{n}", "requirement": f"req {n}", "kind": "must", "status": "matched"}
    return Result(**{**base, **kwargs})


def report(*results, **kwargs):
    return Report(score=40, results=list(results), **kwargs)


def test_app_starts_with_compare_disabled():
    app = AppTest.from_file("../app.py").run(timeout=30)
    assert not app.exception
    assert next(b for b in app.button if b.key == "compare").disabled


def test_quote_location():
    text = "Intro\nBuilt REST APIs with Fast-\nAPI and Spring"
    start, end = locate("Built REST APIs with FastAPI", text)
    assert text[start:end] == "Built REST APIs with Fast-\nAPI"
    assert locate("Built something else", text) is None


def test_section_of_a_quote():
    assert section_of("Built a REST API", CV) == "Experience"
    assert section_of("B.Sc. Computer Science", CV) == "Education"
    assert section_of("not there at all", CV) == ""


def _docx(text, table=False):
    document = Document()
    for line in text.split("\n"):
        document.add_paragraph(line)
    if table:
        document.add_table(rows=2, cols=2)
    data = io.BytesIO()
    document.save(data)
    return data


def test_layout_checks():
    ok = {c["label"]: c["ok"] for c in analyse(_docx(CV), "cv.docx", CV)["checks"]}
    assert all(ok.values()), ok
    bad_text = "Jane\nHobbies\n10/2023 and March 2024"
    bad = {c["label"]: c["ok"] for c in analyse(_docx(bad_text, table=True), "cv.docx", bad_text)["checks"]}
    assert [k for k, v in bad.items() if not v] == [
        "Standard headings", "Consistent dates", "No tables", "Email address"]


def test_html_is_escaped():
    bad = "<img src=x onerror=alert(1)>"
    r = report(result(1, requirement=bad, quote=bad, status="partial", note=bad), title=bad)
    html = (page_parts.hero(r) + page_parts.overview(r) + page_parts.title_block(bad, bad) + page_parts.message(bad)
            + page_parts.file_card(bad, 10, 1) + page_parts.diff_card({"requirement": bad, "line": bad, "suggestion": bad + " x"}))
    assert "<img" not in html and "&lt;img" in html
    assert "![" not in page_parts.plain_label("![x](http://evil)")


def test_overview_groups_and_labels():
    r = report(result(1, category="domain", status="missing"),
               result(2, category="skill", found_in="Projects"))
    html = page_parts.overview(r)
    assert html.index("Hard Skills") < html.index("Domain Keywords")
    assert "Found in Projects" in html and "Missing" in html
    assert "Experience &" not in html


def test_diff_marks_only_changes():
    before, after = page_parts.diff("Built a tool in Python", "In Python built a tool")
    assert "<del>" in before and "<ins>" in after and "a tool" in after


def test_drafts_and_export():
    entry = {"id": "a", "date": "17 Dec 2026", "title": "Intern", "company": "X",
             "report": report(result(1)).model_dump(),
             "rewrites": [{"suggestion": "New line", "state": "accepted"}]}
    assert "<b>1</b><span>Drafts</span>" in page_parts.tiles([entry])
    assert "- New line" in page_parts.export_text(entry)
