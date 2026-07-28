import json


def load_experience_metadata():

    with open(
        "knowledge/experience_metadata.json",
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)



def select_context(job):
    print("NEW CONTEXT SELECTOR RUNNING")

    experiences = load_experience_metadata()


    # Combine all job information

    job_text_parts = []


    job_text_parts.append(
        job["position"]["title"]
    )


    job_text_parts.append(
        job.get("description", "")
    )


    job_text_parts.extend(
        job.get("responsibilities", [])
    )


    job_text_parts.extend(
        job.get("required_skills", [])
    )


    job_text = " ".join(
        job_text_parts
    ).lower()



    scores = {}


    for category, data in experiences.items():

        score = 0


        for keyword in data["keywords"]:

            if keyword.lower() in job_text:

                score += 2


        for tag in data["tags"]:

            if tag.lower() in job_text:

                score += 1


        scores[category] = score



    # Select best matches

    selected = []

    ignored = []


    for category, score in scores.items():

        if score >= 3:

            selected.append(category)

        else:

            ignored.append(category)



    # Confidence calculation

    sorted_scores = sorted(
        scores.values(),
        reverse=True
    )


    if len(sorted_scores) > 1 and sorted_scores[0] > 0:

        confidence = round(
            sorted_scores[0] /
            (sorted_scores[0] + sorted_scores[1]),
            2
        )

    else:

        confidence = 0



    return {

        "job":
        job["position"]["title"],


        "scores":
        scores,


        "selected_context":
        selected,


        "ignored_context":
        ignored,


        "confidence":
        confidence

    }