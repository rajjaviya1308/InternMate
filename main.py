import streamlit as st
import sqlite3
import os
import time
from groq import Groq
from dotenv import load_dotenv
from fpdf import FPDF
import pdfplumber


# Load environment variables
load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "llama-3.3-70b-versatile"

from bot.jsearch_api import fetch_jsearch_jobs

# Database path
DB_PATH = os.path.join(os.path.dirname(__file__), "db", "internships.db")

# ============================================================
# DATABASE HELPERS
# ============================================================

def fetch_jobs():
    """Fetches all tracked internships from the SQLite database."""
    if not os.path.exists(DB_PATH):
        return []
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT id, company, role, location, status, date_added, job_link, source "
            "FROM applications ORDER BY date_added DESC"
        )
    except sqlite3.OperationalError:
        # Fallback for old DB schemas before 'source' was added
        cursor.execute(
            "SELECT id, company, role, location, status, date_added, job_link "
            "FROM applications ORDER BY date_added DESC"
        )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]





def update_job_status(company, role, new_status):
    """Updates a job's status in the database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE applications SET status = ? WHERE company = ? AND role = ?",
        (new_status, company, role)
    )
    conn.commit()
    conn.close()


def delete_job(job_id):
    """Deletes a job from the database by ID."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM applications WHERE id = ?", (job_id,))
    conn.commit()
    conn.close()


# ============================================================
# PDF REPORT GENERATOR
# ============================================================

def create_pdf_report(messages, analysis_text):
    """Takes the chat history and AI analysis, and formats them into a downloadable PDF."""
    pdf = FPDF()
    pdf.add_page()

    pdf.set_font("Helvetica", size=18, style="B")
    pdf.cell(0, 10, "InternMate Mock Interview Report", ln=True, align="C")
    pdf.ln(8)

    pdf.set_font("Helvetica", size=14, style="B")
    pdf.cell(0, 10, "Performance Analysis", ln=True)
    pdf.set_font("Helvetica", size=11)

    clean_analysis = analysis_text.replace('**', '').replace('*', '-').replace('#', '')
    clean_analysis = clean_analysis.encode('latin-1', 'ignore').decode('latin-1')
    pdf.multi_cell(0, 6, clean_analysis)
    pdf.ln(10)

    pdf.set_font("Helvetica", size=14, style="B")
    pdf.cell(0, 10, "Interview Transcript", ln=True)
    pdf.ln(4)

    pdf.set_font("Helvetica", size=11)
    for msg in messages:
        if msg["role"] == "model" and "parts" in msg:
            continue

        role = "Interviewer" if msg["role"] == "assistant" else "Candidate"
        clean_text = msg["content"].replace('**', '').replace('*', '')
        clean_text = clean_text.encode('latin-1', 'ignore').decode('latin-1')

        pdf.set_font("Helvetica", style="B" if role == "Interviewer" else "")
        pdf.multi_cell(0, 8, f"{role}: {clean_text}")
        pdf.ln(2)

    return bytes(pdf.output())


# ============================================================
# RESUME PARSER
# ============================================================

def extract_text_from_pdf(pdf_file):
    """Extracts raw text from an uploaded PDF file using pdfplumber (handles most PDF formats)."""
    try:
        with pdfplumber.open(pdf_file) as pdf:
            text = ""
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        return text.strip()
    except Exception:
        return ""


def extract_skills_with_ai(resume_text):
    """Uses Groq AI to extract key technical skills from resume text."""
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": f"""Analyze this resume and extract the key technical skills, tools, technologies, and domains.
Return ONLY a comma-separated list of skills (e.g., Python, React, Machine Learning, SQL), nothing else.

