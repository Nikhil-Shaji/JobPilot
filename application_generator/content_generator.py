def generate_content(application_context):

    content = {}

    job = application_context["job"]

    knowledge = application_context["knowledge"]


    content["opening"] = (
        f"I am applying for the position of "
        f"{job['position']} at {job['company']}."
    )


    content["experience_paragraph"] = (
        "My engineering background includes experience "
        "in measurement technology, sensor calibration, "
        "Python-based data analysis and experimental testing."
    )


    content["skills_paragraph"] = (
        "I have developed skills in Python, battery systems, "
        "data processing and engineering validation workflows."
    )


    content["motivation"] = (
        "The opportunity strongly matches my academic "
        "background and interest in advanced engineering systems."
    )


    return content