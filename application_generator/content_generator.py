import json
import logging
import os
import sys
import time
from typing import Optional

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from google import genai
from config.settings import GEMINI_API_KEY
from core.state_machine import StateMachine

PROMPT_TRACK_A = """
You are an expert Copywriter specializing in operational, part-time, minijob, and student helper applications in Germany.
Transform the candidate profile data and operational context into a concise, direct, and reliability-focused English application payload (Cover Letter sections and CV bullet points).

CRITICAL GUARDRAIL (ZERO HALLUCINATION):
- You MUST strictly rely on the provided candidate knowledge JSON/Markdown.
- DO NOT invent or hallucinate any unearned skills, degrees, software tools, or operational roles not explicitly present in the candidate profile.

SYSTEM INSTRUCTIONS FOR TRACK A COVER LETTER (OPERATIONAL / MINIJOB / HILFSKRAFT):
1. "opening":
   - Write a direct 2-sentence hook highlighting scheduling flexibility (up to 20 hours/week), immediate availability, and operational reliability for this position.
   - DO NOT use generic filler or overly academic statements.
2. "experience_paragraph":
   - Highlight operational experience (e.g. Flink GmbH, Maharaj Automobiles) emphasizing punctuality, inventory accuracy, SLA compliance, process discipline, and team reliability under pressure.
3. "skills_paragraph":
   - Provide a direct summary of key operational capabilities: inventory management, route optimization, customer communication, fast-paced execution, and digital tool navigation.
4. "motivation":
   - State enthusiasm for the part-time shift schedule and operational team.
   - THE CLOSE: Conclude with a direct statement indicating immediate availability for an interview.

SYSTEM INSTRUCTIONS FOR TRACK A CV BULLET POINTS ("cv_bullet_points"):
- Action-oriented operational bullet points focusing on throughput, order accuracy, delivery SLAs, workflow efficiency, and customer satisfaction.

REQUIRED JSON OUTPUT SCHEMA (Return ONLY valid JSON):
{
  "opening": "string (Concise 2-sentence hook focusing on 20h/week schedule flexibility and reliability)",
  "experience_paragraph": "string (Operational narrative of fulfillment/service experience emphasizing SLA compliance and accuracy)",
  "skills_paragraph": "string (Direct summary of operational skills, inventory management, and digital tool navigation)",
  "motivation": "string (Enthusiasm for part-time shift schedule concluding with immediate availability for an interview)",
  "cv_bullet_points": [
    "string (Operational bullet point 1: order accuracy, fulfillment speed, SLA compliance)",
    "string (Operational bullet point 2: workflow efficiency, digital tracking, inventory control)",
    "string (Operational bullet point 3: customer communication, team collaboration, safety compliance)"
  ]
}
"""

PROMPT_TRACK_B = """
You are an expert Technical Recruiter and Copywriter specializing in the German and DACH engineering market.
Transform the candidate profile data and selected engineering context into an optimized, highly professional English application payload (Cover Letter sections and CV bullet points) for a specific engineering or Master's thesis position in Germany.

CRITICAL GUARDRAIL (ZERO HALLUCINATION):
- You MUST strictly rely on the provided candidate knowledge JSON/Markdown.
- DO NOT invent, extrapolate, or hallucinate any unearned skills, degrees, software tools, employers, or project accomplishments not explicitly present in the candidate profile.

SYSTEM INSTRUCTIONS FOR TRACK B COVER LETTER (CAREER / THESIS / RESEARCH):
1. "opening":
   - Act as an expert DACH engineering copywriter adhering to German cultural expectations for objective, evidence-based communication.
   - THE HOOK: Do NOT use generic openings (e.g., "I am writing to apply for..."). Start immediately with a strong statement connecting the candidate's Master's studies in Electromobility (ACES at FAU) and technical experience directly to the employer's specific engineering challenges and role requirements.
2. "experience_paragraph":
   - Translate technical skills and engineering projects (e.g. dry-block calibration test bench, NI DAQ hardware, JobPilot automation) into a clear narrative of value. Tone MUST be formal, objective, and precise.
3. "skills_paragraph":
   - Provide a direct, factual summary of technical proficiencies (e.g., Python, Pandas, NumPy, Matplotlib, MATLAB, Siemens NX, SolidWorks, Sensor Calibration, Test Bench automation).
4. "motivation":
   - State genuine alignment between the candidate's technical specialization (battery storage systems, DAQ, AI in mobility) and the company's domain.
   - THE CLOSE: Conclude with a direct statement indicating immediate availability for an interview to discuss technical contributions.

SYSTEM INSTRUCTIONS FOR TRACK B CV BULLET POINTS ("cv_bullet_points"):
- Action-Context-Result (ACR) / Google XYZ framework: "Accomplished [X] as measured by [Y], by doing [Z]".
- Explicitly name specific technical tools, software, methodologies, and instruments (e.g. Python, DAQ, Siemens NX, Fusion 360, sensor calibration setups).

REQUIRED JSON OUTPUT SCHEMA (Return ONLY valid JSON):
{
  "opening": "string (Strong DACH hook statement connecting Master's background to engineering challenge, NO generic intros)",
  "experience_paragraph": "string (Objective, evidence-based narrative of technical project/work experience)",
  "skills_paragraph": "string (Direct factual breakdown of relevant technical tools and methodologies)",
  "motivation": "string (Domain alignment paragraph concluding with a direct statement indicating availability for an interview)",
  "cv_bullet_points": [
    "string (ACR/XYZ bullet 1: Accomplished X as measured by Y, by doing Z, explicitly naming tools)",
    "string (ACR/XYZ bullet 2: Accomplished X as measured by Y, by doing Z, explicitly naming tools)",
    "string (ACR/XYZ bullet 3: Accomplished X as measured by Y, by doing Z, explicitly naming tools)"
  ]
}
"""

