import hashlib
import os
from functools import lru_cache
from typing import Dict, List

from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import CHROMA_DIR, EMBEDDING_MODEL


class LocalEmbeddings(Embeddings):
    """sentence-transformers wala local embedding model (free, offline)."""

    def __init__(self, model_name: str = EMBEDDING_MODEL):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model_name)

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return self.model.encode(texts, normalize_embeddings=True).tolist()

    def embed_query(self, text: str) -> List[float]:
        return self.model.encode([text], normalize_embeddings=True)[0].tolist()


@lru_cache(maxsize=1)
def get_store() -> Chroma:
    return Chroma(
        collection_name="research",
        embedding_function=LocalEmbeddings(),
        persist_directory=CHROMA_DIR,
    )


def _make_id(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def add_texts(texts: List[str], metadatas: List[Dict]) -> None:
    """Texts ko vector DB me daalta hai (duplicates automatically skip/upsert)."""
    unique = {}
    for t, m in zip(texts, metadatas):
        if t and t.strip():
            unique[_make_id(t)] = (t, m)
    if not unique:
        return
    ids = list(unique.keys())
    get_store().add_texts(
        texts=[v[0] for v in unique.values()],
        metadatas=[v[1] for v in unique.values()],
        ids=ids,
    )


def search_docs(query: str, k: int = 4):
    try:
        return get_store().similarity_search(query, k=k)
    except Exception as e:
        print(f"[rag] search failed: {e}")
        return []


def add_file(path: str, source_name: str) -> int:
    """PDF ya TXT file ko chunk karke knowledge base me add karta hai."""
    from langchain_community.document_loaders import PyPDFLoader, TextLoader

    ext = os.path.splitext(path)[1].lower()
    loader = PyPDFLoader(path) if ext == ".pdf" else TextLoader(path, encoding="utf-8")
    docs = loader.load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
    chunks = splitter.split_documents(docs)
    texts = [c.page_content for c in chunks]
    metas = [
        {"source": source_name, "title": source_name, "topic": "uploaded"}
        for _ in chunks
    ]
    add_texts(texts, metas)
    return len(chunks)
