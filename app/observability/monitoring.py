"""AI Ops: log every answer, and turn the log into metrics."""
import json
import os
import threading
import time
from collections import Counter, defaultdict
from pathlib import Path

LOG_FILE = Path(os.getenv("LOG_DIR", ".runtime/logs")) / "answers.jsonl"
ANSWERED = ("ANSWERED", "AGENT_ANSWERED")
_lock = threading.Lock()


def record(result: dict, latency_s: float, model: str, version: str, llm_stats: dict | None = None) -> None:
    entry = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "model": model, "version": version,
             "latency_s": round(latency_s, 3), "llm": llm_stats or {}, **result}
    with _lock:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with LOG_FILE.open("a") as f:
            f.write(json.dumps(entry) + "\n")


def stats() -> list[dict]:
    """One row per (model, version): volume, outcomes, why questions were flagged, latency, tokens."""
    groups = defaultdict(list)
    if LOG_FILE.exists():
        for line in LOG_FILE.read_text().splitlines():
            r = json.loads(line)
            groups[(r["model"], r["version"])].append(r)

    rows = []
    for (model, version), entries in groups.items():
        status = Counter(e["status"] for e in entries)
        reasons = Counter(e.get("flag_reason") or (e["answer"] if e["status"] == "NEEDS_REVIEW" else None)
                          for e in entries)
        answered = sum(status[s] for s in ANSWERED)
        latency = sum(e["latency_s"] for e in entries)
        llm_calls = [e["llm"] for e in entries if e.get("llm")]
        rows.append({"model": model, "version": version, "questions": len(entries),
                     "statuses": dict(status), "answered": answered,
                     "answer_rate": round(answered / len(entries), 3),
                     "flagged_no_policy_match": reasons["No matching policy found"],
                     "flagged_by_llm": reasons["Policy docs don't clearly answer this"],
                     "agent_answered": status["AGENT_ANSWERED"], "tickets": status["TICKET_CREATED"],
                     "latency_seconds_sum": round(latency, 3),
                     "avg_latency_seconds": round(latency / len(entries), 3),
                     "llm_cache_hits": sum(bool(c.get("cached")) for c in llm_calls),
                     "avg_output_tokens": round(sum(c.get("output_tokens", 0) for c in llm_calls) /
                                                max(len(llm_calls), 1), 1)})
    return rows


def prometheus() -> str:
    rows = stats()
    lines = ["# HELP sqr_questions_total Questions processed, by outcome.", "# TYPE sqr_questions_total counter"]
    for r in rows:
        labels = f'model="{r["model"]}",version="{r["version"]}"'
        lines += [f'sqr_questions_total{{{labels},status="{s}"}} {n}' for s, n in sorted(r["statuses"].items())]
    lines += ["# HELP sqr_answer_latency_seconds Time to answer one question.",
              "# TYPE sqr_answer_latency_seconds summary"]
    for r in rows:
        labels = f'model="{r["model"]}",version="{r["version"]}"'
        lines += [f'sqr_answer_latency_seconds_sum{{{labels}}} {r["latency_seconds_sum"]}',
                  f'sqr_answer_latency_seconds_count{{{labels}}} {r["questions"]}']
    return "\n".join(lines) + "\n"
