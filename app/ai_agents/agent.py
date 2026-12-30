"""Review agent for questions the main pipeline flagged NEEDS_REVIEW.

Each turn the LLM picks one tool. It may only answer with a source that a tool returned in this run AND
that is relevant to the original question (same match threshold as the main pipeline). Otherwise, or if it
runs out of steps, the question goes to a human as a ticket. Every step is returned for debugging.
"""
import json
import os
import re

from ai_agents import store, tools
from ai_agents.store import similarity
from ai_engineering.answer import MIN_SCORE
from ai_engineering.llm import chat_json
from ai_engineering.prompts import render
from ai_engineering.search import get_index

MAX_STEPS = int(os.getenv("AGENT_MAX_STEPS") or 4)
MEMORY_MATCH = float(os.getenv("AGENT_MEMORY_MATCH") or 0.6)  # how similar a past question must be to reuse its answer

LAST_STEP = "This is your last step: you must call answer or create_ticket."


def review(question: str) -> dict:
    steps: list[dict] = []
    evidence: dict[str, str] = {}  # tool result ID -> citation shown to the user
    grounded: set[str] = set()     # IDs relevant enough to the *original* question to support an answer
    relevance = {c["source"]: s for s, c in get_index().search(question, k=len(get_index().chunks))}

    # Recall matching memories up front, so they're in the prompt (and the LLM cache sees current state)
    recalled = [m for m in tools.search_memory(question) if similarity(m["question"], question) >= MEMORY_MATCH]
    if recalled:
        _remember(recalled, evidence, grounded)
        steps.append({"tool": "search_memory", "args": {"query": question}, "auto": True,
                      "result": [{"id": m["id"], "question": m["question"], "answer": m["answer"]} for m in recalled]})

    for step in range(MAX_STEPS):
        out = chat_json(render("agent", teams=", ".join(store.TEAMS), question=question, history=_history(steps),
                               last_step=LAST_STEP if step == MAX_STEPS - 1 else ""))
        tool, args = out.get("tool"), out.get("args") if isinstance(out.get("args"), dict) else {}
        query = str(args.get("query") or question)

        if tool in ("search_memory", "search_policies") and any(
                s["tool"] == tool and s["args"] == args for s in steps):
            result = "Already done. Call answer if a result above answers the question, otherwise create_ticket."
        elif tool == "search_memory":
            hits = tools.search_memory(query)
            _remember(hits, evidence, grounded, question)
            result = [{"id": h["id"], "question": h["question"], "answer": h["answer"]} for h in hits] or "No matches"
        elif tool == "search_policies":
            result = []
            for h in tools.search_policies(query):
                pid = f"P{sum(k.startswith('P') for k in evidence) + 1}"
                evidence[pid] = h["source"]
                if relevance.get(h["source"], 0) >= MIN_SCORE:
                    grounded.add(pid)
                result.append({"id": pid, "source": h["source"], "text": h["text"][:300]})
        elif tool == "create_ticket":
            steps.append({"tool": tool, "args": args})
            return _ticket(question, str(args.get("team") or ""), str(args.get("reason") or ""), steps)
        elif tool == "answer":
            text = " ".join(re.sub(r"<[^>]*>", " ", str(args.get("text") or "")).split())  # models add <br> etc.
            cited = list(dict.fromkeys(evidence[s] for s in map(str, args.get("sources") or []) if s in grounded))
            if text and cited:
                steps.append({"tool": tool, "args": args})
                return {"status": "AGENT_ANSWERED", "answer": text, "citations": cited, "agent_steps": steps}
            result = ("Rejected: none of the cited sources is about this question. "
                      "If no result above answers it, call create_ticket.")
        else:
            result = f"Unknown tool {tool!r}. Use one of the tools listed."
        steps.append({"tool": tool, "args": args, "result": result})

    return _ticket(question, store.TEAMS[0], f"Agent couldn't resolve it in {MAX_STEPS} steps", steps)


def _remember(hits: list[dict], evidence: dict, grounded: set, question: str | None = None) -> None:
    """Add memory hits as evidence; they can support an answer only if the stored question matches this one."""
    for h in hits:
        evidence[h["id"]] = f"Approved answer {h['id']} (ticket {h['ticket_id']})"
        if question is None or similarity(h["question"], question) >= MEMORY_MATCH:
            grounded.add(h["id"])


def _ticket(question: str, team: str, reason: str, steps: list[dict]) -> dict:
    t = tools.create_ticket(question, team, reason)
    return {"status": "TICKET_CREATED", "answer": f"Sent to {t['team']} team as {t['id']}: {t['reason']}",
            "citations": [], "ticket_id": t["id"], "agent_steps": steps}


def _history(steps: list[dict]) -> str:
    return "\n".join(f"{i}. {s['tool']}({json.dumps(s['args'])}) -> {json.dumps(s.get('result'))}"
                     for i, s in enumerate(steps, 1)) or "(none yet)"
