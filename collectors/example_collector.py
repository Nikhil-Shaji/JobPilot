import json
import os


OUTPUT_FOLDER = "jobs/incoming"


class ExampleCollector:


    def collect(self):

        os.makedirs(
            OUTPUT_FOLDER,
            exist_ok=True
        )


        job = {

            "company":
            "Battery Test Company",

            "position":
            "Working Student Battery Engineer",

            "location":
            "Nuremberg Germany",

            "required_skills":
            [
                "battery",
                "python",
                "testing",
                "measurement"
            ],

            "job_type":
            "working_student"

        }


        filename = "battery_test_company.json"


        filepath = os.path.join(
            OUTPUT_FOLDER,
            filename
        )


        with open(
            filepath,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                job,
                file,
                indent=4
            )


        print(
            "Collected:",
            filename
        )