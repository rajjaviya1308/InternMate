# 🤖 InternMate — AI-Powered Placement Assistant

An end-to-end internship management platform built with **Streamlit** and **Groq AI (Llama 3)**. InternMate automates job discovery, analyzes your resume to find matching jobs, semi-automates applications, and conducts AI-powered mock interviews to generate detailed performance reports — all from a single dashboard.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🎯 **Smart Resume Parser** | Upload your PDF resume, and Llama 3 automatically extracts your technical skills. |
| ⚡ **Auto-Apply Dashboard** | Instantly matches your extracted skills against the DB and provides a 1-click Auto Apply button. |
| 🔍 **Job Scraper** | Scrapes accurate internship listings across 10+ tech roles (React, Python, Node.js, ML) in the background. |
| 🎤 **AI Interview Simulator** | Practice technical interviews in 6 different domains (C++, Python, ML, Java, Web Dev, HR) with Llama 3. |
| 📄 **PDF Report Generation** | Get a downloadable interview performance report with scores and personalized feedback. |
| 📈 **Application Tracking** | Track your pipeline visually with metric cards: Scraped → Applied → Interview → Offer. |

---

## 🛠️ Tech Stack

- **Frontend**: [Streamlit](https://streamlit.io/)
- **AI Engine**: [Groq API (Llama 3.3 70B)](https://groq.com/) for lightning-fast inference
- **Web Scraping**: `requests` + `BeautifulSoup` + Selenium
- **Database**: SQLite3
- **PDF Extraction**: `pdfplumber` + FPDF2
- **Language**: Python 3.10+

---

## 📁 Project Structure

```
InternMate2/
├── main.py              # Streamlit dashboard & core application logic
├── ai/
│   └── interview.py     # CLI interview simulator script
├── bot/
│   ├── scraper.py       # Selenium-based Internshala scraper
│   ├── fast_scraper.py  # Headless Requests+BS4 high-speed scraper
│   └── auto_apply.py    # Auto-apply bot logic
├── db/
│   ├── database.py      # SQLite database initialization & helpers
│   └── internships.db   # Local database (ignored by git)
├── resumes/             # Directory for uploaded PDFs
├── .env                 # Groq API key configuration
└── requirements.txt     # Complete Python dependencies
```

---

## 🚀 Getting Started

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/InternMate.git
cd InternMate
```

### 2. Create a Virtual Environment
```bash
python -m venv env
source env/bin/activate      # Linux/Mac
env\Scripts\activate         # Windows
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Create a `.env` file in the project root and add your free Groq API key:
```env
GROQ_API_KEY=your_groq_api_key_here
```

### 5. Initialize Database & Scrape Jobs
```bash
python db/database.py
python bot/fast_scraper.py
```

### 6. Run the Application
```bash
streamlit run main.py
```

---

## 🔮 Future Enhancements

- [ ] Connect Selenium Auto-Applier directly to the UI
- [ ] Implement user accounts and multi-tenant authentication
- [ ] Email notifications for new matching role alerts

---

## 📄 License

This project is open-source and intended for educational and portfolio purposes. Built to help students easily manage their placement season.

---

**Built with ❤️**
