import time
import logging
from playwright.sync_api import sync_playwright, TimeoutError

class PlaywrightEngine:
    """
    Heavy-duty scraper for dynamic, JavaScript-rendered job boards (e.g., Workday).
    Controls a headless Chromium browser instance.
    """
    def __init__(self, config: dict):
        self.config = config
        # Convert seconds to milliseconds for Playwright
        self.timeout = config.get("runtime", {}).get("timeout", 60) * 1000 
        self.stealth = config.get("security", {}).get("stealth_required", False)
        
    def run(self, targets: list) -> list:
        """
        Launches a browser, navigates to target URLs, waits for network idle,
        and extracts the inner text of the body.
        """
        results = []
        try:
            with sync_playwright() as p:
                # Setup browser. Stealth settings can be expanded here (e.g., using playwright-stealth)
                browser_args = []
                if self.stealth:
                    browser_args.extend(["--disable-blink-features=AutomationControlled"])
                    
                browser = p.chromium.launch(headless=True, args=browser_args)
                context = browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                )
                page = context.new_page()
                page.set_default_timeout(self.timeout)

                for url in targets:
                    try:
                        logging.info(f"[Playwright] Navigating to {url}")
                        # Wait for network idle to ensure JS framework has loaded job cards
                        page.goto(url, wait_until="networkidle")
                        
                        # Fallback wait if networkidle fires too early on certain ATS
                        page.wait_for_timeout(3000) 
                        
                        # Extract all text. Let the downstream LLM handle the mess.
                        text_content = page.locator("body").inner_text()
                        
                        if text_content:
                            results.append({
                                "url": url,
                                "raw_text": text_content,
                                "engine": "playwright"
                            })
                            
                    except TimeoutError:
                        logging.error(f"[Playwright] Timeout navigating to {url}")
                    except Exception as e:
                        logging.error(f"[Playwright] Unexpected error on {url}: {e}")
                        
                    # Respect rate limits between URLs
                    time.sleep(2)

                browser.close()
        except Exception as e:
            logging.critical(f"[Playwright] Fatal browser execution error: {e}")
            
        return results