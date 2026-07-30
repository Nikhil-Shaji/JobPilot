import sys
import os

# Ensure the root directory is in the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db.database import execute_query

def check():
    jobs = execute_query("SELECT * FROM job_versions", fetch_all=True)
    states = execute_query("SELECT * FROM pipeline_states", fetch_all=True)
    
    # Satisfy the strict type checker by ensuring these are lists
    if not isinstance(jobs, list): jobs = []
    if not isinstance(states, list): states = []
    
    print("===============================")
    print(f"Total Job Versions: {len(jobs)}")
    print(f"Total Pipeline States: {len(states)}")
    print("===============================")
    
    for s in states:
        print(f"Job Version {s['version_id']} is currently in state: {s['current_state']}")

if __name__ == "__main__":
    check()