-- ==============================================================================
-- JobPilot Core Database Schema
-- Architecture: Event-Driven State Machine with Versioning
-- ==============================================================================

-- 1. Collectors Table
CREATE TABLE IF NOT EXISTS collectors (
    id TEXT PRIMARY KEY,               
    engine TEXT NOT NULL,              
    status TEXT NOT NULL DEFAULT 'ACTIVE', 
    last_run_at TIMESTAMP,
    error_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Jobs Table (Parent)
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,               
    company TEXT NOT NULL,
    source TEXT NOT NULL,              
    source_url TEXT NOT NULL,
    first_discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Job Versions Table
CREATE TABLE IF NOT EXISTS job_versions (
    version_id TEXT PRIMARY KEY,       
    job_id TEXT NOT NULL,              
    version_number INTEGER NOT NULL,   
    raw_title TEXT NOT NULL,
    raw_location TEXT,
    raw_description TEXT NOT NULL,
    raw_content_hash TEXT NOT NULL,    
    discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
    UNIQUE (job_id, version_number)
);

-- 4. Pipeline State Table
CREATE TABLE IF NOT EXISTS pipeline_states (
    version_id TEXT PRIMARY KEY,       
    current_state TEXT NOT NULL,       
    
    -- Ranking & Filtering Meta
    eligibility_status TEXT,           
    technical_score REAL,
    confidence_tier TEXT,              
    track TEXT DEFAULT 'TRACK_B',
    track_category TEXT DEFAULT 'UNKNOWN',
    ats_portal_type TEXT DEFAULT 'GENERIC',
    autofill_status TEXT DEFAULT 'PENDING',
    
    -- Error Handling & Retry Logic
    error_class TEXT,                  
    error_context TEXT,                
    retry_count INTEGER DEFAULT 0,
    
    -- Artifact Pointers
    normalized_json_path TEXT,
    context_json_path TEXT,
    cv_pdf_path TEXT,
    cover_pdf_path TEXT,
    
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (version_id) REFERENCES job_versions(version_id) ON DELETE CASCADE
);

-- 5. Audit Log
CREATE TABLE IF NOT EXISTS audit_logs (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    version_id TEXT NOT NULL,
    previous_state TEXT,
    new_state TEXT NOT NULL,
    transitioned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT,
    
    FOREIGN KEY (version_id) REFERENCES job_versions(version_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_state_current ON pipeline_states(current_state);
CREATE INDEX IF NOT EXISTS idx_state_error ON pipeline_states(error_class);
CREATE INDEX IF NOT EXISTS idx_jobs_company ON jobs(company);