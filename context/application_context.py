import json
import os


def create_application_context(
    job,
    analysis,
    context_data
):

    application_context = {

        "job": {

            "company": job["company"]["name"],

            "position": job["position"]["title"]

        },


        "analysis": {

            "score": analysis.final_score,

            "priority": analysis.priority

        },


        "recommended_experience":

            analysis.recommended_experience,


        "recommended_projects":

            analysis.recommended_projects,


        "knowledge": {

            "experience_modules":
                context_data.get(
                    "experiences",
                    []
                ),


            "selected_content":
                context_data.get(
                    "content",
                    ""
                )

        }

    }



    os.makedirs(

        "output",

        exist_ok=True

    )



    with open(

        "output/application_context.json",

        "w",

        encoding="utf-8"

    ) as file:


        json.dump(

            application_context,

            file,

            indent=4,

            ensure_ascii=False

        )



    return application_context