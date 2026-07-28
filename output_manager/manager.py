import os
import json
from datetime import datetime


def sanitize_name(name):

    return (
        name
        .replace(" ", "_")
        .replace("/", "_")
        .replace("\\", "_")
    )



def save_application(
        job,
        result,
        context,
        prompt,
        response
):

    company = sanitize_name(
        job["company"]["name"]
    )


    position = sanitize_name(
        job["position"]["title"]
    )


    folder = (
        f"output/applications/"
        f"{company}/{position}"
    )


    os.makedirs(
        folder,
        exist_ok=True
    )


    # Save AI response

    with open(
        f"{folder}/application_response.txt",
        "w",
        encoding="utf-8"
    ) as file:

        file.write(response)



    # Save prompt

    with open(
        f"{folder}/prompt.txt",
        "w",
        encoding="utf-8"
    ) as file:

        file.write(prompt)



    # Save metadata

    metadata = {

        "company":
            job["company"]["name"],

        "position":
            job["position"]["title"],

        "score":
            result.final_score,

        "priority":
            result.priority,

        "selected_experience":
            context["selected_context"],

        "recommended_projects":
            result.recommended_projects,

        "created":
            str(datetime.now())

    }


    with open(
        f"{folder}/metadata.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            metadata,
            file,
            indent=4
        )


    return folder