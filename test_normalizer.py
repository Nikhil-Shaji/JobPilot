from normalization.job_normalizer import normalize_job


job = {

    "id":123,

    "company":"Celonis",

    "position":
    "Working Student Battery Testing Engineer",

    "location":
    "Munich Germany",

    "description":
    """
    Looking for Master Engineering student.
    Required skills:
    Python, MATLAB, Data Analysis,
    Battery Systems.
    German language preferred.
    """

}


result = normalize_job(job)


print(result)