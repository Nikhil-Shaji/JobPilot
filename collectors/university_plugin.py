import os
import json
import time
import logging
import hashlib
from typing import Optional, List
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright
from collectors.base_collector import BaseCollector
from core.state_machine import StateMachine
import google.genai as genai
from pydantic import BaseModel, Field

load_dotenv()

class JobPosting(BaseModel):
    title: str = Field(description="The title of the thesis, student project, or working student position")
    description: str = Field(description="The full detailed description, requirements, and tasks")

class JobPostings(BaseModel):
    postings: list[JobPosting]

class UniversityCollector(BaseCollector):
    def __init__(self, headless: bool = True):
        self.headless = headless
        self.targets = [
            "https://www.faps.tf.fau.de/category/studentische-arbeiten/",
            "https://www.mfk.tf.fau.de/lehre/studien-und-abschlussarbeiten/",
            "https://www.studon.fau.de/studon/ilias.php?baseClass=ilrepositorygui&ref_id=3806374",
            "https://www.studon.fau.de/studon/ilias.php?baseClass=ilrepositorygui&ref_id=10611",
            "https://www.ltd.tf.fau.de/ltd/teaching/student-theses/",
            "https://www.studon.fau.de/studon/ilias.php?baseClass=ilrepositorygui&ref_id=1201",
            "https://www.eet.tf.fau.de/lehre/masterarbeiten-2/",
            "https://www.asm.tf.fau.de/teaching/student-projects/#collapse_0"
        ]
        self.sso_trigger_url = "https://www.studon.fau.de/studon/ilias.php?baseClass=ilrepositorygui&ref_id=3806374"
        
        self.username = os.getenv("FAU_USERNAME")
        self.password = os.getenv("FAU_PASSWORD")
        self.api_key = os.getenv("GEMINI_API_KEY")

        if self.api_key:
            self.client = genai.Client(api_key=self.api_key)
        else:
            self.client = None

    def _generate_id(self, company: str, title: str) -> str:
        """Generates a canonical hash ID locally."""
        unique_string = f"{company}_{title}".encode('utf-8')
        return hashlib.md5(unique_string).hexdigest()[:10]

    def collect(self) -> List[str]:
        """
        Executes automated SSO login and scrapes target university/chair URLs.
        Ingests extracted postings directly into db/jobpilot.sqlite.
        Returns a list of ingested version IDs.
        """
        if not self.username or not self.password or not self.client:
            logging.warning("[UniversityCollector] Missing FAU_USERNAME, FAU_PASSWORD, or GEMINI_API_KEY in environment.")
            return []

        ingested_version_ids = []

        with sync_playwright() as p:
            logging.info("[UniversityCollector] Launching Playwright browser...")
            browser = p.chromium.launch(headless=self.headless)
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            page = context.new_page()

            # 1. Fully Automated SSO Login Flow (No 2FA)
            try:
                logging.info(f"[UniversityCollector] Authenticating via SSO trigger: {self.sso_trigger_url}")
                page.goto(self.sso_trigger_url, wait_until="networkidle")

                # Handle Shibboleth / IdM SSO login redirect if present
                if "sso.uni-erlangen.de" in page.url or "idm.fau.de" in page.url or "login" in page.url:
                    logging.info("[UniversityCollector] SSO login page detected. Entering credentials...")
                    
                    # Flexible selector matching for username & password fields
                    if page.locator("input[name='username']").count() > 0:
                        page.fill("input[name='username']", self.username)
                    elif page.locator("#username").count() > 0:
                        page.fill("#username", self.username)
                    elif page.locator("input[type='text']").count() > 0:
                        page.fill("input[type='text']", self.username)

                    if page.locator("input[name='password']").count() > 0:
                        page.fill("input[name='password']", self.password)
                    elif page.locator("#password").count() > 0:
                        page.fill("#password", self.password)

                    # Click submit button
                    if page.locator("button[type='submit']").count() > 0:
                        page.click("button[type='submit']")
                    elif page.locator("input[type='submit']").count() > 0:
                        page.click("input[type='submit']")
                    elif page.locator("button:has-text('Anmelden')").count() > 0:
                        page.click("button:has-text('Anmelden')")

                    page.wait_for_load_state("networkidle")
                    logging.info("[UniversityCollector] SSO Authentication complete. Session active.")
            except Exception as e:
                logging.error(f"[UniversityCollector] SSO Login warning: {e}")

            # 2. Iterate through Target Chair & StudOn Repository URLs
            for url in self.targets:
                try:
                    logging.info(f"[UniversityCollector] Scanning portal: {url}")
                    page.goto(url, wait_until="networkidle")
                    page.wait_for_timeout(2000)

                    try:
                        main_content = page.locator("main").inner_text()
                    except Exception:
                        main_content = page.locator("body").inner_text()

                    if not main_content or len(main_content.strip()) < 50:
                        logging.warning(f"[UniversityCollector] Insufficient content extracted from {url}")
                        continue

                    # 3. Structured Job Extraction via Gemini
                    logging.info(f"[UniversityCollector] Extracting job postings via Gemini from {url}...")
                    extracted_data = self._extract_via_llm(main_content)

                    if extracted_data and extracted_data.postings:
                        company_name = self._determine_institute_name(url)
                        for posting in extracted_data.postings:
                            job_id = self._generate_id(company_name, posting.title)
                            
                            # 4. Direct Ingestion into SQLite Event-Driven State Machine
                            version_id = StateMachine.ingest_job(
                                company=company_name,
                                title=posting.title,
                                description=posting.description,
                                source="University SSO Portal",
                                source_url=f"{url}#{job_id}",
                                location="Erlangen/Nuremberg, Germany"
                            )
                            logging.info(f"   [DB INGESTED] {version_id} -- {company_name}: {posting.title} (State: DISCOVERED)")
                            ingested_version_ids.append(version_id)

                except Exception as e:
                    logging.error(f"[UniversityCollector] Error scanning {url}: {e}")

                # Rate-limiting throttle: mandatory 13s delay between pages for Free Tier quota compliance
                time.sleep(13)

            browser.close()

        return ingested_version_ids

    def _extract_via_llm(self, text: str) -> Optional[JobPostings]:
        """Passes raw page text to Gemini and extracts structured JobPostings with backoff retries."""
        prompt = f"""
        Extract all student job postings, thesis topics (Bachelor/Master), and research assistant / working student roles from the following raw text.
        Return a list of objects containing the exact title and the detailed description.

        RAW TEXT:
        {text[:12000]}
        """
        max_retries = 3
        models_to_try = ['gemini-3.1-flash-lite', 'gemini-3.5-flash']

        for attempt in range(max_retries):
            current_model = models_to_try[attempt] if attempt < len(models_to_try) else models_to_try[-1]
            try:
                response = self.client.models.generate_content(
                    model=current_model,
                    contents=prompt,
                    config=genai.types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=JobPostings,
                        temperature=0.0,
                    ),
                )
                
                if not response.text:
                    logging.warning(f"[UniversityCollector] LLM ({current_model}) returned empty response on attempt {attempt+1}.")
                    continue
                    
                parsed_data = JobPostings.model_validate_json(response.text)
                return parsed_data
                
            except Exception as e:
                error_msg = str(e)
                if ("429" in error_msg or "503" in error_msg or "RESOURCE_EXHAUSTED" in error_msg) and attempt < max_retries - 1:
                    sleep_time = 15 * (attempt + 1)
                    logging.warning(f"[UniversityCollector] Gemini ({current_model}) rate-limited/busy. Retrying in {sleep_time}s...")
                    time.sleep(sleep_time)
                    continue

                logging.error(f"[UniversityCollector] LLM Extraction Error using {current_model}: {e}")
                return None

        return None

    def _determine_institute_name(self, url: str) -> str:
        url_lower = url.lower()
        if "faps" in url_lower: return "FAU - FAPS"
        if "mfk" in url_lower: return "FAU - MFK"
        if "ltd" in url_lower: return "FAU - LTD"
        if "eet" in url_lower: return "FAU - EET"
        if "asm" in url_lower: return "FAU - ASM"
        return "FAU Research Institute"