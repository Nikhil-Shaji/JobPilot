import json
import logging
import os
import sys
import time

# Ensure project root is in path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import google.genai as genai
from config.settings import GEMINI_API_KEY
from core.state_machine import StateMachine

NORMALIZATION_PROMPT = """
You are an expert technical recruiter data extraction and job classification system for the DACH and German job market.
Extract the job posting details from the raw text and categorize the position into Track A (Income / Part-Time) or Track B (Career / Thesis).

CRITICAL DUAL-TRACK CLASSIFICATION RULES:
1. "track":
   - "TRACK_A": Assign for Minijobs (538€), general student work, warehouse/fulfillment support, delivery roles, operations assistance, or general university student helper (HiWi) roles.
   - "TRACK_B": Assign for Master's Theses (Masterarbeit), Bachelor's Theses, Industry Research projects, Engineering Working Student roles (Werkstudent in battery engineering, CAD, testing, measurement, data acquisition, software), or Engineering Internships (Praktikum).

2. "track_category":
   - "MINIJOB": 538€ minijobs, cleaning, catering, event support, basic retail/fulfillment.
   - "OPERATIONAL_WERKSTUDENT": Logistics, warehouse operations, general fulfillment support.
   - "HIWI": University chair student helper / scientific assistant (Wissenschaftliche Hilfskraft).
   - "MASTER_THESIS": Master's thesis / Masterarbeit (university or industry-sponsored).
   - "HIGH_SKILL_WERKSTUDENT": Technical/Engineering working student role (battery testing, CAD, Python, measurement tech, robotics).
   - "ENGINEERING_INTERN": Engineering internship / Praktikum.

3. "required_skills":
   - Aggressively extract ANY technical tools, software, programming languages, methodologies, or operational skills mentioned in the text (both German and English terms, e.g., Messtechnik, Sensorkalibrierung, Python, Siemens NX, Excel, Warehouse, Delivery).

REQUIRED JSON OUTPUT SCHEMA (Return ONLY valid JSON):
{
  "company": "string (Extract real company or institute name, or 'Unknown' if not found)",
  "title": "string (Clean, professional job title)",
  "location": "string (City, Country if available)",
  "job_type": "string (e.g., Minijob, Werkstudent, Masterarbeit, HiWi)",
  "track": "string ('TRACK_A' or 'TRACK_B')",
  "track_category": "string ('MINIJOB', 'OPERATIONAL_WERKSTUDENT', 'HIWI', 'MASTER_THESIS', 'HIGH_SKILL_WERKSTUDENT', 'ENGINEERING_INTERN')",
  "required_skills": ["string"],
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
        # Primary model: gemini-3.1-flash-lite (15 RPM free tier limit)
        # Fallback model: gemini-3.5-flash
        models_to_try = ['gemini-3.1-flash-lite', 'gemini-3.5-flash']
        
        for attempt in range(max_retries):
            current_model = models_to_try[attempt] if attempt < len(models_to_try) else models_to_try[-1]
            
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
                    json.dump(parsed_data, f, indent=4, ensure_ascii=False)
                
                track = parsed_data.get("track", "TRACK_B")
                track_category = parsed_data.get("track_category", "UNKNOWN")
                    
                StateMachine.transition_state(
                    version_id, 
                    "NORMALIZED",
                    context={
                        "normalized_json_path": artifact_path,
                        "track": track,
                        "track_category": track_category
                    }
                )
                logging.info(f"Successfully normalized: {artifact_path} using {current_model} | Track: {track} ({track_category})")
                return True

            except Exception as e:
                error_msg = str(e)
                if ("503" in error_msg or "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg) and attempt < max_retries - 1:
                    sleep_time = 5 * (attempt + 1)
                    logging.warning(f"Gemini API {current_model} rate limited or busy ({error_msg[:60]}). Retrying with backoff in {sleep_time}s...")
                    time.sleep(sleep_time)
                    continue 
                
                logging.error(f"Normalization failed for {version_id} using {current_model}: {error_msg}")
                StateMachine.flag_error(version_id, "RECOVERABLE", error_msg)
                return False
        return False