# Evaluation and Performance

Two scripts in [tools/](../tools/) measure the system on a labeled questionnaire: one for quality, one for speed.

## Quality gate: `tools/eval.py`

Every row in [sample.csv](../app/data_engineering/questionnaires/sample.csv) has an `expected_source`: the policy section that should answer it, or empty if the question must be flagged. 18 questions are covered by the sample policies, 7 are not.

```bash
.venv/bin/python tools/eval.py --min-accuracy 1.0   # search only, no model needed, runs in CI
.venv/bin/python tools/eval.py --llm                # full pipeline with the model
```

The gate fails if accuracy is below `--min-accuracy` (default 90%), or if any uncovered question gets an answer. The second rule can't be traded for accuracy.

| Run (local `granite` 7B) | Accuracy | Answers to uncovered questions |
|---|---|---|
| Search only | 25/25 (100%) | 0 |
| Full pipeline, without the review agent | 21/25 (84%), gate fails | 0 |
| Full pipeline, with the review agent | 25/25 (100%) | 0 |

## Speed benchmark: `tools/benchmark.py`

Runs the same questions under different settings. A setting only counts if accuracy stays the same.

```bash
CHAT_MODEL=granite .venv/bin/python tools/benchmark.py              # all experiments
.venv/bin/python tools/benchmark.py --models granite,llama3.2       # also compare models
.venv/bin/python tools/benchmark.py --only parallel                 # one experiment
```

Local `granite` 7B (Q4_K_M) on a laptop GPU, 25 questions (18 call the model; 7 are flagged before it):

| Experiment | Accuracy | Total | Avg / question | p95 | Prompt tokens | Output tokens |
|---|---|---|---|---|---|---|
| Baseline | 84% | 67.5s | 2.70s | 4.85s | 345 | 46 |
| Cap output tokens (`NUM_PREDICT=120`) | 84% | 69.9s | 2.80s | 5.26s | 345 | 46 |
| 2 policy sections instead of 3 (`TOP_K=2`) | 84% | 62.3s | 2.49s | 4.33s | 290 | 46 |
| 4 parallel requests, Ollama default | 84% | 62.4s | 9.31s | 15.89s | 345 | 46 |
| 4 parallel requests, `OLLAMA_NUM_PARALLEL=4` | 84% | 49.7s | 7.76s | 16.07s | 345 | 46 |
| Response cache (same questionnaire again) | 84% | 0.0s | 0.00s | 0.00s | - | - |

Cold start (model not loaded): 5.5 to 8.1 seconds for the first answer, about 2.7 seconds after that.

What the numbers say:

1. Capping output tokens did nothing. Answers are about 46 tokens, so the cap is never reached.
2. A smaller prompt is a free win: `TOP_K=2` cut prompt tokens 16% and total time 8%.
3. Parallel requests only help if the model server runs them in parallel. With `OLLAMA_NUM_PARALLEL=4`, total time dropped 26%, but each question took longer.
4. Caching makes repeated questions instant. With temperature 0, the same prompt gives the same answer.
5. Keep the model loaded (`KEEP_ALIVE=30m`): loading costs 3 to 5 seconds.

The defaults stay unchanged on purpose. These results come from one small sample; run the benchmark on your own questionnaire and model before changing settings.

## Inference settings

| Variable | Default | Effect |
|---|---|---|
| `TOP_K` | 3 | Policy sections in the prompt |
| `NUM_PREDICT` | 0 (no cap) | Max output tokens |
| `KEEP_ALIVE` | `30m` | How long Ollama keeps the model loaded |
| `LLM_CACHE_SIZE` | 512 | Cached prompt/answer pairs; 0 turns it off |
| `WORKERS` | 1 | Questions answered in parallel; pair with `OLLAMA_NUM_PARALLEL` |

## Not built yet

- Running the full model evaluation in CI (needs a runner with a model)
- Comparing quantizations (only one was available here)
- Drift monitoring (answer rate dropping over time)
