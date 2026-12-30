"""AI quality gate. Scores the system against a labeled questionnaire.

  python tools/eval.py          # search only: fast, no LLM, runs in CI
  python tools/eval.py --llm    # full pipeline with the LLM (run locally)

A row with an empty expected_source must be flagged NEEDS_REVIEW.
Exits with code 1 if accuracy is below --min-accuracy or any uncovered question gets answered.
"""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))

from ai_engineering.answer import MIN_SCORE, answer_question  # noqa: E402
from ai_engineering.search import PolicyIndex  # noqa: E402

DEFAULT_FILE = ROOT / "app/data_engineering/questionnaires/sample.csv"


def load_rows(path=DEFAULT_FILE) -> list[dict]:
    with open(path) as f:
        return list(csv.DictReader(f))


def is_correct(expected: str, citations: list[str]) -> bool:
    """Covered question: the expected policy must be cited. Uncovered (blank): nothing may be cited."""
    return expected in citations if expected else not citations


def predict_search_only(index, question: str) -> list[str]:
    hits = index.search(question)
    return [c["source"] for _, c in hits] if hits and hits[0][0] >= MIN_SCORE else []


def predict_with_llm(index, question: str) -> list[str]:
    return answer_question(index, question)["citations"]


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--file", default=DEFAULT_FILE)
    p.add_argument("--llm", action="store_true", help="run the full pipeline including the LLM")
    p.add_argument("--min-accuracy", type=float, default=0.9)
    args = p.parse_args()

    index = PolicyIndex.build()
    predict = predict_with_llm if args.llm else predict_search_only
    correct = made_up = 0
    rows = load_rows(args.file)

    for r in rows:
        expected, got = r["expected_source"].strip(), predict(index, r["question"])
        ok = is_correct(expected, got)
        correct += ok
        made_up += bool(got and not expected)
        print(f"{'PASS' if ok else 'FAIL'}  {r['question'][:60]:60}  got: {'; '.join(got)[:70] or 'NEEDS_REVIEW'}")

    accuracy = correct / len(rows)
    print(f"\nMode: {'full (LLM)' if args.llm else 'search only'}  Accuracy: {correct}/{len(rows)} = {accuracy:.0%}  "
          f"Answers to uncovered questions: {made_up}")
    if accuracy < args.min_accuracy or made_up:
        print(f"QUALITY GATE FAILED (need >= {args.min_accuracy:.0%} accuracy and 0 answers to uncovered questions)")
        return 1
    print("QUALITY GATE PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
