import os


def validate_file(path):

    if not os.path.exists(path):
        return False

    if os.path.getsize(path) < 1000:
        return False

    return True



def validate_application_package(folder):

    report = {

        "cv": False,
        "cover_letter": False,
        "job_json": False,
        "match_report": False,
        "ready": False

    }


    files = os.listdir(folder)


    for file in files:

        if file.endswith(
            "CV.pdf"
        ):
            report["cv"] = validate_file(
                os.path.join(folder, file)
            )


        if file.endswith(
            "Cover_Letter.pdf"
        ):
            report["cover_letter"] = validate_file(
                os.path.join(folder, file)
            )


        if file == "Job.json":

            report["job_json"] = True


        if file == "Match_Report.json":

            report["match_report"] = True



    report["ready"] = all(

        [

            report["cv"],

            report["cover_letter"],

            report["job_json"],

            report["match_report"]

        ]

    )


    return report