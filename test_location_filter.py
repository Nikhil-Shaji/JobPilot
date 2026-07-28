from normalization.location_filter import location_filter



jobs = [

{
"location":"Munich, Germany",
"description":"Battery Engineer"
},


{
"location":"Berlin",
"description":"Working Student Python"
},


{
"location":"Remote Europe",
"description":"Data Engineer"
},


{
"location":"California, USA",
"description":"Battery Engineer"
},


{
"location":"Bangalore, India",
"description":"Python Developer"
}

]



for job in jobs:

    print(
        job["location"],
        "=>",
        location_filter(job)
    )