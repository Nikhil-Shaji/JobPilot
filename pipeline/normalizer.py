import json
import logging
import os
import sys
import time

# Ensure project root is in path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from google import genai
from config.settings import GEMINI_API_KEY
from core.state_machine import StateMachine

NORMALIZATION_PROMPT = """
You are an expert technical recruiter data extraction system.
Extract the following job posting details from the provided raw text.
Return ONLY valid JSON matching this exact schema. Do not include markdown formatting or backticks.

CRITICAL INSTRUCTION FOR SKILLS:
You MUST aggressively extract ANY technical tools, software, programming languages, methodologies, or engineering concepts mentioned in the text, EVEN IF they are not in a formal "requirements" list. 
If the text mentions Python, MATLAB, Testing, Measurement, etc., add them to required_skills.

SCHEMA:
{
  "company": "string (Extract the real company name, or 'Unknown' if not found)",
  "title": "string (Clean, professional job title)",
  "location": "string (City, Country if available)",
  "job_type": "string (e.g., Working Student, Full-Time)",
  "required_skills": ["string", "string"],
  "education_requirements": ["string"],
  "is_student_role": boolean
}

RAW TEXT TO EXTRACT FROM:
"""

class Normalizer:
    def __init__(self):
        if not GEMINI_API_KEY or GEMINI_API_KEY == "YOUR_API_KEY_HERE":
            raise ValueError("Please set your GEMINI_API_KEY in config/settings.py")
        self.client = genai.Client(api_key=GEMINI_API_KEY)

    def normalize(self, version_id: str, raw_text: str) -> bool:
        logging.info(f"Normalizing payload for {version_id}...")
        truncated_text = raw_text[:15000] # Prevent token overflow
        
        max_retries = 3
        # Use stable 3.5-flash as primary, fallback to stable 3.1-flash-lite
        models_to_try = ['gemini-3.5-flash', 'gemini-3.1-flash-lite']
        
        for attempt in range(max_retries):
            # Try the primary model first, fallback on subsequent attempts if needed
            current_model = models_to_try[0] if attempt == 0 else models_to_try[1]
            
            try:
                response = self.client.models.generate_content(
                    model=current_model, 
                    contents=f"{NORMALIZATION_PROMPT}\n\n{truncated_text}"
                )
                
                if not response.text:
                    StateMachine.flag_error(version_id, "RECOVERABLE", f"Gemini ({current_model}) returned empty text.")
                    return False
                    
                clean_json_str = response.text.strip()
                
                # Safely check for markdown fences without breaking the editor
                if clean_json_str.startswith("`" * 3 + "json"):
                    clean_json_str = clean_json_str[7:]
                elif clean_json_str.startswith("`" * 3):
                    clean_json_str = clean_json_str[3:]
                    
                if clean_json_str.endswith("`" * 3):
                    clean_json_str = clean_json_str[:-3]
                    
                parsed_data = json.loads(clean_json_str.strip())
                
                os.makedirs("db/artifacts/normalized", exist_ok=True)
                artifact_path = f"db/artifacts/normalized/{version_id}.json"
                
                with open(artifact_path, "w", encoding="utf-8") as f:
                    json.dump(parsed_data, f, indent=4)
                    
                StateMachine.transition_state(
                    version_id, 
                    "NORMALIZED",
                    context={"normalized_json_path": artifact_path}
                )
                logging.info(f"Successfully normalized: {artifact_path} using {current_model}")
                return True

            except Exception as e:
                error_msg = str(e)
                if "503" in error_msg and attempt < max_retries - 1:
                    sleep_time = 3 * (attempt + 1)
                    logging.warning(f"Gemini API {current_model} busy (503). Falling back to alternate model in {sleep_time}s...")
                    time.sleep(sleep_time)
                    continue 
                
                logging.error(f"Normalization failed for {version_id} using {current_model}: {error_msg}")
                StateMachine.flag_error(version_id, "RECOVERABLE", error_msg)
                return False
        return False