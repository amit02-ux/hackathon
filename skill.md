# RecruitAI — Agent Workflow & Capabilities

---

## Complete Agent Workflow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          RECRUITAI AGENT WORKFLOW                           │
└─────────────────────────────────────────────────────────────────────────────┘

 RECRUITER                  AGENT                          CANDIDATE
 ─────────                 ───────                         ─────────

 ┌──────────┐
 │  Upload  │
 │ PDF Resume│
 └────┬─────┘
      │ POST /api/screen
      ▼
 ┌────────────────────────────────────────────────────────────┐
 │  STEP 1 — PDF PARSING                                      │
 │                                                            │
 │  pypdf reads all pages → raw text                          │
 │                                                            │
 │  Regex extracts:                                           │
 │  ┌──────────┬───────────┬──────────┬──────────────────┐   │
 │  │  Name    │   Email   │  Phone   │     College      │   │
 │  ├──────────┴───────────┴──────────┴──────────────────┤   │
 │  │  Skills (from Skills: section)                      │   │
 │  │  Experience (date ranges, work-only, month-precise) │   │
 │  │  Education level (PhD / M.Tech / B.Tech / Diploma)  │   │
 │  └─────────────────────────────────────────────────────┘   │
 └────────────────────────────┬───────────────────────────────┘
                              │
                              ▼
 ┌────────────────────────────────────────────────────────────┐
 │  STEP 2 — AI SEMANTIC MATCHING                             │
 │                                                            │
 │  sentence-transformers (all-MiniLM-L6-v2 model)           │
 │                                                            │
 │  Resume Text  ──►  [Neural Network]  ──►  Vector A        │
 │                        (PyTorch)          384 numbers      │
 │                                                            │
 │  Job Desc 1   ──►  [Neural Network]  ──►  Vector B        │
 │  Job Desc 2   ──►  [Neural Network]  ──►  Vector C        │
 │  Job Desc 3   ──►      ...           ──►  Vector D        │
 │  Custom JDs   ──►      ...           ──►  Vector ...      │
 │                                                            │
 │  cosine_similarity(A, B) = Semantic Score (0–100)         │
 │                                                            │
 │  ✅ "Golang" matches "Go"  ✅ "REST API" matches "Backend" │
 └────────────────────────────┬───────────────────────────────┘
                              │
                              ▼
 ┌────────────────────────────────────────────────────────────┐
 │  STEP 3 — MULTI-CRITERIA WEIGHTED SCORING                  │
 │                                                            │
 │  For each Job Description:                                 │
 │                                                            │
 │  ┌──────────────────────────────────────────────────────┐  │
 │  │  Semantic Similarity  ×  40%  =  semantic_score      │  │
 │  │  Experience Match     ×  30%  =  experience_score    │  │
 │  │  Skills Overlap       ×  20%  =  skills_score        │  │
 │  │  Education Level      ×  10%  =  education_score     │  │
 │  │  ─────────────────────────────────────────────────── │  │
 │  │  FINAL SCORE  =  sum of above  (capped at 100%)      │  │
 │  └──────────────────────────────────────────────────────┘  │
 │                                                            │
 │  All JDs scored → sorted highest to lowest → ranked list  │
 └────────────────────────────┬───────────────────────────────┘
                              │
                              ▼
 ┌────────────────────────────────────────────────────────────┐
 │  STEP 4 — SHORTLISTING GATE                                │
 │                                                            │
 │  Best Score ≥ 80%  ──►  ✅ CV Shortlisting                │
 │                          Saved to dashboard                │
 │                          → Proceed to Step 5 (email)      │
 │                                                            │
 │  Best Score 60–79% ──►  📁 CV is Saved                    │
 │                          Saved to dashboard                │
 │                          → No email sent                   │
 │                                                            │
 │  Best Score < 60%  ──►  ❌ Rejected                       │
 │                          Not saved, not notified           │
 └────────────────────────────┬───────────────────────────────┘
                              │ (score >= 80% only)
                              ▼
 ┌────────────────────────────────────────────────────────────┐
 │  STEP 5 — AI EMAIL AGENT                                   │
 │                                                            │
 │  ┌─────────────────────────────────────────────────────┐   │
 │  │  Build prompt with candidate profile:               │   │
 │  │  name + role + score + skills + experience + college│   │
 │  └──────────────────────┬──────────────────────────────┘   │
 │                         │                                  │
 │                         ▼                                  │
 │  ┌─────────────────────────────────────────────────────┐   │
 │  │  OpenRouter API → google/gemini-2.5-flash           │   │
 │  │  LLM writes personalized email for this candidate   │   │
 │  │  (unique subject + body for every person)           │   │
 │  └──────────────────────┬──────────────────────────────┘   │
 │                         │                                  │
 │                         ▼                                  │
 │  ┌─────────────────────────────────────────────────────┐   │
 │  │  Wrap in styled HTML template                       │   │
 │  │  (gradient header, score badge, next steps section) │   │
 │  └──────────────────────┬──────────────────────────────┘   │
 │                         │                                  │
 │                         ▼                                  │
 │  ┌─────────────────────────────────────────────────────┐   │
 │  │  smtplib → Gmail SMTP (port 465, SSL)               │   │
 │  │  Email delivered to candidate's inbox               │   ├────► 📧 Candidate
 │  └─────────────────────────────────────────────────────┘   │      receives email
 └────────────────────────────┬───────────────────────────────┘
                              │
                              ▼
 ┌────────────────────────────────────────────────────────────┐
 │  STEP 6 — DASHBOARD UPDATE                                 │
 │                                                            │
 │  GET /api/candidates → ranked table refreshes             │
 │                                                            │
 │  ┌──┬──────────────┬──────┬──────┬───────────────────┐    │
 │  │# │ Candidate    │Score │Role  │ Status            │    │
 │  ├──┼──────────────┼──────┼──────┼───────────────────┤    │
 │  │1 │ Arjun Mehta  │ 80%  │Backend│✅ CV Shortlisting│    │
 │  │2 │ Priya Sharma │ 72%  │FS Dev │📁 CV is Saved    │    │
 │  │3 │ Raj Kumar    │ 65%  │Frontend│📁 CV is Saved   │    │
 │  └──┴──────────────┴──────┴──────┴───────────────────┘    │
 │                                              ✉ Notified   │
 └────────────────────────────────────────────────────────────┘
      │
      ▼ seen by
 ┌──────────┐
 │ Recruiter│
 │Dashboard │
 └──────────┘
