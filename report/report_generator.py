def generate_report(job, analysis):

    report = []

    report.append("=" * 50)
    report.append("JobPilot Analysis Report")
    report.append("=" * 50)

    # Job information

    report.append("")

    report.append(
        f"Company: {job['company']['name']}"
    )

    report.append(
        f"Position: {job['position']['title']}"
    )

    report.append("")
    report.append("-" * 50)

    # Score

    report.append(
        f"Overall Match Score: {analysis.final_score}%"
    )

    # Skills

    report.append("")
    report.append("Technical Skills")
    report.append("-" * 20)

    matched = analysis.matched_skills

    missing = analysis.missing_skills

    for skill in matched:
        report.append(
            f"✓ {skill}"
        )

    report.append("")

    if missing:

        report.append("Missing Skills")

        for skill in missing:
            report.append(
                f"• {skill}"
            )

    else:

        report.append(
            "No major missing skills"
        )

    # Other scores

    report.append("")
    report.append("Profile Alignment")
    report.append("-" * 20)

    report.append(
        f"Education Match: {analysis.education_score}%"
    )

    report.append(
        f"Location Match: {analysis.location_score}%"
    )

    report.append(
        f"Preference Match: {analysis.preference_score}%"
    )

    # Priority

    report.append("")
    report.append("Decision")
    report.append("-" * 20)

    score = analysis.final_score

    if score >= 85:

        priority = "HIGH PRIORITY"

    elif score >= 70:

        priority = "MEDIUM PRIORITY"

    else:

        priority = "LOW PRIORITY"

    report.append(priority)

    report.append("")
    report.append("=" * 50)

    return "\n".join(report)