import os
import re
from playwright.sync_api import sync_playwright

class UniversitySubmitter:
    def __init__(self):
        self.resume_path = os.path.abspath("resume.pdf")
        
    def apply(self, job: dict) -> bool:
        """
        Navigates to the URL, extracts the contact email, 
        and prepares the application dispatch.
        """
        print(f"\nInitiating application sequence for: {job.get('title')}")
        
        url = job.get("url")
        if not url:
            print("[!] No URL provided in job object.")
            return False

        # Extract the base URL without the hash fragment
        target_url = url.split('#')[0]

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False)
            context = browser.new_context()
            page = context.new_page()

            try:
                print(f"Navigating to {target_url}...")
                page.goto(target_url)
                page.wait_for_load_state("networkidle")
                
                # Extract page text to parse for contact info
                content = page.locator("body").inner_text()
                
                # Regex pattern for standard email addresses
                email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
                emails = set(re.findall(email_pattern, content))
                
                # Prioritize official university emails
                fau_emails = [e for e in emails if "fau.de" in e.lower()]
                
                target_email = None
                if fau_emails:
                    target_email = fau_emails[0]
                    print(f"[*] Found official contact email: {target_email}")
                elif emails:
                    target_email = list(emails)[0]
                    print(f"[*] Found external contact email: {target_email}")
                else:
                    print("[!] No email addresses found on the page. Manual review required.")
                    return False
                
                # TODO: Implement SMTP protocol to dispatch the generated PDFs
                print(f"[*] Ready to dispatch application package to {target_email}")
                
                return True
                
            except Exception as e:
                print(f"[!] Automation failed for {target_url}: {e}")
                return False
            finally:
                browser.close()