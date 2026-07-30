import requests
from bs4 import BeautifulSoup
import time
import logging

class HTTPEngine:
    """
    Lightweight HTTP scraper for static HTML job boards.
    Best suited for university pages and legacy ATS systems.
    """
    def __init__(self, config: dict):
        self.config = config
        self.timeout = config.get("runtime", {}).get("timeout", 30)
        self.max_retries = config.get("runtime", {}).get("retry_policy", {}).get("max_retries", 3)
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }

    def fetch(self, url: str) -> str:
        """
        Executes a GET request with basic retry logic.
        Returns the raw HTML string or an empty string on failure.
        """
        attempt = 0
        while attempt < self.max_retries:
            try:
                response = requests.get(url, headers=self.headers, timeout=self.timeout)
                response.raise_for_status()
                return response.text
            except requests.RequestException as e:
                attempt += 1
                logging.warning(f"[HTTP Engine] Attempt {attempt} failed for {url}: {e}")
                time.sleep(2 ** attempt) # Simple exponential backoff
                
        logging.error(f"[HTTP Engine] Max retries reached for {url}")
        return ""

    def run(self, targets: list) -> list:
        """
        Iterates over target URLs, fetches HTML, and returns a list of raw text payloads.
        Note: Specific DOM parsing (BeautifulSoup) is deferred to the Normalizer module
        to keep engines generic. We extract raw text to feed the LLM.
        """
        results = []
        for url in targets:
            html = self.fetch(url)
            if html:
                # Basic cleanup: Strip scripts and styles, extract text.
                soup = BeautifulSoup(html, "html.parser")
                for script in soup(["script", "style", "nav", "footer"]):
                    script.extract()
                
                text_content = soup.get_text(separator="\n", strip=True)
                results.append({
                    "url": url,
                    "raw_text": text_content,
                    "engine": "http"
                })
        return results