from normalization.job_filter import filter_job



jobs = [

{
"title":"Working Student Battery Engineer",
"description":"Battery testing Python measurement"
},


{
"title":"Senior Battery Engineer",
"description":"Battery development"
},


{
"title":"Lead Embedded Engineer",
"description":"Embedded systems"
},


{
"title":"Sales Engineer",
"description":"Customer management"
},


{
"title":"Master Thesis Battery Testing",
"description":"Battery measurement and analysis"
}

]



for job in jobs:

    print(
        job["title"],
        "=>",
        filter_job(job)
    )