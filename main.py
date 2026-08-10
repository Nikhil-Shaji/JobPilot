import sys
import os
import time
import logging
import sqlite3
import json
from typing import Any

# Ensure project root is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db.database import init_db, execute_query
from core.state_machine import (
    StateMachine, 
    STATE_DISCOVERED, 
    STATE_NORMALIZED, 
    STATE_ELIGIBILITY,
    STATE_QUEUED_FOR_GEN,
    STATE_GENERATING,
    STATE_VALIDATING,
    STATE_COMPILE_READY,
    STATE_APPLICATION_READY,
    STATE_READY_FOR_REVIEW,
    STATE_SUBMITTED
)
from collectors.collector_manager import CollectorManager
from pipeline.normalizer import Normalizer
from knowledge_loader import KnowledgeLoader
from ranking.scorer import calculate_final_score
from context.selector import select_context
from context.builder import build_context
from application_generator.content_generator import AIContentGenerator
from application_generator.cover_letter_generator import generate_cover_letter
from application_generator.cv_generator import generate_cv
from application_generator.latex_renderer import compile_latex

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
            time.sleep(4)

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
            with open(json_path, 'r', encoding='utf-8') as f:
                job_data = json.load(f)
                
            track = str(dict(job_row).get('track', 'TRACK_B'))
            track_category = str(dict(job_row).get('track_category', 'UNKNOWN'))

            # Restructure the Gemini output slightly to match what ranking/scorer.py expects
            formatted_job = {
                "company": {"name": job_data.get("company", "")},
                "position": {"title": job_data.get("title", "")},
                "location": job_data.get("location", ""),
                "job_type": job_data.get("job_type", ""),
                "required_skills": job_data.get("required_skills", []),
                "education_requirements": job_data.get("education_requirements", []),
                "is_student_role": job_data.get("is_student_role", True),
                "track": job_data.get("track", track),
                "track_category": job_data.get("track_category", track_category)
            }
                
            logging.info(f"Evaluating eligibility for {version_id}...")
            
            # Run the scoring engine
            analysis = calculate_final_score(knowledge, formatted_job)
            
            # Determine Eligibility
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
            
            # If job passed eligibility, queue it for Phase 5 AI Generation
            if status == "PASS":
                StateMachine.transition_state(version_id, STATE_QUEUED_FOR_GEN)
                logging.info(f"Queued {version_id} for AI generation (STATE_QUEUED_FOR_GEN)")

        except Exception as e:
            logging.error(f"Eligibility evaluation failed for {version_id}: {e}")
            StateMachine.flag_error(version_id, "RECOVERABLE", str(e))

def process_queued_for_gen_jobs():
    """Poll for jobs in QUEUED_FOR_GEN state, select context, and generate AI document content."""
    jobs = StateMachine.get_jobs_in_state(STATE_QUEUED_FOR_GEN, limit=5)
    
    if not isinstance(jobs, list) or not jobs:
        return
        
    try:
        loader = KnowledgeLoader()
        knowledge = loader.load_all()
        generator = AIContentGenerator()
    except Exception as e:
        logging.error(f"Failed to initialize content generator: {e}")
        return

    for row in jobs:
        job_row: Any = row
        version_id = str(job_row['version_id'])
        json_path = str(job_row['normalized_json_path'])
        
        if not os.path.exists(json_path):
            logging.error(f"Normalized JSON missing for {version_id}")
            StateMachine.flag_error(version_id, "RECOVERABLE", "Normalized JSON missing.")
            continue
            
        try:
            # 1. Transition state: QUEUED_FOR_GEN -> GENERATING
            StateMachine.transition_state(version_id, STATE_GENERATING)
            
            with open(json_path, 'r', encoding='utf-8') as f:
                job_data = json.load(f)
            
            # Enrich job_data with DB track metadata if not present
            job_data["track"] = job_data.get("track", str(dict(job_row).get("track", "TRACK_B")))
            job_data["track_category"] = job_data.get("track_category", str(dict(job_row).get("track_category", "UNKNOWN")))
                
            # 2. Select experience context
            selection_result = select_context(job_data)
            context_data = build_context(selection_result["selected_context"])
            
            PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
            context_dir = os.path.join(PROJECT_ROOT, "db", "artifacts", "context")
            os.makedirs(context_dir, exist_ok=True)
            context_artifact_path = os.path.join(context_dir, f"{version_id}.json")
            with open(context_artifact_path, "w", encoding="utf-8") as f:
                json.dump({
                    "selection": selection_result,
                    "built_context": context_data
                }, f, indent=4, ensure_ascii=False)
                
            # 3. Conduct Deep RAG Research (Phase D+)
            from research.company_rag import CompanyRAG
            company_name = str(job_data.get("company", ""))
            source_url = str(dict(job_row).get("source_url", ""))
            company_research = CompanyRAG().fetch_company_context(company_name, source_url)

            # 4. Generate AI Application Content using Gemini with Deep RAG Context
            generated_content = generator.generate(
                version_id=version_id,
                job_data=job_data,
                candidate_knowledge=knowledge,
                selected_context_data=context_data,
                company_research=company_research
            )
            
            if not generated_content:
                StateMachine.flag_error(version_id, "RECOVERABLE", "AI content generator returned empty output.")
                continue
                
            # 4. Transition state: GENERATING -> VALIDATING -> COMPILE_READY
            StateMachine.transition_state(version_id, STATE_VALIDATING)
            
            required_keys = ["opening", "experience_paragraph", "skills_paragraph", "motivation"]
            if all(k in generated_content for k in required_keys):
                StateMachine.transition_state(
                    version_id,
                    STATE_COMPILE_READY,
                    context={"context_json_path": context_artifact_path}
                )
                logging.info(f"Phase 5 Complete for {version_id}: State transitioned to COMPILE_READY.")
                time.sleep(5)
            else:
                StateMachine.flag_error(version_id, "RECOVERABLE", f"Generated content missing required fields.")
                
        except Exception as e:
            logging.error(f"Content generation failed for {version_id}: {e}")
            StateMachine.flag_error(version_id, "RECOVERABLE", str(e))

