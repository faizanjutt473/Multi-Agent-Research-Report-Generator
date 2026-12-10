from config import LLM_PROVIDER, OLLAMA_MODEL, GEMINI_MODEL


def get_llm(temperature: float = 0.2):
    """Env ke hisaab se Ollama ya Gemini ka chat model return karta hai."""
    if LLM_PROVIDER == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(model=GEMINI_MODEL, temperature=temperature)

    from langchain_ollama import ChatOllama

    return ChatOllama(model=OLLAMA_MODEL, temperature=temperature)


def to_text(response) -> str:
    """LLM response se plain text nikalta hai (string ya list dono handle)."""
    content = response.content
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for p in content:
            parts.append(p if isinstance(p, str) else p.get("text", ""))
        return "".join(parts)
    return str(content)
