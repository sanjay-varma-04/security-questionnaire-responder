import csv
import io
from pathlib import Path

from openpyxl import load_workbook

POLICY_DIR = Path(__file__).parent / "policies"
HEADER_SEARCH_ROWS = 20  # real questionnaires often have title rows above the header


def load_chunks(policy_dir: Path = POLICY_DIR) -> list[dict]:
    """Split each policy doc into one chunk per '## ' section."""
    chunks = []
    for path in sorted(policy_dir.glob("*.md")):
        heading, lines = None, []
        for line in path.read_text().splitlines() + ["## "]:
            if line.startswith("## "):
                text = "\n".join(lines).strip()
                if heading and text:
                    chunks.append({"source": f"{path.name} > {heading}", "text": text})
                heading, lines = line[3:].strip(), []
            elif heading:
                lines.append(line)
    return chunks


def read_questionnaire(filename: str, data: bytes) -> list[str]:
    """Questions from a .csv or .xlsx file: the column whose header is "question" (first sheet for Excel)."""
    if filename.lower().endswith(".xlsx"):
        sheet = load_workbook(io.BytesIO(data), read_only=True, data_only=True).active
        rows = [list(r) for r in sheet.iter_rows(values_only=True)]
    else:
        rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig"))))

    for i, row in enumerate(rows[:HEADER_SEARCH_ROWS]):
        headers = [str(c or "").strip().lower() for c in row]
        if "question" in headers:
            col = headers.index("question")
            cells = (r[col] if col < len(r) else None for r in rows[i + 1:])
            return [str(c).strip() for c in cells if c is not None and str(c).strip()]
    raise ValueError("The file needs a column with the header 'question'")
