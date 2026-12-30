import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from pydantic import BaseModel

from ai_agents import store
from ai_agents.agent import review
from ai_engineering.answer import answer_question
from ai_engineering.llm import CHAT_MODEL, check_model
from ai_engineering.search import get_index
from data_engineering.ingest import read_questionnaire
from observability import monitoring

APP_COLOR = os.getenv("APP_COLOR", "local")
APP_VERSION = os.getenv("APP_VERSION", "dev")
WORKERS = int(os.getenv("WORKERS") or 1)  # questions answered in parallel
FRONTEND = Path(__file__).parent.parent / "frontend"

log = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        log.info("Indexed %d policy sections", len(get_index().chunks))
    except Exception as e:
        log.warning("Index not ready yet (%s). Will retry on /health.", e)
    yield


app = FastAPI(title="Security Questionnaire Responder", lifespan=lifespan)


@app.get("/")
def home():
    return FileResponse(FRONTEND / "index.html")


@app.get("/health")
def health():
    info = {"color": APP_COLOR, "version": APP_VERSION, "model": CHAT_MODEL}
    try:
        check_model()
        return {"status": "ok", "policy_sections": len(get_index().chunks), **info}
    except Exception as e:
        return JSONResponse({"status": "unavailable", "error": str(e), **info}, status_code=503)


@app.get("/stats")
def stats():
    return monitoring.stats()


@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    return monitoring.prometheus()


@app.post("/answer")
def answer(file: UploadFile, agent: bool = False):
    """Answer every question in a .csv or .xlsx file. With agent=true, flagged questions go to the review agent."""
    try:
        questions = read_questionnaire(file.filename or "", file.file.read())
    except Exception as e:
        raise HTTPException(400, f"Couldn't read the questionnaire: {e}") from e

    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(lambda q: _answer_one(q, agent), questions))

    status = [r["status"] for r in results]
    return {"summary": {"total": len(results), "answered": status.count("ANSWERED"),
                        "agent_answered": status.count("AGENT_ANSWERED"),
                        "tickets": status.count("TICKET_CREATED"), "needs_review": status.count("NEEDS_REVIEW")},
            "results": results, "served_by": f"app-{APP_COLOR} v{APP_VERSION}"}


def _answer_one(question: str, use_agent: bool) -> dict:
    start, llm_stats = time.perf_counter(), {}
    result = answer_question(get_index(), question, llm_stats)
    if use_agent and result["status"] == "NEEDS_REVIEW":
        result = {**result, **review(question)}
    monitoring.record(result, time.perf_counter() - start, CHAT_MODEL, APP_VERSION, llm_stats)
    return result


class Resolution(BaseModel):
    answer: str


@app.get("/tickets")
def tickets(status: str = "open"):
    return store.list_tickets(status)


@app.post("/tickets/{ticket_id}/resolve")
def resolve(ticket_id: str, body: Resolution):
    """A human answers a ticket; the answer becomes agent memory."""
    if not body.answer.strip():
        raise HTTPException(400, "Answer can't be empty")
    try:
        return store.resolve_ticket(ticket_id, body.answer.strip())
    except KeyError as e:
        raise HTTPException(404, str(e)) from e


@app.get("/memory")
def memory():
    return store.list_memory()
