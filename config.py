import os
from dotenv import load_dotenv

load_dotenv()

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

CHROMA_DIR = "chroma_db"
CHECKPOINT_DB = "checkpoints.db"
OUTPUT_DIR = "outputs"

MAX_SUB_QUESTIONS = 4      # planner kitne sub-questions banaye
MAX_RESEARCH_LOOPS = 2     # critic kitni baar dobara research karwa sakta hai

os.makedirs(OUTPUT_DIR, exist_ok=True)
