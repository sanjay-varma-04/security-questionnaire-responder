"""Inference optimization benchmark.

Runs the labeled questionnaire through the full pipeline under different serving settings, and reports
accuracy (an optimization must not lower it), latency, throughput and tokens.

  .venv/bin/python tools/benchmark.py                              # all experiments with CHAT_MODEL
  .venv/bin/python tools/benchmark.py --models granite,llama3.2    # also compare models (baseline settings)
"""
import argparse
import json
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))

from ai_engineering import answer, llm  # noqa: E402
from ai_engineering.search import get_index  # noqa: E402
from eval import DEFAULT_FILE, is_correct, load_rows  # noqa: E402  (tools/eval.py)

EXPERIMENTS = [
    ("baseline", {}),
    ("cap output tokens (num_predict=120)", {"NUM_PREDICT": 120}),
    ("fewer policy sections in prompt (top_k=2)", {"TOP_K": 2}),
    ("parallel requests (4 workers)", {"WORKERS": 4}),
    ("response cache (same questionnaire again)", {"CACHE": True}),
]


def configure(model: str, settings: dict) -> None:
    llm.CHAT_MODEL = model
    llm.NUM_PREDICT = settings.get("NUM_PREDICT", 0)
    llm.CACHE_SIZE = 512 if settings.get("CACHE") else 0
    llm._cache.clear()
    answer.TOP_K = settings.get("TOP_K", 3)


def run(rows: list[dict], workers: int = 1) -> dict:
    def one(row):
        stats, start = {}, time.perf_counter()
        result = answer.answer_question(get_index(), row["question"], stats)
        return row, result, time.perf_counter() - start, stats

    start = time.perf_counter()
    with ThreadPoolExecutor(workers) as pool:
        out = list(pool.map(one, rows))
    total = time.perf_counter() - start

    latencies = sorted(o[2] for o in out)
    calls = [o[3] for o in out if o[3] and not o[3].get("cached")]
    gen_s = sum(c.get("generate_seconds", 0) for c in calls)  # only Ollama reports this
    return {
        "accuracy": sum(is_correct(r["expected_source"].strip(), res["citations"]) for r, res, _, _ in out) / len(out),
        "made_up": sum(bool(res["citations"]) and not r["expected_source"].strip() for r, res, _, _ in out),
        "total_s": round(total, 1),
        "avg_s": round(statistics.mean(latencies), 2),
        "p95_s": round(latencies[int(0.95 * (len(latencies) - 1))], 2),
        "llm_calls": len(calls),
        "avg_prompt_tokens": round(statistics.mean(c["prompt_tokens"] for c in calls)) if calls else 0,
        "avg_output_tokens": round(statistics.mean(c["output_tokens"] for c in calls)) if calls else 0,
        "tokens_per_s": round(sum(c["output_tokens"] for c in calls) / gen_s, 1) if gen_s else 0,
    }


def cold_start(model: str, question: str) -> float:
    """Unload the model, then time one request (includes loading the model into memory)."""
    configure(model, {})
    llm.unload_model()
    start = time.perf_counter()
    answer.answer_question(get_index(), question)
    return round(time.perf_counter() - start, 1)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--models", default=llm.CHAT_MODEL, help="comma-separated Ollama models")
    p.add_argument("--file", default=DEFAULT_FILE)
    p.add_argument("--only", help="run only experiments whose name contains this text")
    p.add_argument("--out", default=ROOT / ".runtime/benchmark.json")
    args = p.parse_args()
    experiments = [e for e in EXPERIMENTS if not args.only or args.only in e[0]]

    rows, models = load_rows(args.file), args.models.split(",")
    answerable = next(r["question"] for r in rows if r["expected_source"].strip())
    results = []

    for i, model in enumerate(models):
        print(f"\n== {model}: cold start {cold_start(model, answerable)}s (load model + first answer)")
        for name, settings in experiments if i == 0 else experiments[:1]:
            configure(model, settings)
            if settings.get("CACHE"):
                run(rows)  # first pass fills the cache
            r = {"model": model, "experiment": name, **run(rows, settings.get("WORKERS", 1))}
            results.append(r)
            print(f"   {name:46} accuracy {r['accuracy']:.0%}  total {r['total_s']}s  avg {r['avg_s']}s  "
                  f"p95 {r['p95_s']}s  out-tokens {r['avg_output_tokens']}  {r['tokens_per_s']} tok/s")

    print("\n| Model | Experiment | Accuracy | Made-up answers | Total (25 q) | Avg / question | p95 | "
          "Prompt tokens | Output tokens | Tokens/s |\n|---|---|---|---|---|---|---|---|---|---|")
    for r in results:
        print(f"| {r['model']} | {r['experiment']} | {r['accuracy']:.0%} | {r['made_up']} | {r['total_s']}s | "
              f"{r['avg_s']}s | {r['p95_s']}s | {r['avg_prompt_tokens']} | {r['avg_output_tokens']} | "
              f"{r['tokens_per_s']} |")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(results, indent=2))
    print(f"\nSaved {args.out}")


if __name__ == "__main__":
    main()
