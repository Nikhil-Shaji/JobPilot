import json
import os

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def load_experience_metadata():
    file_path = os.path.join(PROJECT_ROOT, "knowledge", "experience_metadata.json")
    if not os.path.exists(file_path):
        file_path = "knowledge/experience_metadata.json"
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)

def select_context(job: dict) -> dict:
    experiences = load_experience_metadata()

    # Extract title safely whether job['position'] is dict or string
    pos = job.get("position", {})
    if isinstance(pos, dict):
        title = pos.get("title", "")
    else:
        title = str(pos)
    if not title:
        title = str(job.get("title", ""))

    job_text_parts = [title, str(job.get("description", ""))]
    
    resp = job.get("responsibilities", [])
    if isinstance(resp, list):
        job_text_parts.extend([str(r) for r in resp])
    elif isinstance(resp, str):
        job_text_parts.append(resp)
        
    skills = job.get("required_skills", [])
    if isinstance(skills, list):
        job_text_parts.extend([str(s) for s in skills])
    elif isinstance(skills, str):
        job_text_parts.append(skills)

    job_text = " ".join(job_text_parts).lower()

    scores = {}
    for category, data in experiences.items():
        score = 0
        for keyword in data.get("keywords", []):
            if keyword.lower() in job_text:
                score += 2
        for tag in data.get("tags", []):
            if tag.lower() in job_text:
                score += 1
        scores[category] = score

    selected = [cat for cat, score in scores.items() if score >= 3]
    ignored = [cat for cat, score in scores.items() if score < 3]

    # Fallback: if no category met threshold, select top scoring or default to 'engineering'
    if not selected:
        sorted_cats = sorted(scores.keys(), key=lambda k: scores[k], reverse=True)
        top_cat = sorted_cats[0] if sorted_cats else "engineering"
        selected = [top_cat]
        if top_cat in ignored:
            ignored.remove(top_cat)

    sorted_scores = sorted(scores.values(), reverse=True)
    if len(sorted_scores) > 1 and sorted_scores[0] > 0:
        confidence = round(sorted_scores[0] / (sorted_scores[0] + sorted_scores[1]), 2)
    else:
        confidence = 0.5 if sorted_scores and sorted_scores[0] > 0 else 0.0

    return {
        "job": title,
        "scores": scores,
        "selected_context": selected,
        "ignored_context": ignored,
        "confidence": confidence
    }