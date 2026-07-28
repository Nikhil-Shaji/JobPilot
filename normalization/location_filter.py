GERMANY_KEYWORDS = [

    "germany",
    "deutschland",
    "berlin",
    "munich",
    "münchen",
    "muenchen",
    "nuremberg",
    "nürnberg",
    "nuernberg",
    "erlangen",
    "ingolstadt",
    "augsburg",
    "regensburg",
    "stuttgart",
    "frankfurt",
    "hamburg",
    "dresden",
    "bavaria",
    "bayern"

]


EU_REMOTE_KEYWORDS = [

    "remote germany",
    "remote eu",
    "remote europe",
    "europe remote"

]


BAD_LOCATION_KEYWORDS = [

    "usa",
    "united states",
    "canada",
    "india",
    "china",
    "japan",
    "australia"

]



def location_filter(job):


    location = str(
        job.get("location", "")
    ).lower()


    description = str(
        job.get("description", "")
    ).lower()


    text = location + " " + description


    print("LOCATION CHECK:", repr(location))


    for keyword in BAD_LOCATION_KEYWORDS:

        if keyword in text:

            return False



    for keyword in GERMANY_KEYWORDS:

        if keyword in text:

            return True



    for keyword in EU_REMOTE_KEYWORDS:

        if keyword in text:

            return True



    return False