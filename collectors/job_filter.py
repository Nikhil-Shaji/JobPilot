ALLOWED_KEYWORDS = [
    "engineer",
    "engineering",
    "working student",
    "intern",
    "master thesis",
    "research",
    "battery",
    "testing",
    "python",
    "simulation",
    "embedded",
    "automotive",
    "mechanical",
    "data"
]


BLOCKED_KEYWORDS = [
    "sales",
    "marketing",
    "hr",
    "human resources",
    "legal",
    "finance",
    "account executive",
    "recruiter"
]


def is_relevant_job(title):

    title = title.lower()

    for word in BLOCKED_KEYWORDS:
        if word in title:
            return False

    for word in ALLOWED_KEYWORDS:
        if word in title:
            return True

    return False