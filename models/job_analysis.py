from dataclasses import dataclass, field
from typing import List


@dataclass
class JobAnalysis:
    job_title: str
    company: str

    final_score: float

    matched_skills: List[str]
    missing_skills: List[str]

    skill_score: float
    education_score: float
    location_score: float
    preference_score: float

    recommended_experience: List[str]
    recommended_projects: List[str]

    priority: str
    track: str = "TRACK_B"
    track_category: str = "UNKNOWN"