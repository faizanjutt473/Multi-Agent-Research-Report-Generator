import sqlite3

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

from agents import (
    critic_node,
    finalize_node,
    human_review_node,
    planner_node,
    researcher_node,
    route_after_critic,
    route_after_review,
    writer_node,
)
from config import CHECKPOINT_DB
from state import ResearchState


def build_graph():
    g = StateGraph(ResearchState)
    g.add_node("planner", planner_node)
    g.add_node("researcher", researcher_node)
    g.add_node("critic", critic_node)
    g.add_node("writer", writer_node)
    g.add_node("human_review", human_review_node)
    g.add_node("finalize", finalize_node)

    g.add_edge(START, "planner")
    g.add_edge("planner", "researcher")
    g.add_edge("researcher", "critic")
    g.add_conditional_edges("critic", route_after_critic, {"researcher": "researcher", "writer": "writer"})
    g.add_edge("writer", "human_review")
    g.add_conditional_edges("human_review", route_after_review, {"finalize": "finalize", "writer": "writer"})
    g.add_edge("finalize", END)

    conn = sqlite3.connect(CHECKPOINT_DB, check_same_thread=False)
    return g.compile(checkpointer=SqliteSaver(conn))


def initial_state(topic: str) -> dict:
    return {
        "topic": topic,
        "sub_questions": [],
        "pending_questions": [],
        "research_notes": [],
        "critique": "",
        "iteration": 0,
        "draft_report": "",
        "human_feedback": "",
        "approved": False,
        "final_report": "",
        "pdf_path": "",
        "md_path": "",
    }


def run_stream(graph, payload, config):
    """Har node ke complete hone par (node_name, update) yield karta hai."""
    for chunk in graph.stream(payload, config, stream_mode="updates"):
        for node, update in chunk.items():
            if node.startswith("__"):   # __interrupt__ skip
                continue
            yield node, update


def is_waiting_for_review(graph, config) -> bool:
    return bool(graph.get_state(config).next)
