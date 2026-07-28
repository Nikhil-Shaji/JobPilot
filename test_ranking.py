from knowledge_loader import KnowledgeLoader
from normalization.job_normalizer import normalize_job
from ranking.scorer import calculate_final_score


test_job = {

    "id": 123,

    "company": {
        "name": "Celonis"
    },

    "position": {
        "title": "Working Student Battery Testing Engineer"
    },

    "location": "Munich Germany",

    "description": """
    Looking for Master Engineering student.

    Required skills:
    Python,
    MATLAB,
    Data Analysis,
    Battery Systems.

    German language preferred.
    """

}


loader = KnowledgeLoader()

knowledge = loader.load_all()


normalized_job = normalize_job(
    test_job
)


print("\nNORMALIZED JOB")
print(normalized_job)



result = calculate_final_score(
    knowledge,
    normalized_job
)


print("\n====================")
print("FINAL SCORE")
print("====================")


print(
    result
)