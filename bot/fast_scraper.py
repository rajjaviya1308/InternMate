"""Fast scraper using requests + BeautifulSoup (no Chrome needed)."""
import requests
from bs4 import BeautifulSoup
import sys, os

sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from db.database import add_job, init_db

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

def scrape_internshala_fast(role="python", location="ahmedabad"):
    """Scrapes Internshala using requests (no Selenium needed)."""
    role_slug = role.lower().replace(" ", "-")
    city_slug = location.lower().replace(" ", "-")
    url = f"https://internshala.com/internships/{role_slug}-internship-in-{city_slug}"
    
    print(f"\n🔍 Scraping: {role} in {location}...")
    
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
    except Exception as e:
        print(f"   ⚠️ Request failed: {e}")
        return 0
    
    soup = BeautifulSoup(resp.text, "html.parser")
    cards = soup.select(".individual_internship")
    
    if not cards:
        # Try alternative selector
        cards = soup.select(".internship_meta")
    
    print(f"   Found {len(cards)} listings")
    jobs_saved = 0
    
    for card in cards:
        try:
            # Title/Role
            title_el = card.select_one(".profile") or card.select_one("h3")
            title = title_el.get_text(strip=True) if title_el else None
            
            # Company
            company_el = card.select_one(".company_name") or card.select_one(".company")
            company = company_el.get_text(strip=True) if company_el else "Unknown"
            
            # Location
            loc_el = card.select_one(".location_link") or card.select_one(".location_name")
            loc = loc_el.get_text(strip=True) if loc_el else location.title()
            
            # Link
            link_el = card.select_one("a.view_detail_button") or card.select_one("a[href*='/internship/detail/']")
            if not link_el:
                link_el = card.find("a", href=True)
            
            link = None
            if link_el and link_el.get("href"):
                href = link_el["href"]
                link = href if href.startswith("http") else f"https://internshala.com{href}"
            
            if title and link:
                add_job(company, title, loc, link)
                jobs_saved += 1
                
        except Exception:
            continue
    
    print(f"   ✅ Saved {jobs_saved} new jobs")
    return jobs_saved


if __name__ == "__main__":
    init_db()
    
    # Roles based on common CS skills
    roles = [
        "python", "node js", "react", "java", "javascript",
        "machine learning", "web development", "full stack",
        "backend development", "frontend development", 
        "data science", "software development", "c++",
        "mongodb", "sql", "flutter", "android",
        "artificial intelligence", "cloud computing", "devops"
    ]
    
    total = 0
    for r in roles:
        total += scrape_internshala_fast(role=r, location="ahmedabad")
    
    print(f"\n🎯 TOTAL NEW JOBS SAVED: {total}")