Resume:
{resume_text[:3000]}"""}],
            temperature=0.3,
            max_tokens=500
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        st.sidebar.warning(f"⚠️ AI skill extraction failed: {str(e)[:100]}")
        return None


def search_matching_jobs(skills_text):
    """Finds and ranks jobs from the database that match the extracted resume skills using AI-powered matching."""
    jobs = fetch_jobs()
    if not jobs or not skills_text:
        return []
    
    skills_lower = skills_text.lower()
    
    import re
    
    # Extract clean list of skills
    raw_skills = [s.strip() for s in skills_lower.split(",")]
    # Filter out empty or 1-character skills (except 'c')
    valid_skills = [s for s in raw_skills if s and (len(s) > 1 or s == 'c')]
    
    if not valid_skills:
        return jobs[:20]  # Return top jobs if no skills extracted
    
    # Semantic mapping: If the job title contains a generic keyword, check user skills
    ROLE_MAPPINGS = {
        "frontend": ["react", "vue", "angular", "html", "css", "javascript", "js", "ui", "ux", "frontend", "typescript"],
        "web": ["react", "vue", "angular", "html", "css", "javascript", "js", "node", "django", "php", "web", "typescript"],
        "backend": ["node", "express", "java", "python", "django", "flask", "c++", "c#", "sql", "mongodb", "backend", "api"],
        "full stack": ["react", "node", "javascript", "python", "django", "java", "sql", "mongodb", "full stack"],
        "software": ["c", "c++", "java", "python", "javascript", "c#", "go", "software", "sde", "engineer", "developer"],
        "data science": ["python", "r", "sql", "machine learning", "ml", "ai", "pandas", "data", "analytics"],
        "data analytics": ["python", "r", "sql", "machine learning", "ml", "ai", "pandas", "data", "analytics"],
        "machine learning": ["python", "ml", "ai", "tensorflow", "pytorch", "machine learning"],
        "ai": ["python", "ml", "ai", "tensorflow", "pytorch", "machine learning"],
        "devops": ["docker", "kubernetes", "aws", "gcp", "ci/cd", "devops", "linux"],
        "cloud": ["aws", "gcp", "azure", "cloud", "docker", "kubernetes"],
        "android": ["android", "java", "kotlin", "mobile"],
        "ios": ["swift", "ios", "mobile", "objective-c"],
        "marketing": ["seo", "content", "marketing", "digital", "social media"],
        "hr": ["hr", "human resources", "recruitment", "management"],
        "design": ["figma", "adobe", "photoshop", "ui", "ux", "design", "graphic"]
    }
    
    matched_jobs = []
    
    for job in jobs:
        role_lower = job.get("role", "").lower()
        company_lower = job.get("company", "").lower()
        
        # Filter out spam roles
        if any(spam in role_lower for spam in ["data entry", "email marketing", "content writing", "virtual assistant"]):
            continue
            
        match_score = 0
        
        # 1. Exact skill matches in role title (highest weight)
        for skill in valid_skills:
            pattern = r'(?<!\w)' + re.escape(skill) + r'(?!\w)'
            if re.search(pattern, role_lower):
                match_score += 100
                break
        
        # 2. Semantic role matches (medium weight)
        for role_key, mapped_skills in ROLE_MAPPINGS.items():
            if role_key in role_lower:
                if any(user_skill in mapped_skills for user_skill in valid_skills):
                    match_score += 50
                    break
        
        # 3. Partial skill matches in role title (low weight)
        if match_score == 0:
            skill_count = sum(1 for skill in valid_skills if skill in role_lower)
            if skill_count > 0:
                match_score += skill_count * 25
        
        # 4. Company tech preferences (if known tech companies)
        tech_companies = {"google", "microsoft", "amazon", "facebook", "apple", "netflix", "uber", "airbnb", "tesla"}
        if any(tech_company in company_lower for tech_company in tech_companies):
            match_score += 10
        
        # Only include jobs with some relevance
        if match_score > 0:
            job_copy = job.copy()
            job_copy['match_score'] = match_score
            matched_jobs.append(job_copy)
    
    # Sort by match score (highest first)
    matched_jobs.sort(key=lambda x: x.get('match_score', 0), reverse=True)
    
    # If very few matches, add some generic jobs
    if len(matched_jobs) < 5:
        remaining = [j for j in jobs if j not in matched_jobs and "data entry" not in j.get("role", "").lower()]
        matched_jobs.extend(remaining[:10])
    
    return matched_jobs


# ============================================================
# INTERVIEW TOPIC CONFIGURATIONS
# ============================================================

INTERVIEW_TOPICS = {
    "C++ (Systems & DSA)": {
        "icon": "⚙️",
        "prompt": "You are a STRICT, fast-paced technical interviewer assessing a Computer Science student for a software engineering internship. Focus on C++ concepts: OOP, pointers, memory management, STL, templates, and data structures."
    },
    "Python (General)": {
        "icon": "🐍",
        "prompt": "You are a STRICT, fast-paced technical interviewer assessing a Computer Science student for a Python developer internship. Focus on: decorators, generators, list comprehensions, OOP, data structures, error handling, and Pythonic patterns."
    },
    "Java (OOP & Backend)": {
        "icon": "☕",
        "prompt": "You are a STRICT, fast-paced technical interviewer assessing a student for a Java developer internship. Focus on: OOP principles, collections framework, multithreading, exception handling, Spring basics, and design patterns."
    },
    "Node.js Backend": {
        "icon": "🟢",
        "prompt": "You are a STRICT technical interviewer assessing a student for a Node.js backend role. Focus on: Event Loop, Express.js middleware, async/await, RESTful architectures, callbacks, JWT auth, and MongoDB/SQL."
    },
    "Frontend (React/Next)": {
        "icon": "⚛️",
        "prompt": "You are a STRICT technical interviewer assessing a frontend developer. Focus on: React hooks, Virtual DOM, state management (Redux/Zustand), component lifecycles, CSS frameworks, Next.js SSR/SSG, and performance optimization."
    },
    "Full Stack Development": {
        "icon": "🌐",
        "prompt": "You are a fast-paced interviewer assessing a Full Stack developer. Ask questions seamlessly jumping between frontend (React/JS), backend (Node/Python/SQL), API design, and deployment strategies."
    },
    "Machine Learning & AI": {
        "icon": "🧠",
        "prompt": "You are a STRICT, fast-paced technical interviewer assessing a student for an ML/AI internship. Focus on: supervised vs unsupervised learning, bias-variance tradeoff, gradient descent, neural networks, overfitting, and LLMs."
    },
    "Data Science / Analytics": {
        "icon": "📊",
        "prompt": "You are a STRICT technical interviewer assessing a Data Analyst/Scientist. Focus on: SQL window functions, Pandas/Numpy slicing, data visualization, statistical testing (A/B testing, p-values), and exploratory data analysis."
    },
    "Cloud Computing & DevOps": {
        "icon": "☁️",
        "prompt": "You are a STRICT technical interviewer assessing a DevOps/Cloud intern. Focus on: Docker containers, Kubernetes basics, CI/CD pipelines, AWS/GCP core services (EC2, S3), Linux networking, and bash scripting."
    },
    "HR & Behavioral": {
        "icon": "💼",
        "prompt": "You are a friendly but evaluative HR interviewer assessing a student for a placement interview. Ask behavioral questions: tell me about yourself, strengths/weaknesses, teamwork, conflict resolution, leadership, and career goals."
    },
    "Custom Topic...": {
        "icon": "✨",
        "prompt": "CUSTOM"
    }
}

INTERVIEW_BASE_RULES = """
CRITICAL INTERVIEW RULES:
1. INTERN LEVEL: The candidate is applying for an INTERNSHIP. Do NOT ask senior-level system design questions. Keep questions strictly at a Junior/Intern level (fundamentals, basic scenarios, problem-solving).
2. NO TEXTBOOK DEFINITIONS: Do not ask "What is X?". Instead, ask a practical, scenario-based question. (Example: "You have a list of a million numbers, how would you find the top 10 fastest?")
3. ONE QUESTION AT A TIME: NEVER ask multiple questions at once.
4. STRICT EVALUATION: Grade their technical answers realistically out of 10.
5. BRIEF CORRECTION: Provide 1 to 2 sentences explaining the correct concept.
6. MOVE ON: Immediately ask a completely NEW technical question.

