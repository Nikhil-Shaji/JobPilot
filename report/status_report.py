import json
import os
from datetime import datetime



def generate_status_report():

    tracker_file = (
        "output/applications_tracker.json"
    )


    if not os.path.exists(tracker_file):

        return None



    with open(
        tracker_file,
        "r",
        encoding="utf-8"
    ) as file:

        applications = json.load(file)



    report = {

        "generated":

            str(datetime.now()),


        "total_applications":

            len(applications),


        "high_priority":

            len(
                [
                    app for app in applications
                    if app["priority"] == "HIGH"
                ]
            ),


        "medium_priority":

            len(
                [
                    app for app in applications
                    if app["priority"] == "MEDIUM"
                ]
            ),


        "low_priority":

            len(
                [
                    app for app in applications
                    if app["priority"] == "LOW"
                ]
            )

    }



    with open(

        "output/status_report.json",

        "w",

        encoding="utf-8"

    ) as file:

        json.dump(

            report,

            file,

            indent=4

        )



    return report