def build_application_prompt(application_context):

    job = application_context["job"]

    analysis = application_context["analysis"]

    knowledge = application_context["knowledge"]


    prompt = []


    prompt.append(
        "You are an expert career assistant helping prepare a job application."
    )


    prompt.append("")


    prompt.append(
        "JOB INFORMATION"
    )

    prompt.append(
        f"Company: {job['company']}"
    )

    prompt.append(
        f"Position: {job['position']}"
    )


    prompt.append("")


    prompt.append(
        "MATCH ANALYSIS"
    )

    prompt.append(
        f"Match Score: {analysis['score']}%"
    )

    prompt.append(
        f"Priority: {analysis['priority']}"
    )


    prompt.append("")


    prompt.append(
        "CANDIDATE EXPERIENCE TO USE"
    )


    for item in knowledge:

        prompt.append(
            f"\n--- {item['module']} ---"
        )

        prompt.append(
            item["text"]
        )


    prompt.append("")


    prompt.append(
        """
TASK:

Create:
1. A tailored CV improvement plan
2. A professional cover letter
3. Key interview preparation points

Use only the provided candidate experience.
Do not invent skills or experience.
"""
    )


    return "\n".join(prompt)