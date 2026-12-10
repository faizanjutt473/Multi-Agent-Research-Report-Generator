import os
import tempfile
import uuid

import streamlit as st
from langgraph.types import Command

from config import GEMINI_MODEL, LLM_PROVIDER, OLLAMA_MODEL
from graph import build_graph, initial_state, is_waiting_for_review, run_stream
from rag import add_file

st.set_page_config(page_title="Multi-Agent Research Generator", page_icon="🔎", layout="wide")


@st.cache_resource
def load_graph():
    return build_graph()


graph = load_graph()
ss = st.session_state
ss.setdefault("thread_id", None)
ss.setdefault("stage", "idle")

LABELS = {
    "planner": "🧭 Planner: sub-questions ban gaye",
    "researcher": "🔎 Researcher: web search + RAG mukammal",
    "critic": "🧐 Critic: notes check ho gaye",
    "writer": "✍️ Writer: draft tayyar",
    "human_review": "🙋 Human review ka intezar",
    "finalize": "📄 PDF export ho gayi",
}


def cfg() -> dict:
    return {"configurable": {"thread_id": ss.thread_id}}


def execute(payload):
    try:
        with st.status("Agents kaam kar rahe hain...", expanded=True) as status:
            for node, _ in run_stream(graph, payload, cfg()):
                st.write(LABELS.get(node, node))
            status.update(label="Agents ka step mukammal", state="complete", expanded=False)
        ss.stage = "review" if is_waiting_for_review(graph, cfg()) else "done"
    except Exception as e:
        st.error(f"Error: {e}")
        ss.stage = "idle"


# ------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("⚙️ Settings")
    model = GEMINI_MODEL if LLM_PROVIDER == "gemini" else OLLAMA_MODEL
    st.caption(f"LLM: **{LLM_PROVIDER}** / `{model}`")

    st.subheader("📚 Knowledge base (RAG)")
    files = st.file_uploader("PDF ya TXT upload karein", type=["pdf", "txt"], accept_multiple_files=True)
    if st.button("Add to knowledge base") and files:
        for f in files:
            suffix = os.path.splitext(f.name)[1]
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(f.getbuffer())
                path = tmp.name
            n = add_file(path, f.name)
            os.remove(path)
            st.success(f"{f.name}: {n} chunks add hue")

# ------------------------------------------------------------- main
st.title("🔎 Multi-Agent Research & Report Generator")

if ss.stage == "idle":
    topic = st.text_input("Research topic", placeholder="AI in healthcare 2026")
    if st.button("Generate Report", type="primary") and topic.strip():
        ss.thread_id = str(uuid.uuid4())
        ss.topic = topic.strip()
        execute(initial_state(ss.topic))
        st.rerun()

elif ss.stage == "review":
    values = graph.get_state(cfg()).values
    st.subheader(f"Draft: {ss.topic}")

    with st.expander("Planner ke sub-questions"):
        for q in values.get("sub_questions", []):
            st.markdown(f"- {q}")
    with st.expander("Critic ka feedback"):
        st.text(values.get("critique", ""))

    st.markdown(values["draft_report"])
    st.divider()
    feedback = st.text_area("Changes chahiye? Yahan likhein (approve ke liye khali chorein)")
    c1, c2 = st.columns(2)
    if c1.button("✅ Approve & Export PDF", type="primary"):
        execute(Command(resume={"approved": True, "feedback": ""}))
        st.rerun()
    if c2.button("✏️ Request changes"):
        if not feedback.strip():
            st.warning("Pehle changes likhein.")
        else:
            execute(Command(resume={"approved": False, "feedback": feedback}))
            st.rerun()

elif ss.stage == "done":
    values = graph.get_state(cfg()).values
    st.success("Report approve ho gayi aur PDF ban gayi!")
    st.markdown(values["final_report"])
    pdf_path = values.get("pdf_path")
    if pdf_path and os.path.exists(pdf_path):
        with open(pdf_path, "rb") as f:
            st.download_button("⬇️ Download PDF", f, file_name=os.path.basename(pdf_path), mime="application/pdf")
    if st.button("Nayi report"):
        ss.stage = "idle"
        ss.thread_id = None
        st.rerun()
