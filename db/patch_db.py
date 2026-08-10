import sqlite3
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(PROJECT_ROOT, "db", "jobpilot.sqlite")

def patch_database():
    """
    Safely migrates the SQLite database by adding track and track_category
    columns to pipeline_states if they do not already exist.
    Preserves all existing data in jobpilot.sqlite.
    """
    if not os.path.exists(DB_PATH):
        print(f"[!] Database file does not exist at {DB_PATH}. Run init_db() first.")
        return

    print(f"[*] Patching database schema at: {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        # Check existing columns in pipeline_states
        cursor.execute("PRAGMA table_info(pipeline_states);")
        columns = [column[1] for column in cursor.fetchall()]

        # 1. Add track column if missing
        if "track" not in columns:
            print(" -> Adding column 'track' (DEFAULT 'TRACK_B')...")
            cursor.execute("ALTER TABLE pipeline_states ADD COLUMN track TEXT DEFAULT 'TRACK_B';")

        # 2. Add track_category column if missing
        if "track_category" not in columns:
            print(" -> Adding column 'track_category' (DEFAULT 'UNKNOWN')...")
            cursor.execute("ALTER TABLE pipeline_states ADD COLUMN track_category TEXT DEFAULT 'UNKNOWN';")

        conn.commit()
        print("[OK] Database schema migration completed successfully!")

    except Exception as e:
        conn.rollback()
        print(f"[!] Migration failed: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    patch_database()
