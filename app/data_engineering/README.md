# Data Engineering

| What | Where |
|---|---|
| Ingestion: split each policy doc into one chunk per `## ` section | [`ingest.py`](ingest.py) `load_chunks` |
| Read questionnaires: `.csv` or `.xlsx`, finds the `question` header even below title rows | [`ingest.py`](ingest.py) `read_questionnaire` |
| Source documents (mock policies for a fictional company, Acme Cloud). Use your own with `POLICY_DIR` | [`policies/`](policies/) |
| Labeled dataset: 25 questions with the expected policy section (empty = should be flagged) | [`questionnaires/sample.csv`](questionnaires/sample.csv) |

## Why chunk by section

Each section answers one topic (e.g. "Encryption at Rest"), so a citation points to exactly one place a reviewer can check.

## Not built yet

Policy docs in other formats (PDF, Word, Confluence), scheduled re-ingestion when policies change, and a database instead of files.
