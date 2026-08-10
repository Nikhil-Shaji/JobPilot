import logging
from typing import List, Dict, Any
from ranking.matcher import calculate_skill_match
from models.job_analysis import JobAnalysis
from utils.text_normalizer import normalize_text

# ==============================================================================
# Dynamic Location Definitions for Track A ($0 API Cost)
# ==============================================================================
# Local Zone (0-15 km from Nuremberg): Minijobs & Local Student Roles
LOCAL_0_15KM = [
    "nuremberg", "nürnberg", "erlangen", "fürth", "fuerth",
    "schwabach", "zirndorf", "oberasbach", "stein"
]

# Extended Zone (15-50 km from Nuremberg): Werkstudent & HiWi Positions
EXTENDED_15_50KM = [
    "herzogenaurach", "forchheim", "neumarkt", "neumarkt in der oberpfalz",
    "bamberg", "lauf", "lauf an der pegnitz", "roth", "altdorf",
    "neustadt an der aisch", "neustadt", "pegnitz", "höchstadt", "hoechstadt",
    "bad windsheim", "erlangen-höchstadt", "nürnberger land"
]


def calculate_final_score(knowledge: Dict[str, Any], job: Dict[str, Any]) -> JobAnalysis:
    """
    Main entry point for Dual-Track Eligibility Scoring.
    Routes evaluation to _score_track_a() or _score_track_b() based on track metadata.
    """
    track = str(job.get("track", "TRACK_B")).upper()
    track_category = str(job.get("track_category", "UNKNOWN")).upper()

    logging.info(f"[Scorer] Scoring job for track: {track} ({track_category})")

    if track == "TRACK_A":
        return _score_track_a(knowledge, job, track, track_category)
    else:
        return _score_track_b(knowledge, job, track, track_category)


def _score_track_a(knowledge: Dict[str, Any], job: Dict[str, Any], track: str, track_category: str) -> JobAnalysis:
    """
    Track A: Income & Part-Time Focus (Minijob, Werkstudent Operational, HiWi).
    Rubric:
      - Schedule Flexibility (35%): Student-friendly, max 20h/week, flexible shifts.
      - Dynamic Location (35%):
          * MINIJOB: 100% if in LOCAL_0_15KM, else 0%.
          * WERKSTUDENT / HIWI / OPERATIONAL: 100% if in LOCAL_0_15KM or EXTENDED_15_50KM, else 0%.
      - Basic Skills & Communication (20%): Does not penalize for missing engineering skills.
      - Preferences (10%): Contract type matching (Werkstudent, Minijob, HiWi, Part-Time).
    """
    job_title = job.get("position", {}).get("title", "")
    company_name = job.get("company", {}).get("name", "")
    job_type = normalize_text(job.get("job_type", ""))
    job_location = normalize_text(job.get("location", ""))
    job_skills = job.get("required_skills", [])
    
    full_text = normalize_text(f"{job_title} {job_type} {' '.join(job_skills)}")

    # 1. Schedule Flexibility Score (35%)
    schedule_keywords = ["flexibel", "flexible", "student", "werkstudent", "minijob", "538", "part-time", "teilzeit", "schicht", "20h", "stunden", "hiwi"]
    has_flex_keywords = any(kw in full_text for kw in schedule_keywords)
    schedule_score = 100.0 if has_flex_keywords or job.get("is_student_role", True) else 70.0

    # 2. Dynamic Location Score (35%)
    location_score = 0.0
    category_upper = track_category.upper()

    if not job_location or "remote" in job_location or "deutschland" in job_location or "homeoffice" in job_location:
        location_score = 100.0
    elif category_upper == "MINIJOB":
        # Minijob: Strict Local Zone (0-15km)
        if any(city in job_location for city in LOCAL_0_15KM):
            location_score = 100.0
    else:
        # Werkstudent / HiWi / Operational roles: Extended Zone (0-50km)
        if any(city in job_location for city in LOCAL_0_15KM + EXTENDED_15_50KM):
            location_score = 100.0

    # 3. Basic Skills / Language Score (20%)
    # Do not penalize if engineering skills are absent; evaluate basic operational overlap
    candidate_skills = knowledge.get("skills", {}).get("technical_skills", [])
    skill_result = calculate_skill_match(candidate_skills, job_skills)
    
    # Track A skill score floors at 75% unless job explicitly lists requirements that candidate lacks completely
    skill_score = max(skill_result["score"], 75.0) if job_skills else 100.0

    # 4. Preference Alignment Score (10%)
    preferred_roles = [normalize_text(r) for r in knowledge.get("preferences", {}).get("target_roles", [])]
    preference_score = 100.0 if any(r in job_type or r in full_text for r in preferred_roles) or not job_type else 80.0

    # Calculate Weighted Track A Score
    final_score = (
        schedule_score * 0.35 +
        location_score * 0.35 +
        skill_score * 0.20 +
        preference_score * 0.10
    )

    priority = "HIGH" if final_score >= 80 else ("MEDIUM" if final_score >= 60 else "LOW")

    return JobAnalysis(
        job_title=job_title,
        company=company_name,
        final_score=round(final_score, 2),
        matched_skills=skill_result["matched_skills"],
        missing_skills=skill_result["missing_skills"],
        skill_score=round(skill_score, 2),
        education_score=round(schedule_score, 2), # Schedule flexibility mapping
        location_score=round(location_score, 2),
        preference_score=round(preference_score, 2),
        recommended_experience=["logistics" if "MINIJOB" in category_upper or "OPERATIONAL" in category_upper else "management"],
        recommended_projects=[],
        priority=priority,
        track="TRACK_A",
        track_category=track_category
    )


