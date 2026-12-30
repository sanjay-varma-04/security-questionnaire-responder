# Case Study

How the project was scoped, what it achieved, and what went wrong along the way.

## The problem

Before buying software, a customer's security team sends a questionnaire with 100 to 300 questions. Sales and security engineers spend days copying answers from policy documents by hand, and the deal waits.

## Requirements

| Requirement | Why |
|---|---|
| Works with the CSV or Excel file the team already has | No new process |
| Every answer cites its source | A reviewer can check it in seconds |
| Never guess | A wrong security answer can lose a deal or create legal risk |
| Customer data stays private | Security teams won't upload policies to a public AI service |

## Scope

In: CSV and Excel questionnaires, Markdown policy docs, citations, human review, a review agent with tickets and memory, export, deployment to the customer's own cloud.

Out for now: PDF policies, login, Jira or ServiceNow integration.

## Results

25-question sample, local `granite` 7B model on a laptop:

| | Without agent | With review agent |
|---|---|---|
| Covered questions answered with the right source | 14 of 18 | 18 of 18 |
| Uncovered questions sent to a person | 7 of 7 | 7 of 7, as tickets routed to a team |
| Made-up answers | 0 | 0 |
| Time for 25 questions | about 30 to 70 seconds | about 1 to 3 minutes |

Times vary between runs on the same laptop. Details in [evaluation.md](evaluation.md).

## ROI (estimate, not measured with a real customer)

At about 3 minutes per question, a 200-question questionnaire takes about 10 hours by hand. If about 75% are answered automatically and each takes 30 seconds to review, that drops to roughly 3 to 4 hours.

## What went wrong, and the fix

| Problem | Fix |
|---|---|
| Using a chat model for embeddings found the right policy for only 12 of 18 questions | Plain BM25 keyword search found 18 of 18 |
| The model put citations inside the answer text, so correct answers were rejected (8 of 18 answered) | Accept inline citations and show one full example in the prompt (14 of 18) |
| The agent made up answers and cited real but unrelated sections | A cited source must also match the original question |
| The agent ignored a newly approved answer because the cache replayed old steps | Recall matching memories into the prompt before the first step |
| `/health` passed even with no model downloaded | The health check now confirms the model exists |

## Lessons

1. Start from the rule the customer really enforces (here: never guess), not from the model.
2. Check that rule in code, not only in the prompt.
3. Read what the model actually returns before changing the prompt.
4. Make an evaluation that can fail a release, with one rule that can never be broken.
5. Measure before optimizing: capping output tokens did nothing; a shorter prompt and caching did.

## How it was built

I built it with an AI coding agent: I chose the problem, the requirements and the trade-offs, and the agent wrote and ran the code. Tests, a labeled question set, and only reporting numbers from real runs kept it honest.
