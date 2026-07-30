import sys
import os
import time
import logging
import sqlite3
from typing import Any

# Ensure project root is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db.database import init_db, execute_query
from core.state_machine import StateMachine, STATE_DISCOVERED, STATE_NORMALIZED, STATE_ELIGIBILITY
from collectors.collector_manager import CollectorManager
from pipeline.normalizer import Normalizer
from knowledge_loader import KnowledgeLoader
from ranking.scorer import calculate_final_score

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

def process_discovered_jobs():
    """Poll for raw jobs in DISCOVERED state and normalize them using Gemini."""
    try:
        normalizer = Normalizer()
    except ValueError as e:
        logging.error(e)
        return

    # Fetch jobs currently in DISCOVERED state
    jobs = StateMachine.get_jobs_in_state(STATE_DISCOVERED, limit=5)
    
    # Satisfy the linter by ensuring 'jobs' is a list
    if not isinstance(jobs, list) or not jobs:
        return
        
    for row in jobs:
        # Use 'Any' to tell Pylance to trust us without breaking the runtime logic
        job_row: Any = row
        version_id = str(job_row['version_id'])
        
        # Fetch the raw text
        job_data: Any = execute_query(
            "SELECT raw_description FROM job_versions WHERE version_id = ?", 
            (version_id,), 
            fetch_one=True
        )
        
        if job_data:
            desc = str(job_data['raw_description'])
            normalizer.normalize(version_id, desc)

def process_normalized_jobs():
    """Poll for normalized jobs and evaluate them against the user profile."""
    # Fetch jobs currently in NORMALIZED state
    jobs = StateMachine.get_jobs_in_state(STATE_NORMALIZED, limit=5)
    
    if not isinstance(jobs, list) or not jobs:
        return
        
    # Load the user's knowledge profile once
    try:
        loader = KnowledgeLoader()
        knowledge = loader.load_all()
    except Exception as e:
        logging.error(f"Failed to load knowledge profile: {e}")
        return

    for row in jobs:
        job_row: Any = row
        version_id = str(job_row['version_id'])
        json_path = str(job_row['normalized_json_path'])
        
        if not os.path.exists(json_path):
            logging.error(f"Normalized JSON file missing for {version_id}")
            StateMachine.flag_error(version_id, "RECOVERABLE", "JSON file missing.")
            continue
            
        try:
            import json
            with open(json_path, 'r', encoding='utf-8') as f:
                job_data = json.load(f)
                
            # Restructure the Gemini output slightly to match what ranking/scorer.py expects
            formatted_job = {
                "company": {"name": job_data.get("company", "")},
                "position": {"title": job_data.get("title", "")},
                "location": job_data.get("location", ""),
                "job_type": job_data.get("job_type", ""),
                "required_skills": job_data.get("required_skills", []),
                "education_requirements": job_data.get("education_requirements", [])
            }
                
            logging.info(f"Evaluating eligibility for {version_id}...")
            
            # Run the scoring engine
            analysis = calculate_final_score(knowledge, formatted_job)
            
            # Determine Eligibility
            # For example, if it's a LOW priority, maybe we fail it. If it's HIGH/MEDIUM, we pass it.
            status = "PASS" if analysis.priority in ["HIGH", "MEDIUM"] else "FAIL"
            
            # Update state to ELIGIBILITY
            StateMachine.transition_state(
                version_id, 
                STATE_ELIGIBILITY,
                context={
                    "eligibility_status": status,
                    "technical_score": analysis.final_score,
                    "confidence_tier": analysis.priority
                }
            )
            
            logging.info(f"Evaluated {version_id}: Score {analysis.final_score}% ({analysis.priority}) -> {status}")
            
        except Exception as e:
            logging.error(f"Eligibility evaluation failed for {version_id}: {e}")
            StateMachine.flag_error(version_id, "RECOVERABLE", str(e))

def main_loop():
    print("Starting JobPilot Daemon...")
    init_db()
    
    # Run the collector once on startup for testing
    manager = CollectorManager()
    manager.run_all()
    
    try:
        while True:
            # 1. Process State: DISCOVERED -> NORMALIZED
            process_discovered_jobs()
            
            # 2. Process State: NORMALIZED -> ELIGIBILITY
            process_normalized_jobs()
            
            logging.info("Cycle complete. Sleeping for 15 seconds (Press Ctrl+C to stop)...")
            time.sleep(15)
            
    except KeyboardInterrupt:
        print("\nDaemon shutting down gracefully.")

if __name__ == "__main__":
    main_loop()