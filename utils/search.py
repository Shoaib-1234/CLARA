"""Web search utilities using Tavily and DuckDuckGo fallback"""

from config import TAVILY_API_KEY
import streamlit as st

def tavily_search(query: str) -> str:
    """Search using Tavily API"""
    try:
        from tavily import TavilyClient
        if TAVILY_API_KEY:
            client = TavilyClient(api_key=TAVILY_API_KEY)
            results = client.search(query, max_results=4, search_depth="advanced")
            snips = [r.get("content", "") for r in results.get("results", []) if r.get("content")]
            return "\n\n".join(snips[:4]) if snips else "No results."
    except Exception:
        pass
    return duckduckgo_search(query)

def duckduckgo_search(query: str) -> str:
    """Fallback search using DuckDuckGo"""
    import requests
    from bs4 import BeautifulSoup
    
    try:
        url = f"https://html.duckduckgo.com/html/?q={query.replace(' ', '+')}"
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        soup = BeautifulSoup(r.text, "html.parser")
        results = [s.get_text(strip=True) for s in soup.find_all("a", class_="result__snippet")[:4]]
        return "\n".join(results) if results else "No results found."
    except Exception:
        return "Search currently unavailable."

@st.cache_data(ttl=3600)
def web_search(query: str) -> str:
    """Tool function for web search (cached for 1 hour)"""
    return tavily_search(query)