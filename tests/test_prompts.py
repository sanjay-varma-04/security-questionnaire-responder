from ai_engineering import prompts


def test_placeholders_filled_and_json_left_alone(tmp_path, monkeypatch):
    (tmp_path / "demo.txt").write_text('Company: {company}\nReturn {"answer": "..."}\nQ: {question}\n')
    monkeypatch.setattr(prompts, "PROMPTS_DIR", tmp_path)
    assert prompts.render("demo", company="Acme", question="Why?") == 'Company: Acme\nReturn {"answer": "..."}\nQ: Why?'


def test_values_are_not_re_rendered(tmp_path, monkeypatch):
    # A question containing "{company}" must not be replaced (single pass)
    (tmp_path / "demo.txt").write_text("{question} / {company}")
    monkeypatch.setattr(prompts, "PROMPTS_DIR", tmp_path)
    assert prompts.render("demo", question="{company}?", company="Acme") == "{company}? / Acme"


def test_shipped_prompts_have_their_placeholders():
    answer = prompts.PROMPTS_DIR.joinpath("answer.txt").read_text()
    assert all(p in answer for p in ("{company}", "{excerpts}", "{question}"))
    agent = prompts.PROMPTS_DIR.joinpath("agent.txt").read_text()
    assert all(p in agent for p in ("{teams}", "{question}", "{history}", "{last_step}"))
