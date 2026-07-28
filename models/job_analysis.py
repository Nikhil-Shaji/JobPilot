from dataclasses import dataclass


@dataclass
class JobAnalysis:

    job_title: str
    company: str

    final_score: float

    matched_skills: list
    missing_skills: list

    skill_score: float
    education_score: float
    location_score: float
    preference_score: float

    recommended_experience: list
    recommended_projects: list

    priority: str