from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import sqlite3
import sys
import os

# Connect to our database
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "db", "internships.db")

def get_pending_jobs():
    """Fetches jobs that haven't been applied to yet."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # Let's just grab the first 3 unapplied jobs so we don't get overwhelmed
    cursor.execute("SELECT id, role, job_link FROM applications WHERE status = 'Scraped' LIMIT 3")
    jobs = cursor.fetchall()
    conn.close()
    return jobs

def update_status(job_id, status):
    """Updates the job status in the database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE applications SET status = ? WHERE id = ?", (status, job_id))
    conn.commit()
    conn.close()

def start_bot():
    print("🚀 Starting the InternMate Auto-Apply Bot...")
    
    jobs = get_pending_jobs()
    if not jobs:
        print("✅ No pending jobs found! You are all caught up.")
        return
        
    print(f"🎯 Found {len(jobs)} jobs to process.\n")
    
    chrome_options = Options()
    chrome_options.add_argument("--start-maximized")
    driver = webdriver.Chrome(options=chrome_options)
    
    try:
        for job_id, role, link in jobs:
            print(f"➡️ Navigating to: {role}")
            driver.get(link)
            
            try:
                # Wait up to 5 seconds for the "Apply now" button to appear
                # Internshala usually uses a button with the id 'make_application_button'
                print("⏳ Looking for the 'Apply Now' button...")
                apply_btn = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.ID, "make_application_button"))
                )
                apply_btn.click()
                print("✅ Clicked Apply! Please log in or complete the form in the browser.")
                
            except Exception:
                print("⚠️ Could not automatically click Apply (Might require login or manual click).")
            
            # Pause to let you interact with the page or view the job details
            print("⏸️ Pausing for 15 seconds so you can review...")
            time.sleep(15)
            
            # Update the database so we don't process this job again tomorrow
            update_status(job_id, 'Applied')
            print(f"💾 Updated Database: Status changed to 'Applied'\n")
            
    except Exception as e:
        print(f"❌ Bot Error: {e}")
    finally:
        print("🛑 Closing browser. Auto-Apply session complete.")
        driver.quit()

if __name__ == "__main__":
    start_bot()