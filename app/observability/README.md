# Observability (AI Ops)

| What | Where |
|---|---|
| Every answer logged: question, status, score, citations, latency, model, version | `.runtime/logs/answers.jsonl` ([`monitoring.py`](monitoring.py)) |
| Answer rate, why questions were flagged, latency, per model + version | `GET /stats` |
| Prometheus metrics: `sqr_questions_total`, `sqr_answer_latency_seconds` | `GET /metrics` |
| Eval pipeline / quality gate | [`tools/eval.py`](../../tools/eval.py) |

## Eval pipeline

```bash
.venv/bin/python tools/eval.py              # search only: fast, no LLM, runs in CI
.venv/bin/python tools/eval.py --llm        # full pipeline with the LLM
```

Scores the system against the labeled questionnaire. Fails if accuracy is below `--min-accuracy` (default 90%) or if any uncovered question gets an answer.

## Current results

| Run | Accuracy | Answers to uncovered questions |
|---|---|---|
| Search only | 25/25 (100%) | 0 |
| Full pipeline, `granite` 7B | 21/25 (84%), gate fails | 0 |

The gate is doing its job: the model is safe (never made something up) but too cautious on 4 covered questions.

## Debugging with the logs

If `flagged_no_policy_match` is high, it's a search problem: docs are missing or `MIN_SCORE` is too high.
If `flagged_by_llm` is high, it's a model or prompt problem.
