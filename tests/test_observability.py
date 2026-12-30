from observability import monitoring


def test_answers_are_logged_and_turned_into_metrics(tmp_path, monkeypatch):
    monkeypatch.setattr(monitoring, "LOG_FILE", tmp_path / "answers.jsonl")
    ok = {"question": "q1", "status": "ANSWERED", "answer": "We use AES-256.", "citations": ["a"], "score": 8.0}
    no_match = {"question": "q2", "status": "NEEDS_REVIEW", "answer": "No matching policy found",
                "citations": [], "score": 0.0}
    agent = {"question": "q3", "status": "AGENT_ANSWERED", "answer": "No.", "citations": ["Approved answer M1"],
             "flag_reason": "Policy docs don't clearly answer this"}
    monitoring.record(ok, 2.0, "granite", "1.0", {"cached": False, "output_tokens": 30})
    monitoring.record(no_match, 0.0, "granite", "1.0")
    monitoring.record(agent, 1.0, "granite", "1.0", {"cached": True})

    [row] = monitoring.stats()
    assert row["questions"] == 3 and row["answered"] == 2 and row["agent_answered"] == 1
    assert row["flagged_no_policy_match"] == 1 and row["flagged_by_llm"] == 1
    assert row["avg_latency_seconds"] == 1.0 and row["llm_cache_hits"] == 1
    metrics = monitoring.prometheus()
    assert 'sqr_questions_total{model="granite",version="1.0",status="ANSWERED"} 1' in metrics
    assert 'sqr_questions_total{model="granite",version="1.0",status="AGENT_ANSWERED"} 1' in metrics


def test_stats_empty_when_no_log(tmp_path, monkeypatch):
    monkeypatch.setattr(monitoring, "LOG_FILE", tmp_path / "missing.jsonl")
    assert monitoring.stats() == []
