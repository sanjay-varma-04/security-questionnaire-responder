"""Tools, defined once and used by both the review agent and the MCP server."""
from ai_agents import store
from ai_engineering import answer as pipeline
from ai_engineering.search import get_index


def search_policies(query: str) -> list[dict]:
    return [{"source": c["source"], "text": c["text"], "score": round(s, 2)} for s, c in get_index().search(query)]


def search_memory(query: str) -> list[dict]:
    return store.search_memory(query)


def create_ticket(question: str, team: str, reason: str) -> dict:
    return store.create_ticket(question, team, reason)


def list_tickets(status: str = "open") -> list[dict]:
    return store.list_tickets(status)


def answer_question(question: str) -> dict:
    return pipeline.answer_question(get_index(), question)


TOOLS = {
    "search_policies": (search_policies, "Search the company's approved security policy sections.",
                        {"query": "What to search for"}),
    "search_memory": (search_memory, "Search past questionnaire answers that a human approved.",
                      {"query": "What to search for"}),
    "create_ticket": (create_ticket, "Send a question to a human team when the docs and memory can't answer it.",
                      {"question": "The questionnaire question", "team": f"One of: {', '.join(store.TEAMS)}",
                       "reason": "Why a human is needed"}),
    "list_tickets": (list_tickets, "List tickets by status ('open' or 'resolved').",
                     {"status": "open or resolved"}),
    "answer_question": (answer_question, "Answer one questionnaire question from the policy docs, with citations "
                        "(returns NEEDS_REVIEW if the docs don't cover it).", {"question": "The question"}),
}
OPTIONAL = {"list_tickets": {"status"}}


def call(name: str, args: dict):
    fn, _, params = TOOLS[name]
    missing = [p for p in params if p not in args and p not in OPTIONAL.get(name, set())]
    if missing:
        raise ValueError(f"Missing arguments: {', '.join(missing)}")
    return fn(**{p: str(args[p]) for p in params if p in args})


def mcp_tool_list() -> list[dict]:
    return [{"name": name, "description": desc,
             "inputSchema": {"type": "object",
                             "properties": {p: {"type": "string", "description": d} for p, d in params.items()},
                             "required": [p for p in params if p not in OPTIONAL.get(name, set())]}}
            for name, (_, desc, params) in TOOLS.items()]
