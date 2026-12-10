import os
import re
from datetime import datetime
from typing import List

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.types import interrupt
from pydantic import BaseModel, Field

from config import MAX_RESEARCH_LOOPS, MAX_SUB_QUESTIONS, OUTPUT_DIR
from llm import get_llm, to_text
from pdf_export import markdown_to_pdf
from rag import add_texts, search_docs
from state import ResearchState
from tools import web_search


# ----------------------------------------------------------------- schemas
class Plan(BaseModel):
    sub_questions: List[str] = Field(
        description="3 to 5 focused, self-contained research sub-questions"
    )


class Critique(BaseModel):
    is_sufficient: bool = Field(description="True if notes are enough to write a solid report")
    weaknesses: List[str] = Field(description="Gaps, weak claims or missing angles")
    follow_up_questions: List[str] = Field(
        description="Up to 3 extra questions to research if notes are not sufficient"
    )


# ----------------------------------------------------------------- helpers
def _all_sources(notes: List[dict]) -> List[str]:
    seen: List[str] = []
    for n in notes:
        for s in n.get("sources", []):
            if s and s not in seen:
                seen.append(s)
    return seen


def _notes_text(notes: List[dict], limit: int = 9000) -> str:
    text = "\n\n".join(f"Q: {n['question']}\n{n['notes']}" for n in notes)
    return text[:limit]


# ----------------------------------------------------------------- 1. Planner
def planner_node(state: ResearchState):
    llm = get_llm(0.3)
    messages = [
        SystemMessage(
            content="You are a research planner. Break the topic into focused sub-questions "
            "that together cover it well (background, current state, key players, "
            "challenges, future outlook). Each question must be understandable alone."
        ),
        HumanMessage(content=f"Topic: {state['topic']}"),
    ]
    try:
        plan = llm.with_structured_output(Plan).invoke(messages)
        questions = plan.sub_questions
    except Exception:
        raw = to_text(llm.invoke(messages))
        questions = [re.sub(r"^[\s\-\*\d\.\)]+", "", l).strip() for l in raw.splitlines()]

    questions = [q for q in questions if q][:MAX_SUB_QUESTIONS]
    if not questions:
        questions = [state["topic"]]
    return {
        "sub_questions": questions,
        "pending_questions": questions,
        "research_notes": [],
        "iteration": 0,
    }


# ----------------------------------------------------------------- 2. Researcher
def researcher_node(state: ResearchState):
    llm = get_llm(0.1)
    notes = list(state.get("research_notes", []))

    for q in state.get("pending_questions", []):
        # 1) web search + vector DB me save
        web = web_search(q)
        if web:
            add_texts(
                [f"{r['title']}\n{r['snippet']}" for r in web],
                [
                    {"source": r["url"] or "", "title": r["title"] or "", "topic": state["topic"]}
                    for r in web
                ],
            )

        # 2) context = web results + RAG (uploaded docs / purani research)
        items, seen = [], set()
        for r in web:
            text = f"{r['title']}\n{r['snippet']}"
            seen.add(text)
            items.append((r["url"], text))
        for d in search_docs(q, k=4):
            if d.page_content in seen:
                continue
            seen.add(d.page_content)
            items.append((d.metadata.get("source", "unknown"), d.page_content))

        if not items:
            notes.append({"question": q, "notes": "No information found.", "sources": []})
            continue

        context = "\n\n".join(f"[Source: {s}]\n{t}" for s, t in items)[:7000]
        sources = list(dict.fromkeys(s for s, _ in items if s))

        answer = to_text(
            llm.invoke(
                [
                    SystemMessage(
                        content="You are a careful research assistant. Use ONLY the given context. "
                        "Write concise factual bullet-point notes. Mention the source URL/name "
                        "next to each fact. If the context is insufficient, say so clearly."
                    ),
                    HumanMessage(content=f"Question: {q}\n\nContext:\n{context}"),
                ]
            )
        )
        notes.append({"question": q, "notes": answer, "sources": sources})

    return {"research_notes": notes, "pending_questions": []}


