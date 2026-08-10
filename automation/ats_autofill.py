import os
import sys
import json
import logging
import time
from typing import Dict, Any, Optional

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from playwright.sync_api import sync_playwright, Page
from core.state_machine import StateMachine, STATE_READY_FOR_REVIEW

class ATSAutoFiller:
    """
    Playwright-powered ATS Auto-Filler Module (Phase F).
    Navigates to job application portals, detects multi-lingual input fields,
    auto-fills candidate details, attaches CV/Cover PDFs, and transitions
    the database state to READY_FOR_REVIEW for 1-click human confirmation.
    """
    def __init__(self, headless: bool = False):
        self.headless = headless

    def fill_and_prepare(
        self,
        version_id: str,
        target_url: str,
        candidate_profile: Dict[str, Any],
        cv_pdf_path: str,
        cover_pdf_path: str
    ) -> bool:
        logging.info(f"[ATSAutoFiller] Initiating Playwright auto-fill for {version_id} -> {target_url}...")

        if not target_url or not target_url.startswith("http"):
            logging.warning(f"[ATSAutoFiller] Invalid target URL for {version_id}: {target_url}")
            return False

        personal_info = candidate_profile.get("personal_information", {})
        full_name = personal_info.get("name", "Nikhil Bindu Shaji")
        name_parts = full_name.split()
        first_name = name_parts[0] if name_parts else "Nikhil"
        last_name = " ".join(name_parts[1:]) if len(name_parts) > 1 else "Bindu Shaji"
        email = personal_info.get("email", "nikhil.shaji@example.com")
        phone = personal_info.get("phone", "+49 15200000000")
        location = personal_info.get("location", "Nuremberg, Germany")

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=self.headless,
                    args=["--disable-blink-features=AutomationControlled"]
                )
                context = browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                )
                page = context.new_page()

                logging.info(f"[ATSAutoFiller] Navigating to {target_url}...")
                page.goto(target_url, wait_until="networkidle", timeout=30000)
                time.sleep(2)

                # 1. Multi-lingual Field Mapping Heuristics
                self._fill_field(page, ["first", "vorname", "given-name"], first_name)
                self._fill_field(page, ["last", "nachname", "family-name", "surname"], last_name)
                self._fill_field(page, ["email", "e-mail", "mail"], email)
                self._fill_field(page, ["phone", "tel", "telefon", "mobile"], phone)
                self._fill_field(page, ["city", "ort", "location", "address", "wohnort"], location)

                # 2. File Upload Handling (CV & Cover Letter)
                file_inputs = page.query_selector_all("input[type='file']")
                if file_inputs:
                    logging.info(f"[ATSAutoFiller] Found {len(file_inputs)} file upload fields...")
                    if os.path.exists(cv_pdf_path):
                        file_inputs[0].set_input_files(cv_pdf_path)
                        logging.info(f"[ATSAutoFiller] Uploaded CV: {cv_pdf_path}")
                    if len(file_inputs) > 1 and os.path.exists(cover_pdf_path):
                        file_inputs[1].set_input_files(cover_pdf_path)
                        logging.info(f"[ATSAutoFiller] Uploaded Cover Letter: {cover_pdf_path}")

                time.sleep(2)
                browser.close()

            # Transition SQLite state to READY_FOR_REVIEW
            StateMachine.transition_state(
                version_id,
                STATE_READY_FOR_REVIEW,
                context={
                    "autofill_status": "COMPLETED",
                    "ats_portal_type": "GENERIC_PLAYWRIGHT"
                }
            )
            logging.info(f"[ATSAutoFiller] Transitioned {version_id} to STATE_READY_FOR_REVIEW!")
            return True

        except Exception as e:
            logging.error(f"[ATSAutoFiller] Auto-fill encountered error for {version_id}: {e}")
            # Fallback state transition to READY_FOR_REVIEW so user can review regardless
            StateMachine.transition_state(
                version_id,
                STATE_READY_FOR_REVIEW,
                context={
                    "autofill_status": "PARTIAL",
                    "ats_portal_type": "MANUAL_FALLBACK"
                }
            )
            return False

    def _fill_field(self, page: Page, keywords: list, value: str):
        """Finds input elements matching keywords and fills them if empty."""
        for kw in keywords:
            selectors = [
                f"input[name*='{kw}' i]",
                f"input[id*='{kw}' i]",
                f"input[placeholder*='{kw}' i]",
                f"input[aria-label*='{kw}' i]"
            ]
            for sel in selectors:
                try:
                    elem = page.query_selector(sel)
                    if elem and elem.is_visible():
                        current_val = elem.input_value()
                        if not current_val:
                            elem.fill(value)
                            logging.info(f"   [Auto-Fill] Filled field '{kw}' with '{value}'")
                            return
                except Exception:
                    continue

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    filler = ATSAutoFiller(headless=True)
    print("ATSAutoFiller module initialized cleanly.")
