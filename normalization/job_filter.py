import re



POSITIVE_KEYWORDS = [

    "working student",
    "werkstudent",
    "intern",
    "internship",
    "student assistant",
    "thesis",
    "master thesis",
    "research assistant",

    "junior",
    "engineer",
    "engineering",
    "battery",
    "testing",
    "test",
    "measurement",
    "sensor",
    "embedded",
    "automotive",
    "energy",
    "data",
    "python",
    "simulation"

]



NEGATIVE_KEYWORDS = [

    "sales",
    "marketing",
    "finance",
    "account",
    "director",
    "manager",
    "recruiter",
    "human resources",
    "hr",
    "legal",
    "customer success"

]



SENIORITY_KEYWORDS = [

    "senior",
    "sr.",
    "lead",
    "principal",
    "staff",
    "head of",
    "director",
    "architect",
    "manager"

]



def filter_job(job):


    title = job.get(
        "title",
        ""
    ).lower()


    description = job.get(
        "description",
        ""
    ).lower()


    text = title + " " + description



    # ----------------------------
    # Remove senior positions
    # ----------------------------

    for keyword in SENIORITY_KEYWORDS:

        if keyword in title:

            return False



    # ----------------------------
    # Remove unrelated jobs
    # ----------------------------

    for keyword in NEGATIVE_KEYWORDS:

        if keyword in text:

            return False



    # ----------------------------
    # Keep relevant jobs
    # ----------------------------

    for keyword in POSITIVE_KEYWORDS:

        if keyword in text:

            return True



    return False