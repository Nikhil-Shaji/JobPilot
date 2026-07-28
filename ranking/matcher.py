from utils.text_normalizer import normalize_text


SKILL_SYNONYMS = {

    "battery": [
        "battery systems",
        "battery testing",
        "battery technology"
    ],

    "measurement": [
        "measurement technology",
        "sensor calibration",
        "metrology",
        "testing"
    ],

    "testing": [
        "test bench",
        "testing",
        "validation",
        "measurement"
    ],

    "python": [
        "python",
        "pandas",
        "numpy"
    ]

}



def expand_skill(skill):

    skill = normalize_text(skill)

    expanded = [skill]


    for key, values in SKILL_SYNONYMS.items():

        if skill == key:

            expanded.extend(values)


        if skill in values:

            expanded.append(key)


    return expanded





def calculate_skill_match(candidate_skills, job_skills):


    matched = []

    missing = []


    normalized_candidate_skills = []


    for skill in candidate_skills:

        normalized_candidate_skills.extend(
            expand_skill(skill)
        )



    for skill in job_skills:

        normalized_skill = normalize_text(
            skill
        )


        possible_matches = expand_skill(
            normalized_skill
        )


        found = False


        for possible in possible_matches:

            for candidate_skill in normalized_candidate_skills:

                if (
                    possible in candidate_skill
                    or
                    candidate_skill in possible
                ):

                    found = True
                    break


            if found:
                break



        if found:

            matched.append(skill)

        else:

            missing.append(skill)



    if len(job_skills) == 0:

        score = 0

    else:

        score = (

            len(matched)

            /

            len(job_skills)

        ) * 100



    return {

        "score": round(
            score,
            2
        ),

        "matched_skills": matched,

        "missing_skills": missing

    }