# ----------------------------------------------------------------- 3. Critic
def critic_node(state: ResearchState):
    llm = get_llm(0.1)
    messages = [
        SystemMessage(
            content="You are a strict research critic. Check the notes for missing angles, "
            "unsupported claims, contradictions and weak sources. Be realistic: "
            "mark is_sufficient=true if the notes are good enough for a solid report."
        ),
        HumanMessage(content=f"Topic: {state['topic']}\n\nNotes:\n{_notes_text(state['research_notes'])}"),
    ]
    try:
        c = llm.with_structured_output(Critique).invoke(messages)
    except Exception:
        c = Critique(is_sufficient=True, weaknesses=[], follow_up_questions=[])

    iteration = state.get("iteration", 0)
    pending: List[str] = []
    if not c.is_sufficient and c.follow_up_questions and iteration < MAX_RESEARCH_LOOPS:
        pending = c.follow_up_questions[:3]
        iteration += 1

    critique_text = "Weaknesses:\n" + "\n".join(f"- {w}" for w in c.weaknesses) if c.weaknesses else "No major weaknesses."
    return {"critique": critique_text, "pending_questions": pending, "iteration": iteration}


def route_after_critic(state: ResearchState) -> str:
    return "researcher" if state.get("pending_questions") else "writer"


# ----------------------------------------------------------------- 4. Writer
def writer_node(state: ResearchState):
    llm = get_llm(0.4)
    sources = _all_sources(state["research_notes"])
    numbered = "\n".join(f"[{i}] {s}" for i, s in enumerate(sources, 1))

    system = (
        "You are a professional report writer. Write a well-structured Markdown report with: "
        "a '# ' title, '## Executive Summary', '## Key Findings', '## Detailed Analysis' "
        "(sub-sections with '### '), '## Challenges and Limitations', '## Conclusion'. "
        "Use ONLY facts from the notes, never invent facts or sources. "
        "Cite using [n] numbers that match the source list. "
        "Do NOT write a Sources section; it is added automatically."
    )
    user = (
        f"Topic: {state['topic']}\n\nResearch notes:\n{_notes_text(state['research_notes'], 12000)}"
        f"\n\nSource list:\n{numbered}\n\nCritic's remarks (mention limitations honestly):\n{state.get('critique', '')}"
    )

    feedback = state.get("human_feedback", "")
    if feedback:
        previous = state.get("draft_report", "").split("\n## Sources")[0]
        user += (
            f"\n\nPREVIOUS DRAFT:\n{previous}\n\n"
            f"REVIEWER FEEDBACK (apply this): {feedback}"
        )

    draft = to_text(llm.invoke([SystemMessage(content=system), HumanMessage(content=user)]))
    if sources:
        draft += "\n\n## Sources\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(sources, 1))
    return {"draft_report": draft}


# ----------------------------------------------------------------- 5. Human in the loop
def human_review_node(state: ResearchState):
    decision = interrupt(
        {"message": "Draft ready. Approve ya feedback do.", "draft": state["draft_report"]}
    )
    approved = bool(decision.get("approved", False))
    feedback = (decision.get("feedback") or "").strip()
    return {"approved": approved, "human_feedback": "" if approved else feedback}


def route_after_review(state: ResearchState) -> str:
    return "finalize" if state.get("approved") else "writer"


# ----------------------------------------------------------------- 6. Finalize
def finalize_node(state: ResearchState):
    report = state["draft_report"]
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", state["topic"]).strip("_")[:40] or "report"
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base = os.path.join(OUTPUT_DIR, f"{slug}_{stamp}")

    with open(base + ".md", "w", encoding="utf-8") as f:
        f.write(report)
    markdown_to_pdf(report, base + ".pdf", title=state["topic"])
    return {"final_report": report, "pdf_path": base + ".pdf", "md_path": base + ".md"}
