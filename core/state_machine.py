import hashlib
from typing import Optional
from db.database import execute_query, get_db

# Core States
STATE_DISCOVERED = "DISCOVERED"
STATE_NORMALIZED = "NORMALIZED"
STATE_ELIGIBILITY = "ELIGIBILITY"
STATE_RANKED = "RANKED"
STATE_QUEUED_FOR_GEN = "QUEUED_FOR_GEN"
STATE_GENERATING = "GENERATING"
STATE_VALIDATING = "VALIDATING"
STATE_COMPILE_READY = "COMPILE_READY"
STATE_APPLICATION_READY = "APPLICATION_READY"
STATE_READY_FOR_REVIEW = "READY_FOR_REVIEW"
STATE_SUBMITTED = "SUBMITTED"

# Error Classes
ERR_RECOVERABLE = "RECOVERABLE"
ERR_NON_RECOVERABLE = "NON_RECOVERABLE"

class StateMachine:
    """
    Manages the lifecycle of a job application version within the database.
    Enforces valid state transitions and handles error logic.
    """
    
    @staticmethod
    def ingest_job(company: str, title: str, description: str, source: str, source_url: str, location: str = "") -> str:
        """
        Ingests a raw job from a collector. Handles versioning using content hashes.
        """
        # Generate canonical job ID based on company and title
        unique_string = f"{company}_{title}".encode('utf-8')
        job_id = hashlib.md5(unique_string).hexdigest()[:10]
        
        # Generate content hash for versioning (detects if description changed)
        content_string = f"{title}_{location}_{description}".encode('utf-8')
        content_hash = hashlib.md5(content_string).hexdigest()[:16]
        
        with get_db() as conn:
            cursor = conn.cursor()
            
            # 1. Ensure Job Parent exists
            cursor.execute("""
                INSERT INTO jobs (id, company, source, source_url) 
                VALUES (?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET last_seen_at = CURRENT_TIMESTAMP
            """, (job_id, company, source, source_url))
            
            # 2. Check latest version
            cursor.execute("""
                SELECT version_number, raw_content_hash, version_id 
                FROM job_versions 
                WHERE job_id = ? 
                ORDER BY version_number DESC LIMIT 1
            """, (job_id,))
            latest = cursor.fetchone()
            
            if latest and latest['raw_content_hash'] == content_hash:
                # Content hasn't changed. Return existing version.
                return latest['version_id']
                
            # 3. Create new version
            new_version_num = (latest['version_number'] + 1) if latest else 1
            version_id = f"{job_id}_v{new_version_num}"
            
            cursor.execute("""
                INSERT INTO job_versions (version_id, job_id, version_number, raw_title, raw_location, raw_description, raw_content_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (version_id, job_id, new_version_num, title, location, description, content_hash))
            
            # 4. Initialize Pipeline State
            cursor.execute("""
                INSERT INTO pipeline_states (version_id, current_state)
                VALUES (?, ?)
            """, (version_id, STATE_DISCOVERED))
            
            # 5. Log creation
            cursor.execute("""
                INSERT INTO audit_logs (version_id, previous_state, new_state, notes)
                VALUES (?, ?, ?, ?)
            """, (version_id, None, STATE_DISCOVERED, f"Ingested v{new_version_num}"))
            
            conn.commit()
            return version_id

    @staticmethod
    def transition_state(version_id: str, new_state: str, context: Optional[dict] = None):
        """
        Moves a job version to a new state and logs the transition.
        Optional context dict updates metadata (e.g., scores, paths).
        """
        with get_db() as conn:
            cursor = conn.cursor()
            
            # 1. Fetch the previous state
            cursor.execute("SELECT current_state FROM pipeline_states WHERE version_id = ?", (version_id,))
            row = cursor.fetchone()
            prev_state = row['current_state'] if row else "UNKNOWN"
            
            # 2. Build the UPDATE query dynamically based on context
            update_query = "UPDATE pipeline_states SET current_state = ?, updated_at = CURRENT_TIMESTAMP"
            params = [new_state]
            
            if context:
                # Allowed columns to prevent SQL injection
                valid_columns = ['normalized_json_path', 'context_json_path', 'eligibility_status', 'technical_score', 'confidence_tier', 'cv_pdf_path', 'cover_pdf_path', 'track', 'track_category', 'ats_portal_type', 'autofill_status']
                for key, value in context.items():
                    if key in valid_columns:
                        update_query += f", {key} = ?"
                        params.append(value)
                        
            update_query += " WHERE version_id = ?"
            params.append(version_id)
            
            # Execute the state update
            cursor.execute(update_query, tuple(params))
            
            # 3. Log transition
            cursor.execute("""
                INSERT INTO audit_logs (version_id, previous_state, new_state)
                VALUES (?, ?, ?)
            """, (version_id, prev_state, new_state))
            
            conn.commit()
            return version_id

    @staticmethod
    def flag_error(version_id: str, error_class: str, error_context: str, max_retries: int = 3):
        """
        Flags a job version with an error and increments the retry counter.
        Escalates RECOVERABLE to NON_RECOVERABLE if max_retries is hit.
        """
        with get_db() as conn:
            cursor = conn.cursor()
            
            cursor.execute("SELECT retry_count, current_state FROM pipeline_states WHERE version_id = ?", (version_id,))
            row = cursor.fetchone()
            if not row:
                return

            current_retries = row['retry_count']
            
            final_error_class = error_class
            
            # Escalate if retry limit hit
            if error_class == ERR_RECOVERABLE and current_retries >= max_retries:
                final_error_class = ERR_NON_RECOVERABLE
                error_context = f"[MAX RETRIES EXCEEDED] {error_context}"
            
            # Note: We keep the `current_state` intact so we know *where* it failed,
            # but we set the error flags.
            cursor.execute("""
                UPDATE pipeline_states 
                SET error_class = ?, error_context = ?, retry_count = retry_count + 1, updated_at = CURRENT_TIMESTAMP
                WHERE version_id = ?
            """, (final_error_class, error_context, version_id))
            
            cursor.execute("""
                INSERT INTO audit_logs (version_id, previous_state, new_state, notes)
                VALUES (?, ?, ?, ?)
            """, (version_id, row['current_state'], f"ERROR_{final_error_class}", error_context))
            
            conn.commit()

    @staticmethod
    def get_jobs_in_state(state: str, limit: int = 10):
        """
        Fetches a batch of job versions currently in a specific state,
        excluding those with NON_RECOVERABLE errors.
        """
        query = """
            SELECT p.*, j.company, j.source, j.source_url, v.raw_title, v.raw_description, v.raw_location 
            FROM pipeline_states p
            JOIN job_versions v ON p.version_id = v.version_id
            JOIN jobs j ON v.job_id = j.id
            WHERE p.current_state = ? 
              AND (p.error_class IS NULL OR p.error_class = ?)
            ORDER BY p.updated_at ASC LIMIT ?
        """
        return execute_query(query, (state, ERR_RECOVERABLE, limit), fetch_all=True)