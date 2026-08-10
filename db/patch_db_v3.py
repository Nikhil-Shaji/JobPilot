import sqlite3
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(PROJECT_ROOT, "db", "jobpilot.sqlite")

def patch_database_v3():
    """
    Safely migrates the SQLite database for Version 3.0 (Phase F):
    Adds ats_portal_type and autofill_status columns to pipeline_states.
    Preserves all existing data.
    """
    if not os.path.exists(DB_PATH):
        print(f"[!] Database file does not exist at {DB_PATH}. Run init_db() first.")
        return

    print(f"[*] Patching database schema for Version 3.0 at: {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        cursor.execute("PRAGMA table_info(pipeline_states);")
        columns = [column[1] for column in cursor.fetchall()]

        if "ats_portal_type" not in columns:
            print(" -> Adding column 'ats_portal_type' (DEFAULT 'GENERIC')...")
            cursor.execute("ALTER TABLE pipeline_states ADD COLUMN ats_portal_type TEXT DEFAULT 'GENERIC';")

        if "autofill_status" not in columns:
            print(" -> Adding column 'autofill_status' (DEFAULT 'PENDING')...")
            cursor.execute("ALTER TABLE pipeline_states ADD COLUMN autofill_status TEXT DEFAULT 'PENDING';")

        conn.commit()
        print("[OK] Version 3.0 database schema migration completed successfully!")

    except Exception as e:
        conn.rollback()
        print(f"[!] Migration failed: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    patch_database_v3()
