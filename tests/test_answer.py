import pytest

from ai_engineering import answer as answer_mod

CHUNK = {"source": "encryption_policy.md > Encryption at Rest", "text": "Data is encrypted with AES-256."}


class FakeIndex:
    def __init__(self, score):
        self.score = score

    def search(self, question, k=3):
        return [(self.score, CHUNK)]


@pytest.fixture
def llm(monkeypatch):
    calls = []

    def set_reply(reply):
        monkeypatch.setattr(answer_mod, "chat_json", lambda prompt, stats=None: calls.append(prompt) or reply)
    set_reply.calls = calls
    return set_reply


GOOD, BAD = answer_mod.MIN_SCORE + 1, answer_mod.MIN_SCORE - 0.01


def test_answer_includes_citation(llm):
    llm({"answered": True, "answer": "We use AES-256.", "sources": ["S1"]})
    r = answer_mod.answer_question(FakeIndex(GOOD), "Is data encrypted at rest?")
    assert r["status"] == "ANSWERED"
    assert r["citations"] == [CHUNK["source"]]


def test_inline_citation_is_accepted_and_removed_from_text(llm):
    llm({"answered": True, "answer": "We use AES-256 as stated in [S1]."})
    r = answer_mod.answer_question(FakeIndex(GOOD), "Is data encrypted at rest?")
    assert r["status"] == "ANSWERED"
    assert r["answer"] == "We use AES-256."
    assert r["citations"] == [CHUNK["source"]]


def test_low_match_is_flagged_without_calling_llm(llm):
    llm({"answered": True, "answer": "Yes", "sources": ["S1"]})
    r = answer_mod.answer_question(FakeIndex(BAD), "Are you ISO 27001 certified?")
    assert r["status"] == "NEEDS_REVIEW"
    assert llm.calls == []


@pytest.mark.parametrize("reply", [
    {"answered": False, "answer": "", "sources": []},
    {"answered": True, "answer": "Yes we are.", "sources": []},
    {"answered": True, "answer": "Yes we are.", "sources": ["S9"]},
    {},
])
def test_no_valid_citation_means_needs_review(llm, reply):
    llm(reply)
    r = answer_mod.answer_question(FakeIndex(GOOD), "Do you have a SOC 2 report?")
    assert r["status"] == "NEEDS_REVIEW"
