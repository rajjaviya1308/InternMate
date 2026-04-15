# 🤖 InternMate — AI-Powered Placement Assistant

## 🚀 Overview
InternMate is an end-to-end internship management platform that automates job discovery, analyzes your resume to find matching roles, semi-automates applications, and conducts AI-powered mock interviews with detailed performance reports — all from a single Streamlit dashboard powered by Groq AI (Llama 3.3 70B).

---

## 🎯 Objectives
- Automatically extract skills from uploaded PDF resumes using AI
- Fetch and sync live internship listings from LinkedIn, Indeed & Glassdoor
- Match jobs to candidate skills with a custom scoring algorithm
- Simulate realistic technical and HR interviews with instant AI feedback
- Generate downloadable PDF performance reports after each interview session

---

## 📂 Data Sources
- **JSearch API (RapidAPI)** — aggregates real-time job listings from LinkedIn, Indeed, Glassdoor
- **PDF Resumes** — uploaded by the user, parsed with pdfplumber
- **SQLite Database** — local storage for all job applications and status tracking

---

## 🛠 Tech Stack
- **Frontend**: Streamlit
- **AI Engine**: Groq API — Llama 3.3 70B Versatile
- **Job Data**: JSearch API via RapidAPI
- **Video Interview**: Flask + Web Speech API
- **Database**: SQLite3
- **PDF**: pdfplumber (extraction) + FPDF2 (generation)
- **Language**: Python 3.10+

---

## 🔍 Key Features

### 🎯 Resume Intelligence
- Upload any text-based PDF resume
- Llama 3 extracts technical skills, tools, and domains automatically
- Skills are matched against the job database using a weighted scoring algorithm

### 💼 Job Dashboard
- Live sync from LinkedIn, Indeed & Glassdoor via JSearch API
- Smart job matching with relevance scores (Excellent / Good / Fair)
- 1-click Apply or bulk Apply to All unapplied jobs
- Full application pipeline: Scraped → Applied → Interview → Offer

### 🎤 Interview Simulator
- 10+ interview domains: C++, Python, Java, React, Node.js, ML, DevOps, HR, and more
- Custom topic support — enter any subject for a tailored interview
- Each answer scored out of 10 with brief feedback and a follow-up question
- End-of-session performance report with strengths, weaknesses & study advice

### 🤖 Video Interview Robot
- Live camera + microphone interview in the browser
- Flask server at `localhost:5050` with Web Speech API for voice recognition
- Real-time AI evaluation of spoken answers

---

## 📊 Dashboard Features
- KPI Cards (Total Matches, Scraped, Applied, Interview, Offers)
- Skill chips showing AI-detected resume skills
- Top 5 matched jobs in the sidebar with direct apply links
- Filterable full job table (by role, company, source, location)
- Job status manager — advance or delete jobs by ID

---

## 💡 Key Highlights
- Resume upload triggers automatic skill extraction and job re-matching
- Duplicate job prevention via UNIQUE constraint on job links in SQLite
- Interview scoring is intern-level calibrated — no senior system design questions
- PDF report includes full transcript + performance analysis in one download

---

## 📸 Screenshots
*(Add dashboard screenshots here)*

---

## 📁 Project Structure

```
InternMate/
├── main.py                  # Streamlit dashboard & core app logic
├── ai/
│   ├── interview_server.py  # Flask server for video interview
│   ├── robot_interview.html # Browser UI for video interview
│   └── start_interview.py   # Launcher for video interview server
├── bot/
│   ├── jsearch_api.py       # JSearch API job fetcher
│   ├── fast_scraper.py      # Headless Requests+BS4 scraper
│   └── auto_apply.py        # Auto-apply bot logic
├── db/
│   ├── database.py          # SQLite init & helpers
│   └── internships.db       # Local database (git-ignored)
├── assets/
│   └── logo.svg             # Project logo
├── resumes/                 # Uploaded PDF resumes (git-ignored)
├── .streamlit/
│   └── config.toml          # Streamlit theme config
├── .env                     # API keys (git-ignored)
└── requirements.txt
```

---

## 🚀 How to Run

1. Clone the repository
```bash
git clone https://github.com/yourusername/InternMate.git
cd InternMate
```

2. Create and activate a virtual environment
```bash
python -m venv env
# Windows
env\Scripts\activate
# Linux/Mac
source env/bin/activate
```

3. Install dependencies
```bash
pip install -r requirements.txt
```

4. Create a `.env` file in the project root
```env
GROQ_API_KEY=your_groq_api_key_here
RAPIDAPI_KEY=your_rapidapi_key_here
```

5. Initialize the database
```bash
python db/database.py
```

6. Run the app
```bash
streamlit run main.py
```

---

## 🏆 Results
- Reduced manual job hunting time by centralizing search, match, and apply in one dashboard
- AI interview simulator provides realistic practice calibrated to internship-level expectations
- Automated skill extraction eliminates manual resume parsing
- PDF reports give actionable, personalized feedback after every mock interview

---

## 📌 Future Improvements
- [ ] Connect Selenium auto-applier directly to the UI
- [ ] User accounts and multi-tenant authentication
- [ ] Email notifications for new matching role alerts
- [ ] Resume builder with AI suggestions
- [ ] Real-time dashboard updates via WebSockets

---

## 👨‍💻 Author
Raj Javiya
GitHub: https://github.com/rajjaviya1308

---

**Built with ❤️ using Streamlit + Groq AI**
