def build_application_data(
        job,
        analysis,
        context_data
):

    data = {

        "name":
            "Nikhil Bindu Shaji",


        "company":
            job["company"],


        "position":
            job["title"],


        "email":
            "your_email@example.com",


        "skills":
            ", ".join(
                analysis.matched_skills
            ),


        "experience":
            "\n".join(

                [
                    item["text"]

                    for item in
                    context_data["content"]

                ]

            ),


        "experience_paragraph":
            "\n".join(

                [
                    item["text"]

                    for item in
                    context_data["content"]

                ]

            ),


        "skills_paragraph":
            ", ".join(
                analysis.matched_skills
            ),


        "motivation":
            (
                f"I am highly interested in the "
                f"{job['title']} position "
                f"at {job['company']}."
            )


    }


    return data