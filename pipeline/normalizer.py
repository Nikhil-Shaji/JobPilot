import json
import logging
import os
import sys
import time

# Ensure project root is in path
sys.path.insert(
    0,
    os.path.dirname(
        os.path.dirname(
            os.path.abspath(__file__)
        )
    )
)

from google import genai

from config.settings import GEMINI_API_KEY
from core.state_machine import StateMachine


NORMALIZATION_PROMPT = """
You are an expert technical recruiter data extraction system.

Extract the following job posting details from the provided raw text.

Return ONLY valid JSON matching this exact schema.
Do not include markdown formatting or backticks.

SCHEMA:

{
    "company": "string (Extract the real company name)",
    "title": "string (Clean, professional job title)",
    "location": "string (City, Country if available)",
    "job_type": "string (e.g., Working Student, Full-Time)",
    "required_skills": ["string", "string"],
    "is_student_role": boolean
}

RAW TEXT TO EXTRACT FROM:
"""


class Normalizer:

    def __init__(self):
        """
        Initialize Gemini client.
        """

        if (
            not GEMINI_API_KEY
            or GEMINI_API_KEY == "YOUR_API_KEY_HERE"
        ):
            raise ValueError(
                "Please set your GEMINI_API_KEY in config/settings.py"
            )

        self.client = genai.Client(
            api_key=GEMINI_API_KEY
        )


    def normalize(
        self,
        version_id: str,
        raw_text: str
    ) -> bool:
        """
        Convert raw job description into structured JSON.
        """

        logging.info(
            f"Normalizing payload for {version_id}..."
        )

        # Prevent token overflow
        truncated_text = raw_text[:15000]

        max_retries = 3

        for attempt in range(max_retries):

            try:

                response = self.client.models.generate_content(
                    model="gemini-3.6-flash",
                    contents=(
                        f"{NORMALIZATION_PROMPT}\n\n"
                        f"{truncated_text}"
                    )
                )

                if not response.text:

                    StateMachine.flag_error(
                        version_id,
                        "RECOVERABLE",
                        "Gemini returned empty response."
                    )

                    return False


                clean_json_str = response.text.strip()


                # Remove markdown code fences if Gemini returns them
                if clean_json_str.startswith(
                    "```json"
                ):
                    clean_json_str = clean_json_str[7:]

                elif clean_json_str.startswith(
                    "```"
                ):
                    clean_json_str = clean_json_str[3:]


                if clean_json_str.endswith(
                    "```"
                ):
                    clean_json_str = clean_json_str[:-3]


                parsed_data = json.loads(
                    clean_json_str.strip()
                )


                # Save normalized artifact
                artifact_dir = (
                    "db/artifacts/normalized"
                )

                os.makedirs(
                    artifact_dir,
                    exist_ok=True
                )


                artifact_path = (
                    f"{artifact_dir}/{version_id}.json"
                )


                with open(
                    artifact_path,
                    "w",
                    encoding="utf-8"
                ) as f:

                    json.dump(
                        parsed_data,
                        f,
                        indent=4,
                        ensure_ascii=False
                    )


                # Update state machine
                StateMachine.transition_state(
                    version_id,
                    "NORMALIZED",
                    context={
                        "normalized_json_path": artifact_path
                    }
                )


                logging.info(
                    f"Successfully normalized: {artifact_path}"
                )

                return True



            except Exception as e:

                error_msg = str(e)


                # Retry Gemini temporary overloads
                if (
                    "503" in error_msg
                    and attempt < max_retries - 1
                ):

                    sleep_time = 5 * (attempt + 1)

                    logging.warning(
                        "Gemini API busy (503). "
                        f"Retrying in {sleep_time}s "
                        f"(Attempt {attempt + 1}/{max_retries})"
                    )

                    time.sleep(
                        sleep_time
                    )

                    continue


                logging.error(
                    f"Normalization failed for {version_id}: "
                    f"{error_msg}"
                )


                StateMachine.flag_error(
                    version_id,
                    "RECOVERABLE",
                    error_msg
                )

                return False


        return False