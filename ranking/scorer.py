from ranking.matcher import calculate_skill_match
from models.job_analysis import JobAnalysis
from utils.text_normalizer import normalize_text


def calculate_final_score(knowledge, job):

    # =========================
    # 1. Skill Score (40%)
    # =========================

    candidate_skills = (
        knowledge
        .get("skills", {})
        .get("technical_skills", [])
    )

    job_skills = job.get(
        "required_skills",
        []
    )

    print("\nDEBUG SKILLS")
    print("Candidate skills:")
    print(candidate_skills)

    print("Job skills:")
    print(job_skills)

    skill_result = calculate_skill_match(
        candidate_skills,
        job_skills
    )

    skill_score = skill_result["score"]

    # =========================
    # 2. Education Score (25%)
    # =========================

    education_score = 0

    candidate_education = []

    education_data = (
        knowledge
        .get("education", {})
        .get("education", [])
    )

    for edu in education_data:

        candidate_education.append(
            normalize_text(
                edu.get("field", "")
            )
        )

    requirements = job.get(
        "education_requirements",
        []
    )

    if not requirements:

        education_score = 100

    else:

        for required in requirements:

            required = normalize_text(
                required
            )

            for edu in candidate_education:

                if required in edu:

                    education_score = 100
                    break

    # =========================
    # 3. Location Score (20%)
    # =========================

    job_location = normalize_text(
        job.get(
            "location",
            ""
        )
    )

    preferred_locations = [

        normalize_text(location)

        for location in
        knowledge
        .get("preferences", {})
        .get("location_preferences", [])

    ]

    # If no preferred locations are configured,
    # treat every location as acceptable.
    location_score = 100 if not preferred_locations else 0

    for location in preferred_locations:

        if location in job_location:

            location_score = 100
            break

    # =========================
    # 4. Preference Score (15%)
    # =========================

    preference_score = 0

    job_type = normalize_text(
        job.get(
            "job_type",
            ""
        )
    )

    preferred_roles = [

        normalize_text(role)

        for role in
        knowledge
        .get("preferences", {})
        .get("target_roles", [])

    ]

    for role in preferred_roles:

        if role in job_type:

            preference_score = 100
            break

    # =========================
    # Final Score
    # =========================

    final_score = (

        skill_score * 0.40

        +

        education_score * 0.25

        +

        location_score * 0.20

        +

        preference_score * 0.15

    )

    # =========================
    # Priority
    # =========================

    if final_score >= 80:

        priority = "HIGH"

    elif final_score >= 60:

        priority = "MEDIUM"

    else:

        priority = "LOW"

    # =========================
    # Context Selection
    # =========================

    recommended_experience = []

    recommended_projects = []

    matched_skills = [

        normalize_text(skill)

        for skill in
        skill_result["matched_skills"]

    ]

    if "python" in matched_skills:

        recommended_experience.append(
            "engineering"
        )

    if "measurement technology" in matched_skills:

        recommended_projects.append(
            "calibration_setup"
        )

    if "battery systems" in matched_skills:

        recommended_projects.append(
            "battery_testing"
        )

    # =========================
    # Return
    # =========================

    return JobAnalysis(

        job_title=job.get(
            "position",
            {}
        ).get(
            "title",
            ""
        ),

        company=job.get(
            "company",
            {}
        ).get(
            "name",
            ""
        ),

        final_score=round(
            final_score,
            2
        ),

        matched_skills=
            skill_result["matched_skills"],

        missing_skills=
            skill_result["missing_skills"],

        skill_score=skill_score,

        education_score=education_score,

        location_score=location_score,

        preference_score=preference_score,

        recommended_experience=
            recommended_experience,

        recommended_projects=
            recommended_projects,

        priority=priority

    )