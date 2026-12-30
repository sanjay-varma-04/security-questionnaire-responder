import io

import pytest
from openpyxl import Workbook

from data_engineering.ingest import load_chunks, read_questionnaire


def xlsx(rows) -> bytes:
    wb = Workbook()
    for row in rows:
        wb.active.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_policy_docs_split_by_section():
    chunks = load_chunks()
    assert "encryption_policy.md > Encryption at Rest" in [c["source"] for c in chunks]
    assert all(c["text"] for c in chunks)


def test_csv_with_quoted_commas():
    data = b'id,Question\n1,"Is data encrypted at rest? If so, how?"\n2,\n3,Do you use MFA?\n'
    assert read_questionnaire("q.csv", data) == ["Is data encrypted at rest? If so, how?", "Do you use MFA?"]


def test_excel_with_title_rows_and_blank_cells():
    data = xlsx([["Vendor Security Questionnaire"], [], ["#", "Category", "Question", "Answer"],
                 [1, "Crypto", "Is data encrypted at rest?", None], [2, "IAM", None, None],
                 [3, "IAM", "Do you use MFA?", None]])
    assert read_questionnaire("Vendor Review.XLSX", data) == ["Is data encrypted at rest?", "Do you use MFA?"]


def test_missing_question_column_is_a_clear_error():
    with pytest.raises(ValueError, match="question"):
        read_questionnaire("q.csv", b"id,text\n1,hello\n")