def process_compile_ready_jobs():
    """Poll for jobs in COMPILE_READY state, format LaTeX documents, compile PDFs, and update state to APPLICATION_READY."""
    jobs = StateMachine.get_jobs_in_state(STATE_COMPILE_READY, limit=5)
    
    if not isinstance(jobs, list) or not jobs:
        return
        
    try:
        loader = KnowledgeLoader()
        knowledge = loader.load_all()
    except Exception as e:
        logging.error(f"Failed to load knowledge profile for compilation: {e}")
        return

    for row in jobs:
        row_dict = dict(row)
        version_id = str(row_dict['version_id'])
        normalized_path = str(row_dict.get('normalized_json_path', ''))
        
        PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
        generated_json_path = os.path.join(PROJECT_ROOT, "db", "artifacts", "generated", f"{version_id}.json")
        
        if not os.path.exists(generated_json_path):
            logging.error(f"Generated JSON missing for {version_id}: {generated_json_path}")
            StateMachine.flag_error(version_id, "RECOVERABLE", "Generated JSON missing.")
            continue
            
        try:
            with open(generated_json_path, 'r', encoding='utf-8') as f:
                gen_content = json.load(f)
                
            company_name = str(row_dict.get('company', 'Company'))
            job_title = str(row_dict.get('raw_title', 'Engineering Position'))
            if os.path.exists(normalized_path):
                with open(normalized_path, 'r', encoding='utf-8') as nf:
                    norm_data = json.load(nf)
                    extracted_company = norm_data.get('company', '')
                    if extracted_company and extracted_company != "Unknown":
                        company_name = extracted_company
                    extracted_title = norm_data.get('title', '')
                    if extracted_title and extracted_title != "Unknown":
                        job_title = extracted_title

            output_folder = os.path.join(PROJECT_ROOT, "output", "applications", company_name.replace(" ", "_"))

            from datetime import datetime
            cover_letter_data = {
                "name": knowledge.get("profile", {}).get("name", "Nikhil Bindu Shaji"),
                "email": knowledge.get("profile", {}).get("email", "nikhil.shaji@example.com"),
                "date": datetime.now().strftime("%B %d, %Y"),
                "company": company_name,
                "position": job_title,
                "opening": gen_content.get("opening", ""),
                "experience_paragraph": gen_content.get("experience_paragraph", ""),
                "skills_paragraph": gen_content.get("skills_paragraph", ""),
                "motivation": gen_content.get("motivation", "")
            }

            edu_items = []
            for e in knowledge.get("education", {}).get("education", []):
                deg = e.get('degree', '')
                field = e.get('field', '')
                inst = e.get('institution', '')
                edu_items.append(f"{deg} in {field} -- {inst}" if deg and field else f"{inst}")

            skills_items = []
            for cat, items in knowledge.get("skills", {}).items():
                if isinstance(items, list):
                    item_strs = []
                    for it in items:
                        if isinstance(it, dict):
                            item_strs.append(f"{it.get('language', '')} ({it.get('level', '')})".strip())
                        else:
                            item_strs.append(str(it))
                    skills_items.append(f"{cat.replace('_', ' ').title()}: {', '.join(item_strs)}")

            cv_data = {
                "name": knowledge.get("profile", {}).get("name", "Nikhil Bindu Shaji"),
                "email": knowledge.get("profile", {}).get("email", "nikhil.shaji@example.com"),
                "company": company_name,
                "profile_summary": knowledge.get("profile", {}).get("summary", ""),
                "education_items": edu_items,
                "skills_items": skills_items,
                "cv_bullet_points": gen_content.get("cv_bullet_points", []),
                "project_items": [
                    f"{p.get('name', '')}: {p.get('description', '')}"
                    for p in knowledge.get("projects", {}).get("projects", [])
                ]
            }

            # 1. Generate TeX source files
            cover_tex = generate_cover_letter(cover_letter_data, output_folder)
            cv_tex = generate_cv(cv_data, output_folder)

            # 2. Shell out to pdflatex to compile PDF documents
            cover_pdf = compile_latex(cover_tex, output_folder)
            cv_pdf = compile_latex(cv_tex, output_folder)

            if cover_pdf and cv_pdf:
                StateMachine.transition_state(
                    version_id,
                    STATE_APPLICATION_READY,
                    context={
                        "cover_pdf_path": cover_pdf,
                        "cv_pdf_path": cv_pdf
                    }
                )
                logging.info(f"Phase 6 Complete for {version_id}: Created PDFs in {output_folder}. State transitioned to STATE_APPLICATION_READY.")
            else:
                StateMachine.flag_error(version_id, "RECOVERABLE", f"LaTeX compilation failed: cover_pdf={cover_pdf}, cv_pdf={cv_pdf}")

        except Exception as e:
            logging.error(f"LaTeX Compilation error for {version_id}: {e}")
            StateMachine.flag_error(version_id, "RECOVERABLE", str(e))