def _score_track_b(knowledge: Dict[str, Any], job: Dict[str, Any], track: str, track_category: str) -> JobAnalysis:
    """
    Track B: Career & Research Focus (Master's Thesis, High-Skill Engineering Werkstudent, HiWi Research).
    Rubric:
      - Technical Skills (40%): Evaluates against engineering profile (Electromobility, Battery, DAQ, CAD).
      - Academic Relevance (25%): Coursework & degree matching.
      - Location (20%): Flexible nationwide policy (100% for remote/hybrid, Bavaria, or relocation).
      - Preferences (15%): Target contract type matching.
    """
    job_title = job.get("position", {}).get("title", "")
    company_name = job.get("company", {}).get("name", "")
    job_type = normalize_text(job.get("job_type", ""))

    # 1. Technical Skill Score (40%)
    candidate_skills = knowledge.get("skills", {}).get("technical_skills", [])
    job_skills = job.get("required_skills", [])
    skill_result = calculate_skill_match(candidate_skills, job_skills)
    skill_score = skill_result["score"]

    # 2. Academic Relevance Score (25%)
    education_score = 0.0
    candidate_education = [normalize_text(edu.get("field", "")) for edu in knowledge.get("education", {}).get("education", [])]
    requirements = job.get("education_requirements", [])

    if not requirements:
        education_score = 100.0
    else:
        for required in requirements:
            req_norm = normalize_text(required)
            for edu in candidate_education:
                if req_norm in edu or edu in req_norm or "electromobility" in req_norm or "mechanical" in req_norm or "ingenieur" in req_norm or "engineering" in req_norm:
                    education_score = 100.0
                    break

    # 3. Location Score (20%) - Flexible nationwide policy for Track B
    location_score = 100.0

    # 4. Preference Score (15%)
    preferred_roles = [normalize_text(r) for r in knowledge.get("preferences", {}).get("target_roles", [])]
    preference_score = 100.0 if any(r in job_type for r in preferred_roles) or not job_type else 80.0

    # Calculate Weighted Track B Score
    final_score = (
        skill_score * 0.40 +
        education_score * 0.25 +
        location_score * 0.20 +
        preference_score * 0.15
    )

    priority = "HIGH" if final_score >= 80 else ("MEDIUM" if final_score >= 60 else "LOW")

    return JobAnalysis(
        job_title=job_title,
        company=company_name,
        final_score=round(final_score, 2),
        matched_skills=skill_result["matched_skills"],
        missing_skills=skill_result["missing_skills"],
        skill_score=round(skill_score, 2),
        education_score=round(education_score, 2),
        location_score=round(location_score, 2),
        preference_score=round(preference_score, 2),
        recommended_experience=["engineering"],
        recommended_projects=["calibration_setup", "jobpilot_automation"],
        priority=priority,
        track="TRACK_B",
        track_category=track_category
    )