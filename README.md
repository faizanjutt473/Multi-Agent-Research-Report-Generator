# Multi-Agent Research & Report Generator

Planner, Researcher, Critic and Writer agents (LangGraph) collaborate using web search and RAG (ChromaDB)
to produce structured reports, with human-in-the-loop approval and PDF export.

## Run
```
copy .env.example .env      # keys / provider set karein
python main.py              # terminal test
streamlit run app.py        # UI
uvicorn api:app --reload    # REST API (docs: /docs)
```
