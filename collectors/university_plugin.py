import os
import json
import time
import hashlib
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright
from collectors.base_collector import BaseCollector
from google import genai
from pydantic import BaseModel, Field

load_dotenv()

# -------------------------------------------------
# Define the strict LLM Output Schema
# -------------------------------------------------
class JobPosting(BaseModel):
    title: str = Field(description="The title of the thesis, student project, or working student position")
    description: str = Field(description="The full detailed description, requirements, and tasks")

class JobPostings(BaseModel):
    postings: list[JobPosting]

# -------------------------------------------------
# Collector Implementation
# -------------------------------------------------
class UniversityCollector(BaseCollector):
    def __init__(self):
        self.targets = [
            "https://www.faps.tf.fau.de/category/studentische-arbeiten/",
            "https://www.mfk.tf.fau.de/lehre/studien-und-abschlussarbeiten/#effiziente-toleranzanalyse-fuer-nicht-geometrische-zielgroessen-durch-multi-fidelity-polynomial-chaos-expansion",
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
            self.client = genai.Client()

    def _generate_id(self, company: str, title: str) -> str:
        """Generates a consistent hash ID locally."""
        unique_string = f"{company}_{title}".encode('utf-8')
        return hashlib.md5(unique_string).hexdigest()[:10]

    def collect(self) -> list[dict]:
        if not self.username or not self.password or not self.api_key:
            print("[!] Missing FAU_USERNAME, FAU_PASSWORD, or GEMINI_API_KEY in .env")
            return []

        collected_jobs = []
        save_dir = os.path.join("jobs", "incoming")
        os.makedirs(save_dir, exist_ok=True)

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False)
            context = browser.new_context()
            page = context.new_page()

            print("Authenticating via SSO...")
            page.goto(self.sso_trigger_url)

            if "sso.uni-erlangen.de" in page.url:
                page.fill("input[name='username']", self.username)
                page.fill("input[name='password']", self.password)
                page.click("button[type='submit']")
                page.wait_for_load_state("networkidle")

            for url in self.targets:
                print(f"Scanning: {url}")
                page.goto(url)
                page.wait_for_load_state("networkidle")

                try:
                    main_content = page.locator("main").inner_text()
                except Exception:
                    main_content = page.locator("body").inner_text()

                print("Extracting postings via Gemini...")
                extracted_data = self._extract_via_llm(main_content)

                if extracted_data and extracted_data.postings:
                    for posting in extracted_data.postings:
                        company_name = self._determine_institute_name(url)
                        
                        job_id = self._generate_id(company_name, posting.title)
                        
                        job = {
                            "id": job_id,
                            "company": company_name,
                            "title": posting.title,
                            "position": posting.title,
                            "description": posting.description,
                            "location": "Erlangen/Nuremberg, Germany",
                            "url": f"{url}#{job_id}",
                            "student_role": True,
                            "skills": [],
                            "source": "university",
                            "collected_date": time.strftime("%Y-%m-%d %H:%M:%S")
                        }
                        
                        filepath = os.path.join(save_dir, f"university_{job_id}.json")
                        with open(filepath, "w", encoding="utf-8") as f:
                            json.dump(job, f, indent=4, ensure_ascii=False)
                        
                        print(f"Saved: {filepath}")
                        collected_jobs.append(job)

                time.sleep(12)

            browser.close()

        return collected_jobs

    def _extract_via_llm(self, text: str) -> JobPostings | None:
        """Passes raw text to Gemini and demands a structured Pydantic response."""
        prompt = f"""
        Extract all student job postings, thesis topics, and research assistant roles from the following text.
        Return a list of objects containing the exact title and the detailed description.
        
        TEXT:
        {text}
        """
        try:
            response = self.client.models.generate_content(
                model='gemini-3.5-flash',
                contents=prompt,
                config=genai.types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=JobPostings,
                    temperature=0.0,
                ),
            )
            
            if not response.text:
                print("[!] LLM returned an empty text response.")
                return None
                
            parsed_data = JobPostings.model_validate_json(response.text)
            return parsed_data
            
        except Exception as e:
            print(f"[!] LLM Extraction Error: {str(e)}")
            return None

    def _determine_institute_name(self, url: str) -> str:
        if "faps" in url: return "FAU - FAPS"
        if "mfk" in url: return "FAU - MFK"
        if "ltd" in url: return "FAU - LTD"
        if "eet" in url: return "FAU - EET"
        if "asm" in url: return "FAU - ASM"
        return "FAU Research"