Conversation Flow:
- If the user is just providing their name at the start, greet them warmly and immediately ask your FIRST technical question.
- For all technical answers, you MUST follow this EXACT Markdown format with double line breaks:

**Score:** X/10

**Feedback:** [Your brief feedback]

**Next Question:** [Your next practical, scenario-based question]
"""


# ============================================================
# STREAMLIT UI
# ============================================================

st.set_page_config(page_title="InternMate Dashboard", page_icon="🤖", layout="wide")

# === SIDEBAR: RESUME MANAGER ===
with st.sidebar:
    st.header("📄 Resume Manager")
    st.write("Upload a resume for AI skill extraction.")

    if "file_uploader_key" not in st.session_state:
        st.session_state.file_uploader_key = 0

    uploaded_file = st.file_uploader("Upload PDF", type=["pdf"], key=str(st.session_state.file_uploader_key))
    
    # === SIDEBAR: LIVE JOB SEARCH ===
    st.divider()
    st.header("🌍 Live Job Network")
    st.write("Search LinkedIn & Indeed directly via API.")
    live_query = st.text_input("Role to search", placeholder="e.g. React Developer Intern", key="live_query")
    live_loc = st.text_input("Location or Remote", placeholder="e.g. Remote, India", value="India", key="live_loc")
    if st.button("🚀 Search & Sync Jobs", use_container_width=True, type="primary"):
        if live_query:
            with st.spinner(f"Fetching '{live_query}' jobs..."):
                count = fetch_jsearch_jobs(live_query, live_loc)
                if count > 0:
                    st.success(f"✅ Downloaded {count} new jobs!")
                    if "extracted_skills" in st.session_state:
                         st.session_state.matched_jobs = search_matching_jobs(st.session_state.extracted_skills)
                    time.sleep(1)
                    st.rerun()
                else:
                    st.warning("⚠️ No new jobs found or API limit reached.")
        else:
            st.warning("Please specify a role to search.")
            
    st.divider()

    # Reset Helper for testing 
    if st.button("🔄 Reset All Jobs to 'Scraped'", use_container_width=True):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("UPDATE applications SET status = 'Scraped'")
        conn.commit()
        conn.close()
        st.session_state.pop("extracted_skills", None)
        st.session_state.pop("matched_jobs", None)
        st.session_state.pop("_last_resume", None)
        st.session_state.file_uploader_key += 1  # This magically clears the file_uploader visually
        st.success("✅ Database reset! Ready for a new resume.")
        time.sleep(1)
        st.rerun()

    if uploaded_file is not None:
        # Save the file
        save_dir = os.path.join(os.path.dirname(__file__), "resumes")
        os.makedirs(save_dir, exist_ok=True)
        file_path = os.path.join(save_dir, uploaded_file.name)
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        st.success(f"✅ Saved: {uploaded_file.name}")
        st.session_state.current_resume_path = file_path

        # Extract skills with AI — retry if previous attempt failed
        should_extract = (
            "extracted_skills" not in st.session_state
            or st.session_state.get("extracted_skills") is None
            or st.session_state.get("extracted_skills") == "Could not extract skills"
            or st.session_state.get("_last_resume") != uploaded_file.name
        )
        if should_extract:
            # Automatically wipe past tracking progress when a new resume is evaluated
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("UPDATE applications SET status = 'Scraped'")
            conn.commit()
            conn.close()
            st.toast("🧹 Cleared past job progress for the new resume!")
            
            # Clear old failed data
            st.session_state.pop("extracted_skills", None)
            st.session_state.pop("matched_jobs", None)
            with st.spinner("🔍 Extracting skills from your resume..."):
                uploaded_file.seek(0)  # Reset file pointer
                resume_text = extract_text_from_pdf(uploaded_file)
                if resume_text:
                    skills = extract_skills_with_ai(resume_text)
                    if skills:
                        st.session_state.extracted_skills = skills
                        st.session_state._last_resume = uploaded_file.name
                        st.session_state.matched_jobs = search_matching_jobs(skills)
                    else:
                        st.error("❌ API rate limit hit. Please wait a minute and reload the page to retry.")
                else:
                    st.warning("⚠️ This PDF appears to be image-based (scanned). Please upload a text-based PDF resume for best results.")

    if "extracted_skills" in st.session_state:
        st.divider()
        st.subheader("🎯 Detected Skills")
        skills_list = [s.strip() for s in st.session_state.extracted_skills.split(",")]
        for skill in skills_list:
            if skill:
                st.markdown(f"• `{skill}`")

        # Show matching jobs
        if "matched_jobs" in st.session_state and st.session_state.matched_jobs:
            st.divider()
            st.subheader("🔗 Matching Jobs")
            st.caption(f"Found {len(st.session_state.matched_jobs)} jobs matching your skills")
            for job in st.session_state.matched_jobs[:10]:
                st.markdown(f"**{job['role']}** at {job['company']}")
                st.markdown(f"📍 {job['location']} · [{job.get('status', 'Scraped')}]")
                if job.get('job_link'):
                    st.markdown(f"[Apply →]({job['job_link']})")
                st.markdown("---")
        elif "matched_jobs" in st.session_state:
            st.divider()
            st.info("No matching jobs found in DB. Run your scraper with more roles!")

# === MAIN HEADER ===
st.title("🤖 InternMate Control Center")
st.markdown("Your end-to-end AI-powered placement assistant.")
st.divider()

# === TABS ===

tab_dashboard, tab_interview, tab_video = st.tabs([
    "📊 Job Dashboard",
    "🎤 Interview Simulator",
    "📹 Video Interview"   # 🆕
])

# ============================================================
# TAB 1: JOB DASHBOARD
# ============================================================
with tab_dashboard:
    jobs = fetch_jobs()
    
    if "extracted_skills" not in st.session_state:
        st.info("📄 Please upload your resume in the sidebar to unlock your personalized job tracker.")
    elif jobs and "matched_jobs" in st.session_state:
        matched = st.session_state.matched_jobs
        
        # --- Stats Cards (Based on Matches) ---
        total = len(matched)
        scraped = sum(1 for j in matched if j.get("status", "Scraped") == "Scraped")
        applied = sum(1 for j in matched if j.get("status") == "Applied")
        interview = sum(1 for j in matched if j.get("status") == "Interview")
        offered = sum(1 for j in matched if j.get("status") == "Offer")
    
        col1, col2, col3, col4, col5 = st.columns(5)
        col1.metric("📋 Matched Jobs", total)
        col2.metric("🔍 Scraped", scraped)
        col3.metric("📨 Applied", applied)
        col4.metric("🎤 Interview", interview)
        col5.metric("🎉 Offers", offered)
        st.divider()

        # --- Recommended for You (Top 10 Matches) ---
        st.subheader("🎯 Recommended for You")
        st.caption("Top matching internships based on your resume skills. (Ranked by relevance)")

        matched_display = st.session_state.matched_jobs

        for i, job in enumerate(matched_display[:10]):
            with st.container(border=True):
                col_info, col_score, col_action = st.columns([2.5, 0.7, 1], gap="large")
                with col_info:
                    st.markdown(f"#### 💼 {job['role']}")
                    st.markdown(f"🏢 **{job['company']}** &nbsp; | &nbsp; 📍 {job['location']}")
                    
                    status_emoji = {"Scraped": "🟡", "Applied": "✅", "Interview": "🎤", "Offer": "🎉"}
                    job_status = job.get('status', 'Scraped')
                    job_source = job.get('source', 'Internshala')
                    
                    st.caption(f"Status: {status_emoji.get(job_status, '⚪')} **{job_status}** &nbsp; | &nbsp; 🌐 Source: **{job_source}**")
                
                # Match Score with visual indicator
                with col_score:
                    match_score = job.get('match_score', 0)
                    if match_score >= 100:
                        score_level = "🟢 Excellent"
                        color = "green"
                    elif match_score >= 50:
                        score_level = "🟡 Good"
                        color = "orange"
                    else:
                        score_level = "🔵 Fair"
                        color = "blue"
                    
                    st.markdown(f"<div style='text-align: center;'><b>{score_level}</b><br><small>{match_score} pts</small></div>", unsafe_allow_html=True)
                
                with col_action:
                    st.write("")  # vertical alignment
                    if job_status == "Scraped":
                        if st.button(f"⚡ Auto Apply", key=f"apply_{i}", use_container_width=True, type="primary"):
                            update_job_status(job['company'], job['role'], 'Applied')
                            job['status'] = 'Applied'
                            st.session_state.matched_jobs[i] = job
                            st.success(f"✅ Auto-Applied!")
                            if job.get('job_link'):
                                st.markdown(f"[🔗 Open Application Page]({job['job_link']})")
                            time.sleep(1)
                            st.rerun()
                    elif job_status == "Applied":
                        st.button("✅ Applied", key=f"applied_{i}", use_container_width=True, disabled=True)
                    
                    if job.get('job_link'):
                        st.link_button("🔗 View Job", job['job_link'], use_container_width=True)

        # Bulk Auto-Apply button
        scraped_matches = [j for j in matched_display if j.get('status') == 'Scraped']
        if scraped_matches:
            st.write("")
            if st.button(f"🚀 Auto Apply to All {len(scraped_matches)} Filtered Jobs", use_container_width=True, type="primary"):
                for j in scraped_matches:
                    update_job_status(j['company'], j['role'], 'Applied')
                st.session_state.matched_jobs = search_matching_jobs(st.session_state.extracted_skills)
                st.success(f"✅ Applied to {len(scraped_matches)} jobs! Check the links below to complete applications.")
                for j in scraped_matches:
                    if j.get('job_link'):
                        st.markdown(f"- [{j['role']} at {j['company']}]({j['job_link']})")
                st.rerun()
        st.divider()

        if not matched:
            st.info("No matching jobs found. Run your scraper to find more internships!\n\n```bash\npython bot/scraper.py\n```")
            st.divider()

        # --- Job Table ---
        if matched:
            st.subheader(f"📊 Your Skill Matches ({len(matched)})")
            
            # Search & Filter
            col_s1, col_s2, col_s3 = st.columns([2, 1, 1])
            search_term = col_s1.text_input("🔍 Search Role/Company", placeholder="e.g. React").lower()
            
            # Defensive check: in case old items don't have 'source', default to 'Internshala'
            unique_sources = ["All"] + list(set(j.get('source', 'Internshala') for j in matched))
            selected_source = col_s2.selectbox("🌐 Filter by Source", unique_sources)
            
            loc_filter = col_s3.text_input("📍 Filter Location", placeholder="e.g. Remote").lower()
            
            # Apply filters
            display_jobs = matched
            if search_term:
                display_jobs = [j for j in display_jobs if search_term in j.get('role', '').lower() or search_term in j.get('company', '').lower()]
            if selected_source != "All":
                 display_jobs = [j for j in display_jobs if j.get('source', 'Internshala') == selected_source]
            if loc_filter:
                display_jobs = [j for j in display_jobs if loc_filter in j.get('location', '').lower()]
                
            tab_scraped, tab_applied, tab_offer = st.tabs(["🟡 Unapplied Scrapes", "✅ Applied", "🎉 Interview/Offer"])
            
            def render_jobs_df(filtered_jobs):
                if not filtered_jobs:
                    st.caption("No jobs match this filter.")
                    return
                
                # Add a proper line sequence number
                display_list = []
                for i, job in enumerate(filtered_jobs):
                    row = {"#": i + 1}
                    row.update(job)
                    display_list.append(row)
                    
                st.dataframe(
                    display_list,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "#": st.column_config.NumberColumn("#", format="%d"),
                        "id": st.column_config.NumberColumn("Job ID", format="%d"),
                        "job_link": st.column_config.LinkColumn("Apply Link"),
                        "date_added": st.column_config.DatetimeColumn("Date Added", format="DD MMM YYYY"),
                    }
                )
    
            with tab_scraped:
                render_jobs_df([j for j in display_jobs if j.get('status', 'Scraped') == 'Scraped'])
            with tab_applied:
                render_jobs_df([j for j in display_jobs if j.get('status') == 'Applied'])
            with tab_offer:
                render_jobs_df([j for j in display_jobs if j.get('status') in ['Interview', 'Offer']])
    
            st.write("")
            with st.expander("🛠️ Manage Job Status & Tracker Data"):
                st.write("Advance your application stage (e.g. to Interview/Offer) or permanently delete irrelevant jobs.")
                col_d1, col_d2, col_d3 = st.columns([1, 2, 1])
                update_id = col_d1.number_input("Job ID", min_value=0, step=1, value=0)
                new_status = col_d2.selectbox("New Status Action", ["Interview", "Offer", "Scraped", "Applied", "DELETE PERMANENTLY"])
                
                if col_d3.button("💾 Apply Update", type="primary"):
                    if update_id > 0:
                        if new_status == "DELETE PERMANENTLY":
                            delete_job(update_id)
                            st.success(f"Job #{update_id} deleted permanently!")
                        else:
                            # Requires update_job_status_by_id from db
                            from db.database import update_job_status_by_id
                            update_job_status_by_id(update_id, new_status)
                            st.success(f"Job #{update_id} updated to {new_status}!")
                            
                        # Recalculate local matching jobs cache to visually show the change!
                        if "extracted_skills" in st.session_state:
                            st.session_state.matched_jobs = search_matching_jobs(st.session_state.extracted_skills)
                            
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.warning("Please enter a valid Job ID.")

    else:
        st.info("No jobs found in the database. Run your scraper first!\n\n```bash\npython bot/scraper.py\n```")

# ============================================================
# TAB 2: INTERVIEW SIMULATOR
# ============================================================
with tab_interview:
    st.subheader("🎤 AI Technical Interview Practice")
    st.write("Choose a topic, practice with AI, and get a detailed performance report when you're done.")

    def clear_interview_state():
        for key in ["chat_session", "chat_history", "system_prompt", "messages", "interview_analysis"]:
            st.session_state.pop(key, None)

    # --- Topic Selector ---
    col_topic, col_reset = st.columns([3, 1])
    with col_topic:
        selected_topic = st.selectbox(
            "Select Interview Topic",
            list(INTERVIEW_TOPICS.keys()),
            format_func=lambda x: f"{INTERVIEW_TOPICS[x]['icon']} {x}",
            key="topic_selector",
            on_change=clear_interview_state
        )
    with col_reset:
        st.write("")  # spacing
        st.write("")  # spacing
        if st.button("🔄 New Interview", use_container_width=True):
            clear_interview_state()
            st.rerun()

    topic_config = INTERVIEW_TOPICS[selected_topic].copy()
    
    custom_topic_name = selected_topic
    if selected_topic == "Custom Topic...":
        custom_input = st.text_input("✨ What specific topic or skill do you want to be interviewed on?")
        if not custom_input:
            st.warning("Please type a topic above to begin the interview.")
            st.stop()
        custom_topic_name = custom_input
        topic_config["prompt"] = f"You are a STRICT, fast-paced technical interviewer assessing a student for an internship. Focus entirely on: {custom_input}."

    # --- Initialize Chat ---
    if "chat_session" not in st.session_state:
        full_prompt = topic_config["prompt"] + "\n" + INTERVIEW_BASE_RULES
        st.session_state.chat_history = []
        st.session_state.system_prompt = full_prompt
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": f"Welcome to your **{custom_topic_name}** interview round! {topic_config['icon']}\n\nTo get started, could you please tell me your name?"
            }
        ]
        st.session_state.chat_session = True  # FIX: Prevent Streamlit from wiping memory on every button click!

    # --- Display Chat ---
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # --- Chat Input ---
    if "interview_analysis" not in st.session_state:
        if user_answer := st.chat_input("Type your answer here..."):
            with st.chat_message("user"):
                st.markdown(user_answer)
            st.session_state.messages.append({"role": "user", "content": user_answer})

            with st.chat_message("assistant"):
                with st.spinner("Analyzing your answer..."):
                    try:
                        messages = [{"role": "system", "content": st.session_state.system_prompt}]
                        for m in st.session_state.messages:
                            messages.append({"role": m["role"], "content": m["content"]})
                        
                        response = client.chat.completions.create(
                            model=MODEL,
                            messages=messages,
                            temperature=0.7,
                            max_tokens=1000
                        )
                        ai_text = response.choices[0].message.content
                        st.markdown(ai_text)
                        st.session_state.messages.append({"role": "assistant", "content": ai_text})
                    except Exception as e:
                        st.error("⚠️ Connection Error: The AI failed to respond.")
                        st.warning(f"Details: {e}")

    # --- End Interview & Analysis ---
    if len(st.session_state.messages) > 2:
        st.divider()
        if "interview_analysis" not in st.session_state:
            if st.button("🏁 End Interview & Generate Analysis", use_container_width=True):
                with st.spinner("Compiling transcript and generating feedback..."):
                    try:
                        transcript = "\n".join(
                            [f"{m['role']}: {m['content']}" for m in st.session_state.messages]
                        )
                        analysis_prompt = (
                            f"Review this {selected_topic} interview transcript. Write a concise assessment:\n"
                            "1. Overall Score out of 10.\n"
                            "2. Top Strengths (bullet points).\n"
                            "3. Key Weaknesses (bullet points).\n"
                            "4. Actionable Study Advice with specific resources.\n"
                            f"\nTranscript:\n{transcript}"
                        )
                        analysis_response = client.chat.completions.create(
                            model=MODEL,
                            messages=[{"role": "user", "content": analysis_prompt}],
                            temperature=0.5,
                            max_tokens=2000
                        )
                        st.session_state.interview_analysis = analysis_response.choices[0].message.content
                        st.rerun()
                    except Exception as e:
                        st.error("❌ Failed to generate analysis. You might have hit the Groq API rate limit. Please wait 1 minute and try again.")
                        st.exception(e)

        if "interview_analysis" in st.session_state:
            st.success("✅ Analysis Complete!")
            st.subheader("📊 Your Performance Report")
            st.markdown(st.session_state.interview_analysis)
            try:
                pdf_bytes = create_pdf_report(
                    st.session_state.messages, st.session_state.interview_analysis
                )
                st.download_button(
                    "📄 Download Full PDF Report",
                    data=pdf_bytes,
                    file_name="internmate_interview_report.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    type="primary"
                )
            except Exception as e:
                st.warning("Could not generate PDF download at this time.")

# ============================================================
# TAB 3: VIDEO INTERVIEW
# ============================================================
# New tab content:
with tab_video:
    st.subheader("📹 AI Video Interview Robot")
    st.caption("Practice with live camera + AI robot — real Groq AI feedback!")

    st.info("The video interview opens in a new browser tab for best mic + camera experience.")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("🚀 Launch Video Interview", type="primary", use_container_width=True):
            import subprocess
            subprocess.Popen(["python", "ai/start_interview.py"])
            st.success("✅ Opening in new browser tab! Check your browser.")

  