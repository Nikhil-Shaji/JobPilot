from normalization.location_filter import location_filter


jobs = [

    {
        "location":"Munich, Germany",
        "description":"Working student role"
    },

    {
        "location":"Madrid, Spain",
        "description":"Internship"
    },

    {
        "location":"Erlangen, Germany",
        "description":"Battery testing"
    }

]


for job in jobs:

    print(
        job["location"],
        location_filter(job)
    )