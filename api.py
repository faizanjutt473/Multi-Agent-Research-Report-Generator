import uuid

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from langgraph.types import Command
from pydantic import BaseModel

from graph import build_graph, initial_state, is_waiting_for_review, run_stream

app = FastAPI(title="Multi-Agent Research & Report Generator")
graph = build_graph()


class ResearchRequest(BaseModel):
    topic: str


class ReviewRequest(BaseModel):
    thread_id: str
    approved: bool
    feedback: str = ""


def _cfg(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}


def _run(payload, thread_id: str):
    for _ in run_stream(graph, payload, _cfg(thread_id)):
        pass


def _response(thread_id: str) -> dict:
    cfg = _cfg(thread_id)
    values = graph.get_state(cfg).values
    if not values:
        raise HTTPException(404, "thread_id not found")
    return {
        "thread_id": thread_id,
        "status": "waiting_for_review" if is_waiting_for_review(graph, cfg) else "completed",
        "draft_report": values.get("draft_report"),
        "final_report": values.get("final_report"),
        "pdf_path": values.get("pdf_path"),
    }


@app.post("/research")
def start_research(req: ResearchRequest):
    thread_id = str(uuid.uuid4())
    _run(initial_state(req.topic), thread_id)
    return _response(thread_id)


@app.post("/review")
def review(req: ReviewRequest):
    if not is_waiting_for_review(graph, _cfg(req.thread_id)):
        raise HTTPException(400, "This thread is not waiting for review")
    _run(Command(resume={"approved": req.approved, "feedback": req.feedback}), req.thread_id)
    return _response(req.thread_id)


@app.get("/report/{thread_id}")
def get_report(thread_id: str):
    return _response(thread_id)


@app.get("/report/{thread_id}/pdf")
def download_pdf(thread_id: str):
    path = graph.get_state(_cfg(thread_id)).values.get("pdf_path")
    if not path:
        raise HTTPException(404, "PDF not ready (report approve nahi hui)")
    return FileResponse(path, media_type="application/pdf", filename="report.pdf")
