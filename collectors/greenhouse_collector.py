import os
import json
import requests
from datetime import datetime


from utils.file_utils import clean_filename
from utils.text_utils import clean_html



OUTPUT_FOLDER = (
    "jobs/incoming"
)





def load_companies():


    base_dir = os.path.dirname(
        os.path.dirname(
            os.path.abspath(__file__)
        )
    )


    config_path = os.path.join(
        base_dir,
        "config",
        "greenhouse_companies.json"
    )


    with open(
        config_path,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)





def save_job(job):

    os.makedirs(
        OUTPUT_FOLDER,
        exist_ok=True
    )


    filename = clean_filename(

        f"{job['company']}_{job['position']}_{job['id']}"

    ) + ".json"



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
            indent=4,
            ensure_ascii=False
        )



    print(
        "Saved:",
        filepath
    )





def get_job_description(token, job_id):


    url = (

        "https://boards-api.greenhouse.io/v1/boards/"

        +

        token

        +

        "/jobs/"

        +

        str(job_id)

    )


    try:


        response = requests.get(
            url,
            timeout=15
        )



        if response.status_code != 200:

            return ""



        data = response.json()



        return data.get(
            "content",
            ""
        )



    except Exception as error:


        print(
            "Description error:",
            error
        )


        return ""







def collect_greenhouse_jobs():


    companies = load_companies()


    jobs = []


    total_jobs = 0



    allowed_keywords = [

        "working student",

        "werkstudent",

        "intern",

        "internship",

        "thesis",

        "master thesis",

        "student assistant",

        "research assistant"

    ]



    for company in companies:


        name = company.get(
            "name"
        )


        token = company.get(
            "board_token"
        )



        if not name or not token:


            print(
                "Invalid company entry:",
                company
            )


            continue





        url = (

            "https://boards-api.greenhouse.io/v1/boards/"

            +

            token

            +

            "/jobs"

        )



        try:


            response = requests.get(
                url,
                timeout=15
            )



            if response.status_code != 200:


                print(
                    "Failed:",
                    name
                )


                continue





            data = response.json()



            for item in data.get(
                "jobs",
                []
            ):


                title = item.get(
                    "title",
                    ""
                )



                title_lower = title.lower()



                if not any(

                    keyword in title_lower

                    for keyword in allowed_keywords

                ):

                    continue





                job_id = item.get(
                    "id",
                    ""
                )



                job = {


                    "id":

                        job_id,



                    "company":

                        name,



                    "position":

                        title,



                    "location":

                        item.get(
                            "location",
                            {}
                        ).get(
                            "name",
                            ""
                        ),



                    "description":

                        clean_html(
                            get_job_description(
                                token,
                                item.get("id")
                            )
                        ),



                    "skills":

                        [],



                    "url":

                        item.get(
                            "absolute_url",
                            ""
                        ),



                    "source":

                        "greenhouse",



                    "collected_date":

                        str(
                            datetime.now()
                        )

                }




                save_job(
                    job
                )


                jobs.append(
                    job
                )


                total_jobs += 1





        except Exception as error:


            print(
                "Collector error:",
                error
            )





    print(
        "Total jobs collected:",
        total_jobs
    )



    return jobs