# AI Agents

A review agent for questions the main pipeline flagged NEEDS REVIEW. It uses tools, has memory of human-approved answers, and the same tools are exposed to other agents through MCP.

| File | What it does |
|---|---|
| [`agent.py`](agent.py) | Agent loop: the LLM picks one tool per step, up to `AGENT_MAX_STEPS` (default 4) |
| [`tools.py`](tools.py) | Tools, defined once, used by the agent and the MCP server |
| [`store.py`](store.py) | Memory (approved answers) + ticket queue, as JSON files in `.runtime/agent_data/` |
| [`mcp_server.py`](mcp_server.py) | MCP server (stdio, JSON-RPC 2.0) exposing the tools |

## How it works

```mermaid
flowchart LR
    Q[Flagged question] --> R[Recall matching memories]
    R --> L{LLM picks a tool}
    L -->|search_memory| L
    L -->|search_policies| L
    L -->|answer| G{Cited source relevant<br>to the original question?}
    G -->|Yes| A[AGENT_ANSWERED]
    G -->|No| L
    L -->|create_ticket| T[TICKET_CREATED<br>routed to security / legal / compliance / IT]
    L -->|out of steps| T
    T --> H[Human approves an answer in the UI]
    H --> M[(Memory)]
    M --> R
```

## Guardrails

1. Only cite what a tool returned in this run. Invented IDs are rejected.
2. The cited source must be relevant to the original question. Policy sections must pass the same match threshold as the main pipeline; memories must match the stored question (`AGENT_MEMORY_MATCH`, default 0.6).
3. Memory only learns from humans. The agent never writes its own answers to memory.
4. If it runs out of steps, it opens a ticket. It never ends with a guess.
5. Every step is returned (`agent_steps`), shown in the UI and logged, for debugging.

## Results (sample questionnaire, local `granite` 7B)

| | Without agent | With agent |
|---|---|---|
| Covered questions answered with the right source | 14 of 18 | 18 of 18 |
| Uncovered questions sent to a human | 7 of 7 (NEEDS REVIEW) | 7 of 7 (tickets, routed to a team) |
| Made-up answers | 0 | 0 |
| Time for 25 questions | ~1 min | ~3 min |

After a human approved an answer for "Are you ISO 27001 certified?", the agent answered both that question and a reworded one ("Is Acme Cloud certified under ISO 27001?") from memory, citing `Approved answer M1 (ticket T-1)`.

## What broke, and the fix

| Problem seen in a real run | Fix |
|---|---|
| The model copied the example query from the prompt ("ISO 27001") into unrelated questions | Placeholder examples (`<words from the question>`) instead of real ones |
| It repeated the same search until it ran out of steps (0 of 4 covered questions answered) | Detect repeated calls and tell it to decide; force a decision on the last step |
| It invented answers ("data centers in the US, Canada and Europe") citing real but unrelated sections | Grounding check: the cited source must be relevant to the original question |
| A new approved answer was ignored, because the LLM cache replayed the old steps | Recall memories into the prompt up front, so the prompt (and cache key) reflects current state |
| `<br>` tags inside answers | Strip HTML from answer text |

## MCP server

Lets any MCP client (Claude Desktop, IDE agents, other agents) use these tools: `search_policies`, `search_memory`, `create_ticket`, `list_tickets`, `answer_question`.

```bash
.venv/bin/python app/ai_agents/mcp_server.py      # speaks MCP over stdin/stdout
```

Client config (e.g. Claude Desktop `mcpServers`):

```json
{
  "security-questionnaire": {
    "command": "/absolute/path/to/repo/.venv/bin/python",
    "args": ["/absolute/path/to/repo/ai_agents/mcp_server.py"],
    "env": {"CHAT_MODEL": "llama3.2", "AGENT_DATA_DIR": "/absolute/path/to/repo/agent_data"}
  }
}
```

It implements the MCP stdio transport directly (no SDK): `initialize`, `ping`, `tools/list`, `tools/call`. Tested by [`tests/test_mcp.py`](../../tests/test_mcp.py); not yet tried with a real MCP client app.

## API

| Endpoint | What it does |
|---|---|
| `POST /answer?agent=true` | Flagged questions go to the agent |
| `GET /tickets?status=open` | Open tickets |
| `POST /tickets/{id}/resolve` `{"answer": "..."}` | A person answers the ticket. It's closed and the answer is saved to memory |
| `GET /memory` | Everything the agent has learned |

## Not built yet

- Real Jira / ServiceNow ticketing (replace `store.create_ticket`)
- Multi-agent (e.g. a separate checker agent that reviews each answer)
- Who approved an answer (needs login)