```

---

## What Each Component Does

| Step | Technology | Purpose |
|---|---|---|
| PDF Upload | `FastAPI` + `pypdf` | Receive file, extract text |
| Data Extraction | Python `Regex` | Name, email, skills, experience, college |
| AI Matching | `sentence-transformers` + `all-MiniLM-L6-v2` + `PyTorch` | Semantic vector comparison |
| Scoring | Python math | 4-criteria weighted formula |
| Shortlisting | `FastAPI` + `candidates.json` | Gate & persist qualified candidates |
| Email Writing | `OpenRouter` + `google/gemini-2.5-flash` | LLM writes personalized email |
| Email Sending | `smtplib` + Gmail SMTP | Auto-deliver to candidate |
| Dashboard | `HTML/CSS/JS` | Live ranked recruiter view |
| Credentials | `python-dotenv` | Secure `.env` config |

---

## Key Rules

- **Email sent only if score ≥ 80%** (CV Shortlisting tier)
- **CV saved (no email) if score 60–79%** (CV is Saved tier)
- **Rejected if score < 60%** — not stored anywhere
- **Experience = work-only** — education dates excluded from calculation
- **Matching = semantic** — "Go" matches "Golang", "REST" matches "Backend"
- **AI model runs 100% offline** — no internet needed after first download