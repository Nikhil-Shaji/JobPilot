import os
import json
import shutil



def safe_copy(
        source,
        destination_folder
):

    destination = os.path.join(

        destination_folder,

        os.path.basename(source)

    )


    if os.path.abspath(source) == os.path.abspath(destination):

        print(
            f"Skipping copy, already exists: {destination}"
        )

        return destination



    shutil.copy(

        source,

        destination_folder

    )


    return destination





def create_application_package(
        folder,
        job,
        analysis,
        cv_pdf,
        cover_pdf
):


    os.makedirs(

        folder,

        exist_ok=True

    )



    # -------------------------------------------------
    # Copy Generated Documents
    # -------------------------------------------------

    safe_copy(

        cv_pdf,

        folder

    )


    safe_copy(

        cover_pdf,

        folder

    )



    # -------------------------------------------------
    # Save Job Information
    # -------------------------------------------------

    with open(

        os.path.join(

            folder,

            "Job.json"

        ),

        "w",

        encoding="utf-8"

    ) as file:


        json.dump(

            job,

            file,

            indent=4,

            ensure_ascii=False

        )



    # -------------------------------------------------
    # Save Match Analysis Report
    # -------------------------------------------------

    report = {


        "score":

            analysis.final_score,


        "priority":

            analysis.priority,


        "matched_skills":

            analysis.matched_skills,


        "missing_skills":

            analysis.missing_skills

    }



    with open(

        os.path.join(

            folder,

            "Match_Report.json"

        ),

        "w",

        encoding="utf-8"

    ) as file:


        json.dump(

            report,

            file,

            indent=4,

            ensure_ascii=False

        )



    print(

        "Application package saved:"

    )

    print(

        folder

    )



    return folder