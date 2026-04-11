import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "internships.db")

def init_db():
    """Initializes the database and creates the applications table if it doesn't exist."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            location TEXT,
            status TEXT DEFAULT 'Scraped',
            date_added TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            job_link TEXT UNIQUE,
            source TEXT DEFAULT 'Internshala'
        )
    ''')
    
    # Gracefully add 'source' column to existing DB if it is missing
    try:
        cursor.execute("ALTER TABLE applications ADD COLUMN source TEXT DEFAULT 'Internshala'")
    except sqlite3.OperationalError:
        pass # Column already exists
    
    conn.commit()
    conn.close()

def add_job(company, role, location, link, source="Internshala"):
    """Inserts a new job into the database if it doesn't already exist."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO applications (company, role, location, job_link, source)
            VALUES (?, ?, ?, ?, ?)
        ''', (company, role, location, link, source))
        conn.commit()
        print(f"💾 Saved to DB: {role} at {company} ({source})")
    except sqlite3.IntegrityError:
        # The UNIQUE constraint on job_link prevents duplicate entries
        print(f"⚠️ Skipped (Already in DB): {role} at {company}")
    except Exception as e:
        print(f"❌ DB Error: {e}")
    finally:
        conn.close()

def update_job_status_by_id(job_id, status):
    """Updates the status of a specific job by its ID."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE applications SET status = ? WHERE id = ?", (status, job_id))
        conn.commit()
    except Exception as e:
        print(f"❌ DB Update Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    init_db()
    print("✅ Database initialized successfully!")