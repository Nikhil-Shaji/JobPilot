import os
import json
import shutil
from datetime import datetime



INCOMING_FOLDER = "jobs/incoming"
PROCESSED_FOLDER = "jobs/processed"



def get_pending_jobs():

    jobs = []


    if not os.path.exists(INCOMING_FOLDER):
        return jobs


    for filename in os.listdir(INCOMING_FOLDER):

        if filename.endswith(".json"):

            filepath = os.path.join(
                INCOMING_FOLDER,
                filename
            )

            with open(
                filepath,
                "r",
                encoding="utf-8"
            ) as file:

                job = json.load(file)


            jobs.append(
                {
                    "file": filename,
                    "data": job
                }
            )


    return jobs




def mark_processed(filename):

    os.makedirs(
        PROCESSED_FOLDER,
        exist_ok=True
    )


    source = os.path.join(
        INCOMING_FOLDER,
        filename
    )


    destination = os.path.join(
        PROCESSED_FOLDER,
        filename
    )


    shutil.move(
        source,
        destination
    )



def queue_status():

    jobs = get_pending_jobs()


    return {

        "pending_jobs":
            len(jobs),

        "timestamp":
            str(datetime.now())

    }
def load_next_job():

    jobs = get_pending_jobs()


    if not jobs:
        return None


    return jobs[0]