import os
import sys
import json
import logging
import requests
from typing import Dict, Any, List
from urllib.parse import urlparse
from bs4 import BeautifulSoup

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import google.genai as genai
from config.settings import GEMINI_API_KEY

try:
    from duckduckgo_search import DDGS
    DDG_AVAILABLE = True
except ImportError:
    DDG_AVAILABLE = False

SUMMARIZATION_PROMPT = """
You are an expert technical intelligence analyst for the German engineering and academic market.
Summarize the raw text snippets collected from a target employer or university chair website into a concise, factual 3-bullet research summary.

CRITICAL GUARDRAIL (ZERO HALLUCINATION):
- Extract ONLY facts explicitly present in the provided text.
- Do NOT invent, extrapolate, or fabricate any unearned project names, paper titles, or technologies.
- If the text does not contain relevant engineering or research details, return "has_research": false.

REQUIRED JSON OUTPUT SCHEMA:
{
  "has_research": boolean,
  "research_highlights": [
    "string (Factual research project, technology focus, or news highlight 1)",
    "string (Factual research project, technology focus, or news highlight 2)"
  ]
}

RAW TEXT SNIPPETS:
"""

class CompanyRAG:
    """
    Lightweight, In-Memory Deep RAG Module ("Super-Stalker").
    Executes primary target-domain scraping and fallback DuckDuckGo searches,
    summarizes factual research highlights via Gemini, and provides zero-hallucination
    context injection for Cover Letter generation ($0 API cost).
    """
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "de-DE,de;q=0.9,en;q=0.8"
        })
        if GEMINI_API_KEY and GEMINI_API_KEY != "YOUR_API_KEY_HERE":
            self.client = genai.Client(api_key=GEMINI_API_KEY)
        else:
            self.client = None

    def fetch_company_context(self, company_name: str, source_url: str = "") -> Dict[str, Any]:
        logging.info(f"[CompanyRAG] Conducting Deep RAG research for: {company_name}...")
        snippets = []

        # 1. Primary Tier: Domain Web Crawler
        if source_url and source_url.startswith("http"):
            domain_snippets = self._crawl_domain(source_url)
            if domain_snippets:
                snippets.extend(domain_snippets)

        # 2. Secondary Tier: Fallback DuckDuckGo Search
        if not snippets and DDG_AVAILABLE:
            ddg_snippets = self._search_duckduckgo(company_name)
            if ddg_snippets:
                snippets.extend(ddg_snippets)

        if not snippets:
            logging.info(f"[CompanyRAG] No external snippets found for {company_name}. Returning empty research context.")
            return {"has_research": False, "research_highlights": []}

        # 3. Summarize snippets in-memory via Gemini
        return self._summarize_snippets("\n\n".join(snippets))

    def _crawl_domain(self, url: str) -> List[str]:
        snippets = []
        try:
            parsed = urlparse(url)
            base_domain = f"{parsed.scheme}://{parsed.netloc}"
            
            # Scrape main page + subpages (/news, /forschung, /karriere)
            urls_to_check = [url]
            for path in ["/news", "/forschung", "/projects"]:
                urls_to_check.append(f"{base_domain}{path}")

            for target in urls_to_check[:2]:
                try:
                    res = self.session.get(target, timeout=8)
                    if res.status_code == 200 and "html" in res.headers.get("Content-Type", ""):
                        soup = BeautifulSoup(res.text, "html.parser")
                        for p in soup.find_all(["p", "h2", "h3", "li"])[:15]:
                            text = p.get_text().strip()
                            if len(text) > 40 and not any(skip in text.lower() for skip in ["cookie", "datenschutz", "impressum"]):
                                snippets.append(text)
                except Exception:
                    continue
        except Exception as e:
            logging.warning(f"[CompanyRAG] Domain crawling exception: {e}")
        return snippets[:10]

    def _search_duckduckgo(self, company_name: str) -> List[str]:
        snippets = []
        try:
            query = f"{company_name} research battery engineering news"
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=3))
                for r in results:
                    snippet = r.get("body", "") or r.get("title", "")
                    if snippet:
                        snippets.append(snippet)
        except Exception as e:
            logging.warning(f"[CompanyRAG] DuckDuckGo search exception: {e}")
        return snippets

    def _summarize_snippets(self, raw_text: str) -> Dict[str, Any]:
        if not self.client:
            return {"has_research": False, "research_highlights": []}

        try:
            truncated = raw_text[:8000]
            response = self.client.models.generate_content(
                model="gemini-3.1-flash-lite",
                contents=f"{SUMMARIZATION_PROMPT}\n\n{truncated}"
            )
            if not response.text:
                return {"has_research": False, "research_highlights": []}

            clean_str = response.text.strip()
            if clean_str.startswith("```json"):
                clean_str = clean_str[7:]
            elif clean_str.startswith("```"):
                clean_str = clean_str[3:]
            if clean_str.endswith("```"):
                clean_str = clean_str[:-3]

            data = json.loads(clean_str.strip())
            return data
        except Exception as e:
            logging.error(f"[CompanyRAG] Summarization failed: {e}")
            return {"has_research": False, "research_highlights": []}

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    rag = CompanyRAG()
    res = rag.fetch_company_context("Fraunhofer IISB", "https://jobs.fraunhofer.de")
    print("CompanyRAG Output:", json.dumps(res, indent=2))
