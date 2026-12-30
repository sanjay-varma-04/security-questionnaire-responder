import pytest

from ai_agents import agent, store

QUESTION = "Are you ISO 27001 certified?"


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA_DIR", tmp_path)


def script(monkeypatch, *turns):
    """Make the LLM reply with these turns, repeating the last one."""
    replies = list(turns)
    monkeypatch.setattr(agent, "chat_json",
                        lambda prompt, stats=None: replies.pop(0) if len(replies) > 1 else replies[0])


def test_answers_from_human_approved_memory(monkeypatch):
    store.remember(QUESTION, "No. We are not ISO 27001 certified.", "T-1")
    script(monkeypatch, {"tool": "search_memory", "args": {"query": "ISO 27001"}},
           {"tool": "answer", "args": {"text": "No. We are not ISO 27001 certified.", "sources": ["M1"]}})
    r = agent.review(QUESTION)
    assert r["status"] == "AGENT_ANSWERED"
    assert r["citations"] == ["Approved answer M1 (ticket T-1)"]


def test_matching_memory_is_recalled_before_the_first_step(monkeypatch):
    store.remember(QUESTION, "No. We are not ISO 27001 certified.", "T-1")
    prompts = []
    monkeypatch.setattr(agent, "chat_json", lambda prompt, stats=None: prompts.append(prompt) or
                        {"tool": "answer", "args": {"text": "No. We are not ISO 27001 certified.", "sources": ["M1"]}})
    r = agent.review("Is Acme Cloud certified under ISO 27001?")  # reworded
    assert r["status"] == "AGENT_ANSWERED"
    assert "No. We are not ISO 27001 certified." in prompts[0]


def test_unrelated_memory_cannot_support_an_answer(monkeypatch):
    store.remember(QUESTION, "No. We are not ISO 27001 certified.", "T-1")
    script(monkeypatch, {"tool": "search_memory", "args": {"query": "certified"}},
           {"tool": "answer", "args": {"text": "No.", "sources": ["M1"]}})
    assert agent.review("Are your employees certified in first aid?")["status"] == "TICKET_CREATED"


def test_answer_with_invented_source_becomes_a_ticket(monkeypatch):
    script(monkeypatch, {"tool": "answer", "args": {"text": "Yes, we are certified.", "sources": ["M7"]}})
    r = agent.review(QUESTION)
    assert r["status"] == "TICKET_CREATED"
    assert [t["question"] for t in store.list_tickets("open")] == [QUESTION]


def test_answer_citing_irrelevant_policy_becomes_a_ticket(monkeypatch):
    # Regression: the model "answered" this from a real but unrelated section (Encryption at Rest)
    script(monkeypatch, {"tool": "search_policies", "args": {"query": "data center location"}},
           {"tool": "answer", "args": {"text": "Our data centers are in the US and Europe.", "sources": ["P1"]}})
    r = agent.review("In which countries are your data centers located?")
    assert r["status"] == "TICKET_CREATED"


def test_answer_citing_relevant_policy_is_accepted(monkeypatch):
    script(monkeypatch, {"tool": "search_policies", "args": {"query": "annual penetration testing"}},
           {"tool": "answer", "args": {"text": "Yes, a third party tests us yearly.", "sources": ["P1"]}})
    r = agent.review("Do you perform annual penetration testing by a third party?")
    assert r["status"] == "AGENT_ANSWERED"
    assert r["citations"] == ["security_policy.md > Penetration Testing"]


def test_agent_routes_ticket_to_chosen_team(monkeypatch):
    script(monkeypatch, {"tool": "search_policies", "args": {"query": "cyber insurance"}},
           {"tool": "create_ticket", "args": {"team": "legal", "reason": "Insurance isn't in the policies"}})
    r = agent.review("Do you carry cyber liability insurance?")
    assert r["status"] == "TICKET_CREATED" and "legal team" in r["answer"]
    assert [s["tool"] for s in r["agent_steps"]] == ["search_policies", "create_ticket"]


def test_unknown_team_falls_back_to_security():
    assert store.create_ticket(QUESTION, "marketing", "x")["team"] == "security"


def test_same_open_question_reuses_ticket():
    assert store.create_ticket(QUESTION, "security", "a")["id"] == store.create_ticket(QUESTION, "legal", "b")["id"]


def test_resolving_a_ticket_teaches_memory():
    ticket = store.create_ticket(QUESTION, "compliance", "Not in policies")
    store.resolve_ticket(ticket["id"], "No. We are not ISO 27001 certified.")
    assert store.list_tickets("open") == []
    assert store.search_memory("ISO 27001 certified")[0]["ticket_id"] == ticket["id"]
