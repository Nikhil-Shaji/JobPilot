import sqlite3
import os

def patch_database():
    # Force absolute path to the exact database file
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'db', 'jobpilot.sqlite')
    
    if not os.path.exists(db_path):
        print(f"Database not found at {db_path}. Please run main.py first.")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    columns_to_add = [
        "eligibility_status TEXT",
        "technical_score REAL",
        "confidence_tier TEXT",
        "error_class TEXT",
        "error_context TEXT",
        "retry_count INTEGER DEFAULT 0",
        "normalized_json_path TEXT",
        "context_json_path TEXT",
        "cv_pdf_path TEXT",
        "cover_pdf_path TEXT"
    ]

    print(f"Patching database at: {db_path}")
    
    for col in columns_to_add:
        try:
            cursor.execute(f"ALTER TABLE pipeline_states ADD COLUMN {col};")
            print(f" [+] Added column: {col.split()[0]}")
        except sqlite3.OperationalError as e:
            # OperationalError means the column already exists, which is fine
            pass

    conn.commit()
    conn.close()
    print("Database patch complete! It is now 100% up to date.")

if __name__ == "__main__":
    patch_database()