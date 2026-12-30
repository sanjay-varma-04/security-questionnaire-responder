"""Agent state: memory (answers approved by humans) and a local ticket queue.

Memory only ever learns from human-approved answers, never from the model itself.
Stored as JSON files in AGENT_DATA_DIR (default .runtime/agent_data).
Swap `create_ticket` for a Jira/ServiceNow call in a real deployment.
"""
import json
import os
import threading
import time
from pathlib import Path

from ai_engineering.search import tokens

DATA_DIR = Path(os.getenv("AGENT_DATA_DIR", ".runtime/agent_data"))
TEAMS = tuple(t.strip() for t in (os.getenv("TICKET_TEAMS") or "security,legal,compliance,it").split(",") if t.strip())
_lock = threading.RLock()


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _load(name: str) -> list[dict]:
    path = DATA_DIR / name
    return json.loads(path.read_text()) if path.exists() else []


def _save(name: str, rows: list[dict]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (DATA_DIR / name).write_text(json.dumps(rows, indent=2))


def similarity(text: str, other: str) -> float:
    """Share of `text`'s key words that also appear in `other`."""
    words = set(tokens(text))
    return round(len(words & set(tokens(other))) / max(len(words), 1), 2)


def search_memory(query: str, k: int = 3) -> list[dict]:
    """Past approved answers, most similar question first."""
    scored = [{**m, "score": similarity(query, m["question"])} for m in _load("memory.json")]
    return sorted([m for m in scored if m["score"]], key=lambda m: -m["score"])[:k]


def remember(question: str, answer: str, ticket_id: str) -> dict:
    with _lock:
        rows = _load("memory.json")
        entry = {"id": f"M{len(rows) + 1}", "question": question, "answer": answer,
                 "ticket_id": ticket_id, "approved_at": _now()}
        _save("memory.json", rows + [entry])
    return entry


def list_memory() -> list[dict]:
    return _load("memory.json")


def create_ticket(question: str, team: str, reason: str) -> dict:
    """Open a ticket, or return the open one that already exists for this question."""
    with _lock:
        rows = _load("tickets.json")
        existing = next((t for t in rows if t["question"] == question and t["status"] == "open"), None)
        if existing:
            return existing
        ticket = {"id": f"T-{len(rows) + 1}", "question": question,
                  "team": team if team in TEAMS else TEAMS[0], "reason": reason or "Needs a human answer",
                  "status": "open", "created_at": _now()}
        _save("tickets.json", rows + [ticket])
    return ticket


def list_tickets(status: str | None = None) -> list[dict]:
    return [t for t in _load("tickets.json") if status in (None, "", t["status"])]


def resolve_ticket(ticket_id: str, answer: str) -> dict:
    """A human answers a ticket. The answer is saved to memory so the agent can reuse it."""
    with _lock:
        rows = _load("tickets.json")
        ticket = next((t for t in rows if t["id"] == ticket_id), None)
        if ticket is None:
            raise KeyError(f"No ticket {ticket_id}")
        ticket.update(status="resolved", answer=answer, resolved_at=_now())
        _save("tickets.json", rows)
        remember(ticket["question"], answer, ticket_id)
    return ticket
