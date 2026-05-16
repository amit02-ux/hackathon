# ⚡ RecruitAI — AI-Powered Resume Screening Platform

<div align="center">

![RecruitAI](https://img.shields.io/badge/AI-Semantic%20Embeddings-7c3aed?style=for-the-badge)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python)
![sentence-transformers](https://img.shields.io/badge/NLP-sentence--transformers-orange?style=for-the-badge)

**Upload a resume → AI evaluates it → Best candidate shortlisted → Email sent automatically**

</div>

---

## 🎯 Problem Statement

Hiring teams receive hundreds of resumes for every open position. Manual screening is:
- **Slow** — 5–10 minutes per resume
- **Biased** — Human reviewers have unconscious preferences
- **Inaccurate** — Keyword-based ATS tools miss qualified candidates
- **Expensive** — Enterprise ATS costs $200–$1000/month

**RecruitAI solves all of this** with an AI agent that screens resumes semantically, scores candidates on multiple criteria, and automatically notifies shortlisted candidates via personalized email.

---

## ✨ Key Features

### 🧠 Semantic AI Matching Engine
Uses `sentence-transformers` with the `all-MiniLM-L6-v2` model to convert resumes and job descriptions into 384-dimensional vectors. Cosine similarity between these vectors measures how semantically related the candidate's profile is to the job — regardless of exact word choice.

### 📊 Multi-Criteria Weighted Scoring
```
Final Score = Semantic(40%) + Experience(30%) + Skills(20%) + Education(10%)
```
Every candidate gets a transparent, explainable score with a full breakdown.

### 📋 Job Description Management
Recruiters can add custom job descriptions directly from the UI. The agent immediately includes new JDs in all future resume evaluations. Comes with 5 predefined roles out of the box.

### ✉️ AI Email Agent — Auto Notification
When a candidate scores ≥ 60%, the AI Email Agent:
1. Calls the OpenRouter LLM with the candidate's full profile
2. The LLM generates a **personalized congratulations email**
3. Email is sent via Gmail SMTP **automatically** — no human action needed

### 🎨 Recruiter Dashboard
A real-time, dark-mode dashboard displaying ranked candidates with:
- Score badges (color-coded by tier)
- Skill tag clouds
- Experience in `X yr Y mo` format
- Status badges (Interview / Review / Reject)
- ✉ Notified indicator
- One-click contact button

---

## 🛠️ Tech Stack

### Backend
| Technology | Purpose |
|---|---|
| **Python 3.12** | Core language |
| **FastAPI** | Async REST API framework |
| **Uvicorn** | ASGI production server |
| **pypdf** | PDF text extraction |
| **python-dotenv** | Secure credentials management |

### AI / NLP
| Technology | Purpose |
|---|---|
| **sentence-transformers** | Local semantic embedding generation |
| **all-MiniLM-L6-v2** | Pre-trained NLP model (~90MB, runs offline) |
| **PyTorch** | Deep learning backend |
| **OpenRouter API + Gemini Flash** | LLM for personalized email generation |
| **Regex NLP** | Name, email, skills, experience extraction |

### Frontend
| Technology | Purpose |
|---|---|
| **HTML5 / CSS3 / JavaScript** | Zero-framework, fast UI |
| **Inter (Google Fonts)** | Modern typography |
| **Fetch API** | Async backend communication |
| **CSS Grid + Flexbox** | Responsive layout |

---

## 📐 Architecture

```
Browser (Recruiter)
       │
       │ POST /api/screen (PDF upload)
       ▼
┌─────────────────────────────────┐
│           FastAPI Backend        │
│                                  │
│  1. pypdf → extract text         │
│  2. Regex → name, email, skills  │
│  3. sentence-transformers        │
│     → embed resume + all JDs     │
│  4. cosine_similarity → scores   │
│  5. Weighted formula → rank      │
│  6. Score ≥ 60% → shortlist      │
│  7. AI Email Agent triggered     │
│     → LLM writes email           │
│     → Gmail SMTP sends it        │
│  8. Save to candidates.json      │
└─────────────────────────────────┘
       │
       │ GET /api/candidates
       ▼
Browser (Live ranked dashboard)
```

---

## 📁 Project Structure

```
hackthon/
├── backend/
│   ├── main.py           # API routes: /screen, /candidates, /jobs
│   ├── agent.py          # Core AI: parser, embeddings, scorer
│   ├── email_sender.py   # AI Email Agent: LLM + SMTP
│   ├── jobs.json         # 5 predefined job descriptions
│   ├── custom_jobs.json  # Recruiter-uploaded JDs
│   ├── candidates.json   # Shortlisted candidates store
│   ├── make_resume.py    # Test PDF resume generator
│   ├── requirements.txt
│   ├── .env              # Gmail + OpenRouter credentials
│   └── static/
│       ├── index.html    # Dashboard UI
│       ├── style.css     # Dark-mode design
│       └── app.js        # Frontend logic
├── skill.md              # Agent documentation
└── README.md             # This file
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- Gmail account with 2-Step Verification enabled
- OpenRouter API key (optional — for AI email personalization)

### Installation

```bash
# 1. Navigate to backend
cd hackthon/backend

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure credentials
cp .env.example .env
# Edit .env with your credentials (see below)

# 5. Start the server
uvicorn main:app --reload
```

### Configure `.env`

```env
# OpenRouter API for AI email generation
OPENROUTER_API_KEY=sk-or-v1-your-key-here

# Gmail SMTP for automatic email sending
SMTP_SENDER_EMAIL=your_gmail@gmail.com
SMTP_APP_PASSWORD=xxxx xxxx xxxx xxxx   # Gmail App Password (16 chars)
COMPANY_NAME=Your Company Name
```

**How to get Gmail App Password:**
1. Go to [myaccount.google.com/security](https://myaccount.google.com/security)
2. Enable **2-Step Verification**
3. Go to **App Passwords** → Generate for `Mail`
4. Paste the 16-character password into `.env`

### Open in Browser
```
http://localhost:8000
```

> **Note:** The AI model downloads automatically on first run (~90MB). All subsequent runs use the cached local model — no internet needed for AI inference.

---

## 📖 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/screen` | Upload PDF, screen against all JDs |
| `GET` | `/api/candidates` | Get all shortlisted candidates |
| `GET` | `/api/jobs` | Get all job descriptions |
| `POST` | `/api/jobs` | Add a custom job description |
| `DELETE` | `/api/jobs/{id}` | Remove a custom job description |
| `GET` | `/api/health` | Health check |

### POST `/api/screen`
```bash
curl -X POST http://localhost:8000/api/screen \
  -F "file=@resume.pdf"
```

**Response:**
```json
{
  "filename": "resume.pdf",
  "results": [
    {
      "role": "Backend Developer",
      "score": 80,
      "recommendation": "Recommend Interview",
      "score_breakdown": {
        "semantic": 78,
        "experience": 90,
        "skills": 75,
        "education": 70
      },
      "matching_skills": ["Node.js", "PostgreSQL", "Docker"],
      "missing_skills": ["Kubernetes"],
      "email_sent": true
    }
  ]
}
```

### POST `/api/jobs`
```bash
curl -X POST http://localhost:8000/api/jobs \
  -H "Content-Type: application/json" \
  -d '{"title": "ML Engineer", "description": "We need a Machine Learning Engineer..."}'
```

---

## 🎓 How the Scoring Works

### Semantic Similarity (40%)
```python
# Both texts converted to 384-dimensional vectors
resume_vec = model.encode(resume_text)
jd_vec     = model.encode(job_description)

# Cosine similarity = angle between vectors = semantic match
score = cosine_similarity(resume_vec, jd_vec) * 100
```

### Experience Score (30%)
- Extracts only the **EXPERIENCE section** (excludes education dates)
- Calculates total work months from date ranges (`Jan 2020 – Present`)
- Compares against JD's required years
- Freshers get a fair 65% baseline (not penalized to zero)

### Skills Score (20%)
- Extracts skills from both same-line (`Skills: Python, Go`) and multi-line formats
- Counts how many candidate skills appear in the JD text
- Scaled: `(matched / total_skills) × 150` capped at 100

### Education Score (10%)
| Degree | Score |
|---|---|
| PhD / Doctorate | 100 |
| M.Tech / MBA / Masters | 85 |
| B.Tech / B.E / Bachelor | 70 |
| Diploma | 50 |
| Not detected | 40 |

---

## ✉️ AI Email Agent — How It Works

```
Candidate shortlisted (score ≥ 60%)
            │
            ▼
   Build prompt with candidate profile:
   - Name, Role, Score
   - Skills extracted from resume
   - Experience duration
   - College/University
            │
            ▼
   Call OpenRouter LLM (Gemini Flash)
   "Write a warm, personalized shortlist
    email for this specific candidate..."
            │
            ▼
   LLM returns: { subject, body }
   (unique email for each candidate)
            │
            ▼
   Wrap in professional HTML template
   (gradient header, score badge, next steps)
            │
            ▼
   Send via Gmail SMTP (smtplib)
   → Candidate receives email in seconds
```

**If LLM is unavailable**, a professional fallback template is used automatically — the email is still sent.

---

## 🏆 Why RecruitAI Wins

| Dimension | Proof |
|---|---|
| **Technical Depth** | sentence-transformers + OpenRouter LLM + FastAPI |
| **Real AI** | Semantic embeddings, not keyword matching |
| **Full Automation** | PDF → shortlist → email, zero human steps |
| **Accuracy** | Month-precise experience, work-only (no college inflation) |
| **Scalability** | REST API architecture, handles any volume |
| **Privacy** | Core AI runs 100% locally, no data sent to cloud |
| **UX** | Premium dark-mode dashboard with real-time updates |

---

## 📜 License

MIT License — free to use, modify, and distribute.

---

*⚡ Built for the Hackathon — Demonstrating how AI can transform the hiring process from days to seconds.*