def process_application_ready_jobs():
    """Poll for jobs in APPLICATION_READY state and execute Playwright ATS Auto-Fill (Phase F)."""
    jobs = StateMachine.get_jobs_in_state(STATE_APPLICATION_READY, limit=3)
    if not isinstance(jobs, list) or not jobs:
        return

    try:
        loader = KnowledgeLoader()
        knowledge = loader.load_all()
        from automation.ats_autofill import ATSAutoFiller
        autofiller = ATSAutoFiller(headless=True)
    except Exception as e:
        logging.error(f"Failed to initialize ATSAutoFiller: {e}")
        return

    for row in jobs:
        row_dict = dict(row)
        version_id = str(row_dict['version_id'])
        source_url = str(row_dict.get('source_url', '')).strip()
        cv_pdf_path = str(row_dict.get('cv_pdf_path', ''))
        cover_pdf_path = str(row_dict.get('cover_pdf_path', ''))

        if not source_url or not source_url.startswith("http"):
            logging.warning(f"[Phase F] Invalid or missing target URL for {version_id}: '{source_url}'. Transitioning to READY_FOR_REVIEW for manual submission.")
            StateMachine.transition_state(
                version_id,
                STATE_READY_FOR_REVIEW,
                context={
                    "autofill_status": "MANUAL_REQUIRED",
                    "ats_portal_type": "MANUAL_FALLBACK"
                }
            )
            continue

        logging.info(f"[Phase F] Executing ATS Auto-Fill for {version_id} -> {source_url}...")
        success = autofiller.fill_and_prepare(
            version_id=version_id,
            target_url=source_url,
            candidate_profile=knowledge,
            cv_pdf_path=cv_pdf_path,
            cover_pdf_path=cover_pdf_path
        )
        if not success:
            logging.warning(f"[Phase F] Playwright Auto-Fill encountered issue for {version_id}. Transitioning to READY_FOR_REVIEW (MANUAL_REQUIRED).")
            StateMachine.transition_state(
                version_id,
                STATE_READY_FOR_REVIEW,
                context={
                    "autofill_status": "MANUAL_REQUIRED",
                    "ats_portal_type": "MANUAL_FALLBACK"
                }
            )

def main_loop():
    print("Starting JobPilot Daemon...")
    init_db()
    
    # Run the collector once on startup for testing
    manager = CollectorManager()
    manager.run_all()
    
    try:
        while True:
            # 1. Process Discovered Jobs (Ingestion -> Normalization)
            process_discovered_jobs()
            time.sleep(4)
            
            # 2. Process Normalized Jobs (Normalization -> Ranking/Eligibility)
            process_normalized_jobs()
            time.sleep(4)
            
            # 3. Process Queued Jobs (Eligibility PASS -> AI Generation)
            process_queued_for_gen_jobs()
            time.sleep(4)
            
            # 4. Process Compile-Ready Jobs (Generation -> TeX PDF Compilation)
            process_compile_ready_jobs()
            time.sleep(4)

            # 5. Process Application-Ready Jobs (PDFs Ready -> Playwright ATS Auto-Fill Phase F)
            process_application_ready_jobs()
            time.sleep(4)
            logging.info("Cycle complete. Sleeping for 15 seconds (Press Ctrl+C to stop)...")
            time.sleep(15)
            
    except KeyboardInterrupt:
        print("\nDaemon shutting down gracefully.")

if __name__ == "__main__":
    main_loop()