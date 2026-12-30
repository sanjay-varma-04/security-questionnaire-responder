import os
import re

from ai_engineering.llm import chat_json
from ai_engineering.prompts import COMPANY_NAME, render
from ai_engineering.search import DEFAULT_MIN_SCORE

MIN_SCORE = float(os.getenv("MIN_SCORE") or DEFAULT_MIN_SCORE)
TOP_K = int(os.getenv("TOP_K") or 3)  # policy sections given to the LLM


def answer_question(index, question: str, stats: dict | None = None) -> dict:
    hits = index.search(question, k=TOP_K)
    best = round(hits[0][0], 3) if hits else 0.0
    if best < MIN_SCORE:
        return _needs_review(question, "No matching policy found", best)

    excerpts = "\n\n".join(f"[S{i}] ({c['source']})\n{c['text']}" for i, (_, c) in enumerate(hits, 1))
    out = chat_json(render("answer", company=COMPANY_NAME, excerpts=excerpts, question=question), stats)

    answer = str(out.get("answer") or "")
    # Small models often cite inline ("as stated in [S1]") instead of filling "sources"
    ids = re.findall(r"S(\d+)", " ".join(map(str, out.get("sources") or [])) + " " + answer, re.I)
    citations = list(dict.fromkeys(hits[int(n) - 1][1]["source"] for n in ids if 1 <= int(n) <= len(hits)))
    inline_citation = r"\s*(as stated in |according to |per )?(\[S\d+\]|\([^()]*\.md[^()]*\))"
    answer = re.sub(inline_citation, "", answer, flags=re.I).strip()

    if not out.get("answered") or not answer or not citations:
        return _needs_review(question, "Policy docs don't clearly answer this", best)
    return {"question": question, "status": "ANSWERED", "answer": answer, "citations": citations, "score": best}


def _needs_review(question: str, reason: str, score: float) -> dict:
    return {"question": question, "status": "NEEDS_REVIEW", "answer": reason, "citations": [], "score": score,
            "flag_reason": reason}
