<div align="center">

# Multi-Agent Research & Report Generator

**Turn any topic into a cited research report with cooperating AI agents, RAG and human approval.**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-1C3C3C)
![LangGraph](https://img.shields.io/badge/LangGraph-orchestration-2563eb)
![ChromaDB](https://img.shields.io/badge/ChromaDB-vector%20store-0d9488)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

</div>

---

## Preview

<p align="center">
  <img src="docs/images/preview-1-home.png" width="49%" alt="Home screen with topic input and knowledge base" />
  <img src="docs/images/preview-2-agents-running.png" width="49%" alt="Agents running with live progress" />
</p>
<p align="center">
  <img src="docs/images/preview-3-draft-review.png" width="49%" alt="Human review: approve or request changes" />
  <img src="docs/images/preview-4-report-ready.png" width="49%" alt="Report approved and PDF ready to download" />
</p>

## Overview

Instead of sending one huge prompt to an LLM, this project splits the work between specialised agents that are orchestrated as a graph with **LangGraph**:

| Agent | What it does |
|---|---|
| **Planner** | Breaks the topic into focused sub-questions (max 4) |
| **Researcher** | Searches the web, indexes snippets in ChromaDB, retrieves relevant chunks and writes cited notes |
| **Critic** | Reviews the notes for gaps and weak claims; can send the Researcher back for up to 2 extra rounds |
| **Writer** | Produces a structured Markdown report with numbered citations; revises it using your feedback |
| **Human review** | Pauses the graph (LangGraph `interrupt`) until you approve or request changes |
| **Finalize** | Saves the approved report as Markdown and exports a PDF |

## Features

- Multi-agent orchestration with conditional loops (Critic to Researcher, Human review to Writer)
- Retrieval-augmented generation over live web results **and your own PDF/TXT documents**
- Human-in-the-loop approval with unlimited revision rounds
- Durable state: runs are checkpointed in SQLite, so a paused review can be resumed
- Switch between a local **Ollama** model and **Google Gemini** with one environment variable
- Three interfaces: Streamlit web app, terminal runner, and FastAPI REST backend
- Automatic PDF + Markdown export with a numbered source list
- Optional LangSmith tracing for debugging agent and tool calls

## Architecture

<p align="center">
  <img src="docs/images/architecture.png" width="100%" alt="System architecture" />
</p>

### Workflow

1. You enter a topic (and optionally upload PDF/TXT files to the knowledge base).
2. The **Planner** creates sub-questions.
3. The **Researcher** answers each one using web search (Tavily if a key is set, otherwise DuckDuckGo) plus RAG retrieval from ChromaDB.
4. The **Critic** checks the notes. If they are insufficient it creates follow-up questions and the graph loops back (max 2 loops).
5. The **Writer** drafts the report with `[n]` citations and a Sources section.
6. The graph pauses. You **approve** or write **feedback**; feedback sends the draft back to the Writer.
7. On approval the report is saved to `outputs/` as `.md` and `.pdf`.

## Tech Stack

| Layer | Technology |
|---|---|
| Orchestration | LangGraph, LangChain |
| LLM | Ollama (`llama3.1`) or Google Gemini, structured output with Pydantic |
| RAG | ChromaDB, sentence-transformers (`all-MiniLM-L6-v2`) |
| Web search | DuckDuckGo (`ddgs`), Tavily (optional) |
| Persistence | SQLite checkpointer |
| Interfaces | Streamlit, FastAPI, CLI |
| Export | ReportLab |
| Observability | LangSmith |

## Project Structure

```
multi-agent-research-report-generator/
├── app.py               # Streamlit UI
├── api.py               # FastAPI backend
├── main.py              # Terminal runner
├── graph.py             # LangGraph wiring + SQLite checkpointer
├── agents.py            # Planner, Researcher, Critic, Writer, Human review, Finalize
├── rag.py               # ChromaDB store, local embeddings, PDF/TXT loader
├── tools.py             # Web search (Tavily / DuckDuckGo)
├── llm.py               # Ollama / Gemini selector
├── pdf_export.py        # Markdown to PDF
├── state.py             # Shared graph state
├── config.py            # Settings loaded from .env
├── tests/               # Offline tests (no LLM or internet needed)
├── docs/
│   ├── Project-Report.pdf
│   └── images/          # Architecture diagram and UI previews
├── outputs/             # Generated reports (git-ignored)
├── requirements.txt
├── requirements-dev.txt
└── .env.example
```

## Getting Started

### Prerequisites

- Python 3.10 or newer
- **Option A (local, free):** [Ollama](https://ollama.com) installed, then:
  ```bash
  ollama pull llama3.1
  ```
- **Option B (hosted):** a free Google Gemini API key from [Google AI Studio](https://aistudio.google.com)

### Installation

```bash
git clone https://github.com/faizanjutt473/multi-agent-research-report-generator.git
cd multi-agent-research-report-generator

python -m venv venv
# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Configuration

Copy the example file and edit it:

```bash
# Windows
copy .env.example .env
# Linux / macOS
cp .env.example .env
```

| Variable | Default | Description |
|---|---|---|
| `LLM_PROVIDER` | `ollama` | `ollama` or `gemini` |
| `OLLAMA_MODEL` | `llama3.1` | Local model name |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model name |
| `GOOGLE_API_KEY` | - | Required when `LLM_PROVIDER=gemini` |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Local sentence-transformers model |
| `TAVILY_API_KEY` | - | Optional; DuckDuckGo is used when empty |
| `LANGSMITH_TRACING` / `LANGSMITH_API_KEY` / `LANGSMITH_PROJECT` | - | Optional tracing |

Limits such as the number of sub-questions and critic loops are set in `config.py`.

> The first run downloads the embedding model, so it takes a little longer.

## Usage

### 1. Streamlit app (recommended)

```bash
streamlit run app.py
```

Enter a topic, optionally upload PDF/TXT files in the sidebar and click **Add to knowledge base**, then click **Generate Report**. Review the draft, then **Approve & Export PDF** or **Request changes**.

### 2. Terminal

```bash
python main.py
```

Type `y` to approve the draft, or type your feedback to get a revised version.

### 3. REST API

```bash
uvicorn api:app --reload
```

Interactive docs are available at `http://127.0.0.1:8000/docs`.

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/research` | Start a run with `{"topic": "..."}`; returns `thread_id` and the draft |
| `POST` | `/review` | Send `{"thread_id": "...", "approved": true}` or feedback to resume |
| `GET` | `/report/{thread_id}` | Status, draft and final report |
| `GET` | `/report/{thread_id}/pdf` | Download the exported PDF after approval |

```bash
curl -X POST http://127.0.0.1:8000/research \
  -H "Content-Type: application/json" \
  -d '{"topic": "AI in healthcare 2026"}'
```

Generated files are saved in `outputs/`.

## Testing

The tests use a fake LLM and fake tools, so they run offline:

```bash
pip install -r requirements-dev.txt
pytest
```

They cover the graph flow (pause for review, revision loop, approval) and PDF export.

## Limitations

- Report quality depends on the LLM; small local models give weaker analysis than larger hosted ones.
- Free web search can be rate-limited; use a Tavily key for more reliable results.
- The Critic is an LLM judgement, not a fact checker. Verify important claims against the cited sources.
- PDF export uses built-in fonts, so characters outside Latin-1 are replaced.
- Designed for single-user local use; there is no authentication.

## Roadmap

- [ ] Evaluation set for citation accuracy and coverage
- [ ] Docker image and cloud deployment guide
- [ ] User authentication and report history
- [ ] Token streaming in the UI and DOCX export
- [ ] More tools: arXiv, news APIs, website loaders

## Documentation

A detailed write-up with the architecture and agent descriptions is in [`docs/Project-Report.pdf`](docs/Project-Report.pdf).

## License

Released under the [MIT License](LICENSE).

## Author

**Muhammad Faizan Farooq** - ML / AI Engineer
GitHub: [@faizanjutt473](https://github.com/faizanjutt473)
