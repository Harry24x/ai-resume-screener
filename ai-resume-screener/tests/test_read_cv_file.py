import io

import pytest
from docx import Document

from screener.read_cv_file import extract_text
from screener.errors import ScreenerError


def word_file():
    document = Document()
    document.add_paragraph("Alex Example")
    table = document.add_table(rows=1, cols=3)
    table.cell(0, 0).text = "Skills"
    table.cell(0, 1).merge(table.cell(0, 2)).text = "Python, Docker"
    document.add_paragraph("Built a REST API.")
    buffer = io.BytesIO()
    document.save(buffer)
    buffer.seek(0)
    return buffer


def test_word_text_and_tables_in_order():
    assert extract_text(word_file(), "cv.DOCX").split("\n") == [
        "Alex Example", "Skills", "Python, Docker", "Built a REST API."
    ]


@pytest.mark.parametrize("name", ["cv.doc", "cv.txt", "cv"])
def test_other_types_are_refused(name):
    with pytest.raises(ScreenerError, match="PDF or a Word"):
        extract_text(io.BytesIO(b"x"), name)


@pytest.mark.parametrize("name", ["cv.pdf", "cv.docx"])
def test_broken_file_gives_a_clear_message(name):
    with pytest.raises(ScreenerError, match="could not be read"):
        extract_text(io.BytesIO(b"not really"), name)
