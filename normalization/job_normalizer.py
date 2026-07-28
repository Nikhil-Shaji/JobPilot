import re


SKILL_DATABASE = {

    "python": "Python",
    "matlab": "MATLAB",
    "sql": "SQL",
    "excel": "Excel",
    "power bi": "Power BI",
    "tableau": "Tableau",

    "data analysis": "Data Analysis",
    "data analytics": "Data Analytics",

    "machine learning": "Machine Learning",
    "artificial intelligence": "AI",
    "ai": "AI",

    "battery": "Battery Systems",
    "measurement": "Measurement Technology"

}


EDUCATION_KEYWORDS = {

    "master": "Master",
    "bachelor": "Bachelor",
    "engineering": "Engineering",
    "computer science": "Computer Science",
    "data science": "Data Science"

}


LANGUAGE_KEYWORDS = {

    "german": "German",
    "deutsch": "German",
    "english": "English"

}





def extract_text(value):
    """
    Convert nested job fields into usable strings.
    """

    if isinstance(value, dict):

        return " ".join(
            str(v)
            for v in value.values()
            if v
        )


    if isinstance(value, list):

        return " ".join(
            str(v)
            for v in value
        )


    return str(value) if value else ""





def extract_skills(text):

    text = text.lower()

    skills = []


    for keyword, name in SKILL_DATABASE.items():

        if keyword in text:

            skills.append(
                name
            )


    return list(
        set(skills)
    )





def extract_education(text):

    text = text.lower()

    education = []


    for keyword, name in EDUCATION_KEYWORDS.items():

        if keyword in text:

            education.append(
                name
            )


    return list(
        set(education)
    )





def extract_languages(text):

    text = text.lower()

    languages = []


    for keyword, name in LANGUAGE_KEYWORDS.items():

        if keyword in text:

            languages.append(
                name
            )


    return list(
        set(languages)
    )





def detect_student_role(title):

    title = title.lower()


    keywords = [

        "intern",
        "internship",
        "working student",
        "werkstudent",
        "student assistant",
        "thesis"

    ]


    return any(

        keyword in title

        for keyword in keywords

    )





def normalize_job(job):


    # -----------------------------------------
    # Robust text extraction
    # -----------------------------------------

    position_text = extract_text(
        job.get("position")
    )


    description_text = extract_text(
        job.get("description")
    )


    company_text = extract_text(
        job.get("company")
    )


    location_text = extract_text(
        job.get("location")
    )



    combined_text = " ".join([

        position_text,

        description_text,

        company_text,

        location_text

    ])





    normalized = {


        "id":

            job.get(
                "id"
            ),




        "company":

            {

                "name":

                    company_text

            },





        "position":

            {

                "title":

                    position_text

            },





        "location":

            location_text,





        "education_requirements":

            extract_education(
                combined_text
            ),





        "job_type":

            position_text,





        "description":

            description_text,





        "url":

            job.get(
                "url"
            ),





        "required_skills":

            extract_skills(
                combined_text
            ),





        "education":

            extract_education(
                combined_text
            ),





        "languages":

            extract_languages(
                combined_text
            ),





        "student_role":

            detect_student_role(
                position_text
            )

    }



    return normalized