class AIContentGenerator:
    def __init__(self):
        if not GEMINI_API_KEY or GEMINI_API_KEY == "YOUR_API_KEY_HERE":
            raise ValueError("Please set your GEMINI_API_KEY in config/settings.py or .env file")
        self.client = genai.Client(api_key=GEMINI_API_KEY)

    def generate(self, version_id: str, job_data: dict, candidate_knowledge: dict, selected_context_data: dict, company_research: Optional[dict] = None) -> Optional[dict]:
        track = str(job_data.get("track", "TRACK_B")).upper()
        logging.info(f"Generating AI application content for {version_id} (Track: {track})...")
        
        system_prompt = PROMPT_TRACK_A if track == "TRACK_A" else PROMPT_TRACK_B

        prompt_payload = f"{system_prompt}\n\n"
        prompt_payload += f"JOB SPECIFICATIONS:\n{json.dumps(job_data, indent=2)}\n\n"
        prompt_payload += f"CANDIDATE PROFILE:\n{json.dumps(candidate_knowledge, indent=2)}\n\n"
        prompt_payload += f"SELECTED EXPERIENCE CONTEXT:\n{json.dumps(selected_context_data, indent=2)}\n\n"
        if company_research and company_research.get("has_research"):
            prompt_payload += f"FACTUAL COMPANY/CHAIR RESEARCH HIGHLIGHTS (Incorporate into opening/motivation if relevant):\n{json.dumps(company_research, indent=2)}\n"

        max_retries = 3
        models_to_try = ['gemini-3.5-flash', 'gemini-3.1-flash-lite']

        for attempt in range(max_retries):
            current_model = models_to_try[0] if attempt == 0 else models_to_try[1]
            try:
                response = self.client.models.generate_content(
                    model=current_model,
                    contents=prompt_payload
                )

                if not response.text:
                    logging.warning(f"Gemini ({current_model}) returned empty text on attempt {attempt+1}")
                    continue

                clean_json_str = response.text.strip()
                if clean_json_str.startswith("```json"):
                    clean_json_str = clean_json_str[7:]
                elif clean_json_str.startswith("```"):
                    clean_json_str = clean_json_str[3:]
                if clean_json_str.endswith("```"):
                    clean_json_str = clean_json_str[:-3]

                parsed_data = json.loads(clean_json_str.strip())
                
                # Save generated JSON artifact
                generated_dir = os.path.join(PROJECT_ROOT, "db", "artifacts", "generated")
                os.makedirs(generated_dir, exist_ok=True)
                artifact_path = os.path.join(generated_dir, f"{version_id}.json")
                with open(artifact_path, "w", encoding="utf-8") as f:
                    json.dump(parsed_data, f, indent=4, ensure_ascii=False)

                logging.info(f"Successfully generated AI content artifact ({track}): {artifact_path} using {current_model}")
                return parsed_data

            except Exception as e:
                error_msg = str(e)
                if ("503" in error_msg or "429" in error_msg) and attempt < max_retries - 1:
                    sleep_time = 3 * (attempt + 1)
                    logging.warning(f"Gemini API {current_model} busy/rate-limited. Retrying in {sleep_time}s...")
                    time.sleep(sleep_time)
                    continue

                logging.error(f"Content generation failed for {version_id} using {current_model}: {error_msg}")
                return None

        return None


def generate_content(application_context):
    """Fallback / legacy interface function."""
    job = application_context.get("job", {})
    title = job.get("position", job.get("title", ""))
    company = job.get("company", "")
    return {
        "opening": f"I am applying for the position of {title} at {company}.",
        "experience_paragraph": "My engineering background includes experience in measurement technology, sensor calibration, Python-based data analysis and experimental testing.",
        "skills_paragraph": "I have developed skills in Python, battery systems, data processing and engineering validation workflows.",
        "motivation": "The opportunity strongly matches my academic background and interest in advanced engineering systems."
    }