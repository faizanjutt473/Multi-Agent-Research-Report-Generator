import os
from typing import Dict, List


def _tavily_search(query: str, max_results: int) -> List[Dict]:
    from tavily import TavilyClient

    client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
    res = client.search(query=query, max_results=max_results)
    return [
        {
            "title": r.get("title", ""),
            "url": r.get("url", ""),
            "snippet": r.get("content", ""),
        }
        for r in res.get("results", [])
    ]


def _ddg_search(query: str, max_results: int) -> List[Dict]:
    from ddgs import DDGS

    with DDGS() as d:
        results = list(d.text(query, max_results=max_results))
    return [
        {
            "title": r.get("title", ""),
            "url": r.get("href", ""),
            "snippet": r.get("body", ""),
        }
        for r in results
    ]


def web_search(query: str, max_results: int = 5) -> List[Dict]:
    """Tavily key ho to Tavily, warna DuckDuckGo. Fail ho to empty list."""
    try:
        if os.getenv("TAVILY_API_KEY"):
            return _tavily_search(query, max_results)
        return _ddg_search(query, max_results)
    except Exception as e:  # network / rate limit
        print(f"[web_search] failed for '{query}': {e}")
        return []
