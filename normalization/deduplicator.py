import os
import json
import shutil

def clean_jobs(
    input_folder="jobs/incoming",
    output_folder="jobs/clean"
):
    os.makedirs(output_folder, exist_ok=True)
    seen = set()
    cleaned = 0
    skipped = 0

    for filename in os.listdir(input_folder):
        if not filename.endswith(".json"):
            continue

        filepath = os.path.join(input_folder, filename)

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                job = json.load(f)

            # 1. Primary deduplication fingerprint via unique ID
            job_id = job.get("id")
            
            if job_id:
                key = str(job_id).strip()
            else:
                # 2. Fallback fingerprint for legacy files missing an ID
                title = (job.get("title") or job.get("name") or job.get("position") or "").strip()
                company = (job.get("company") or "").strip()
                location = (job.get("location") or "").strip()
                
                # Ignore records that are fundamentally incomplete
                if not title:
                    skipped += 1
                    continue
                
                key = (company.lower() + title.lower() + location.lower())

            if key in seen:
                skipped += 1
                continue

            seen.add(key)
            
            output_path = os.path.join(output_folder, filename)
            shutil.copy2(filepath, output_path)
            cleaned += 1

        except Exception as e:
            print(f"Cleanup failed {filename}: {e}")

    print("\nCleanup completed")
    print("-------------------")
    print(f"Unique jobs: {cleaned}")
    print(f"Duplicates skipped: {skipped}")

    return cleaned