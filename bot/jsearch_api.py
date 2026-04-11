import requests
import os
from dotenv import load_dotenv
import sys

sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from db.database import add_job, init_db

load_dotenv()

RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY")

def fetch_jsearch_jobs(query="software engineering internship", location="ahmedabad"):
    

    url = "https://jsearch.p.rapidapi.com/search"
    querystring = {
        "query": f"{query} in {location}",
        "page": "1",
        "num_pages": "1",
        "date_posted": "week" # Get fresh jobs
    }

    headers = {
        "x-rapidapi-key": RAPIDAPI_KEY,
        "x-rapidapi-host": "jsearch.p.rapidapi.com"
    }

    print(f"\n🔍 Fetching from JSearch (LinkedIn, Indeed, etc.): '{query}' in '{location}'...")
    try:
        response = requests.get(url, headers=headers, params=querystring)
        response.raise_for_status()
        data = response.json()
        
        jobs_added = 0
        for job in data.get("data", []):
            title = job.get("job_title")
            company = job.get("employer_name")
            loc = f"{job.get('job_city', location)}, {job.get('job_country', 'IN')}"
            link = job.get("job_apply_link")
            
            # Determine source intelligently
            source = "API"
            if link:
                if "linkedin" in link.lower(): source = "LinkedIn"
                elif "indeed" in link.lower(): source = "Indeed"
                elif "glassdoor" in link.lower(): source = "Glassdoor"
                elif "internshala" in link.lower(): source = "Internshala"
            
            if title and company and link:
                add_job(company, title, loc, link, source=source)
                jobs_added += 1
                
        print(f"✅ Downloaded {jobs_added} new jobs from external platforms via API.")
        return jobs_added
        
    except Exception as e:
        print(f"❌ Failed to fetch via JSearch API: {e}")
        return 0

if __name__ == "__main__":
    init_db()
    roles = ["node js internship", "react internship", "python internship", "software engineering internship"]
    total = sum([fetch_jsearch_jobs(role, "india") for role in roles])
    print(f"\n🎯 Total API Jobs Synced: {total}")
