import os
import json
from datetime import datetime


TRACKER_FILE = "output/applications_tracker.json"





def load_tracker():


    if not os.path.exists(TRACKER_FILE):

        return []



    with open(
        TRACKER_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)





def save_tracker(applications):


    os.makedirs(
        "output",
        exist_ok=True
    )



    with open(
        TRACKER_FILE,
        "w",
        encoding="utf-8"
    ) as file:


        json.dump(
            applications,
            file,
            indent=4,
            ensure_ascii=False
        )





def application_exists(job):


    tracker = load_tracker()



    company = job["company"]

    position = job["title"]



    for entry in tracker:


        if (

            entry["company"] == company

            and

            entry["position"] == position

        ):

            return entry



    return None





def add_application(
    job,
    result
):


    applications = load_tracker()



    # -------------------------------------------------
    # Prevent Duplicate Applications
    # -------------------------------------------------

    existing = application_exists(
        job
    )


    if existing:


        print(
            "Application already exists in tracker"
        )


        existing["duplicate"] = True


        return existing





    # -------------------------------------------------
    # Application Folder
    # -------------------------------------------------

    folder = os.path.join(

        "output",

        "applications",

        job["company"].replace(
            " ",
            "_"
        )

    )





    # -------------------------------------------------
    # Create New Application Entry
    # -------------------------------------------------

    entry = {


        "company":

            job["company"],



        "position":

            job["title"],



        "score":

            result.final_score,



        "priority":

            result.priority,



        "status":

            "GENERATED",



        "created":

            str(
                datetime.now()
            ),



        "folder":

            folder,



        "cv":

            os.path.join(
                folder,
                "Nikhil_Shaji_CV.pdf"
            ),



        "cover_letter":

            os.path.join(
                folder,
                "Cover_Letter.pdf"
            ),



        "match_report":

            os.path.join(
                folder,
                "Match_Report.json"
            )

    }





    applications.append(
        entry
    )



    save_tracker(
        applications
    )



    entry["duplicate"] = False



    return entry