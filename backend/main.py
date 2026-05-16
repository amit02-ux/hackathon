from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import pypdf, io, os, json, uuid

from agent import screen_resume_all_roles, FEEDBACK_FILE
from email_sender import send_shortlist_email

app = FastAPI()
CANDIDATES_FILE = "candidates.json"
JOBS_FILE       = "jobs.json"
CUSTOM_JOBS_FILE = "custom_jobs.json"   # recruiter-uploaded JDs

# ── Default predefined JDs (always included) ──────────────────────────────────
PREDEFINED_JOBS = [
    {"id": "pre-1", "title": "Backend Developer",    "source": "predefined",
     "description": "We are looking for a Backend Developer with strong experience in server-side development, REST APIs, and databases. Required skills: Node.js or Go or Python, PostgreSQL or MongoDB, REST API design, authentication (JWT/OAuth), Docker, Git. Responsibilities: Design and build scalable APIs, manage databases, implement authentication, write clean and testable code, integrate third-party services. Minimum 1 year of experience preferred. B.Tech or equivalent degree in Computer Science or related field."},
    {"id": "pre-2", "title": "Full Stack Developer", "source": "predefined",
     "description": "Seeking a Full Stack Developer with expertise in both frontend and backend technologies. Required skills: React.js, Node.js or Express, MongoDB or PostgreSQL, REST APIs, JavaScript, HTML, CSS, Git, JWT authentication. Responsibilities: Build end-to-end web applications, create responsive UIs, develop and maintain APIs, optimize application performance, integrate real-time features with Socket.IO or WebSockets. 1-3 years experience. B.Tech in CS or related field."},
    {"id": "pre-3", "title": "Frontend Developer",   "source": "predefined",
     "description": "Looking for a Frontend Developer skilled in building modern, responsive user interfaces. Required skills: React.js, JavaScript (ES6+), HTML5, CSS3, TailwindCSS or Bootstrap, REST API integration, Git, Redux or Context API. Responsibilities: Build interactive web UIs, integrate backend APIs, ensure cross-browser compatibility, optimize performance, collaborate with designers. Good understanding of UX principles. 1+ years experience."},
    {"id": "pre-4", "title": "Data Engineer",        "source": "predefined",
     "description": "We need a Data Engineer to build and maintain data pipelines. Required skills: Python, SQL, PostgreSQL or MySQL, Pandas, NumPy, Scikit-learn, ETL pipelines, data visualization (Matplotlib or Tableau), BigQuery or Spark basics. Responsibilities: Design data pipelines, perform data cleaning and transformation, build analytical models, create dashboards, work with large datasets. B.Tech in CS, Math, or Statistics preferred."},
    {"id": "pre-5", "title": "DevOps Engineer",      "source": "predefined",
     "description": "Seeking a DevOps Engineer to manage our CI/CD pipelines and cloud infrastructure. Required skills: Docker, Kubernetes, GitHub Actions or Jenkins, AWS or GCP or Azure, Linux, Bash scripting, Nginx, monitoring tools (Grafana, Prometheus). Responsibilities: Build and manage CI/CD pipelines, containerize applications, manage cloud deployments, monitor system health. 1+ years experience."},
]

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])
app.mount("/static", StaticFiles(directory="static"), name="static")


# ── Helpers ────────────────────────────────────────────────────────────────────
def load_custom_jobs():
    if os.path.exists(CUSTOM_JOBS_FILE):
        try:
            with open(CUSTOM_JOBS_FILE) as f:
                return json.load(f)
        except:
            pass
    return []

def save_custom_jobs(jobs):
    with open(CUSTOM_JOBS_FILE, "w") as f:
        json.dump(jobs, f, indent=2)

def all_jobs():
    """Merge predefined + recruiter-uploaded JDs."""
    return PREDEFINED_JOBS + load_custom_jobs()


# ── JD Management Endpoints ────────────────────────────────────────────────────

class JobModel(BaseModel):
    title: str
    description: str

@app.get("/api/jobs")
async def get_jobs():
    """Return all JDs: predefined + custom."""
    return {"jobs": all_jobs()}

@app.post("/api/jobs")
async def add_job(job: JobModel):
    """Recruiter adds a new job description."""
    if not job.title.strip() or not job.description.strip():
        raise HTTPException(status_code=400, detail="Title and description are required.")
    custom = load_custom_jobs()
    new_job = {
        "id":          str(uuid.uuid4()),
        "title":       job.title.strip(),
        "description": job.description.strip(),
        "source":      "custom"
    }
    custom.append(new_job)
    save_custom_jobs(custom)
    return {"status": "created", "job": new_job}

@app.delete("/api/jobs/{job_id}")
async def delete_job(job_id: str):
    """Delete a recruiter-added JD (cannot delete predefined ones)."""
    custom = load_custom_jobs()
    original_len = len(custom)
    custom = [j for j in custom if j.get("id") != job_id]
    if len(custom) == original_len:
        raise HTTPException(status_code=404, detail="Job not found or is a predefined role.")
    save_custom_jobs(custom)
    return {"status": "deleted"}


# ── Resume Screening ───────────────────────────────────────────────────────────

@app.post("/api/screen")
async def screen(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    try:
        content = await file.read()
        pdf_reader = pypdf.PdfReader(io.BytesIO(content))
        text = "\n".join(page.extract_text() or "" for page in pdf_reader.pages)

        if not text.strip():
            raise HTTPException(status_code=400, detail="Could not extract text from PDF.")

        # Use ALL JDs (predefined + custom uploaded by recruiter)
        jobs_list = all_jobs()

        results = screen_resume_all_roles(text, jobs_list)

        # Save candidate if top match score >= 60
        if results:
            best = results[0]
            if best.get("score", 0) >= 60:
                sd = best.get("structured_data", {})
                candidate_info = {
                    "id":               str(uuid.uuid4()),
                    "candidate_name":   sd.get("candidate_name", "Unknown"),
                    "email":            sd.get("email", "Unknown"),
                    "college":          sd.get("college", "Unknown"),
                    "experience_years": sd.get("experience_years", 0),
                    "skills":           sd.get("skills", []),
                    "role":             best.get("role", "Unknown"),
                    "score":            best.get("score", 0),
                    "recommendation":   best.get("recommendation", ""),
                    "filename":         file.filename,
                }

                candidates = []
                if os.path.exists(CANDIDATES_FILE):
                    try:
                        with open(CANDIDATES_FILE) as f:
                            candidates = json.load(f)
                    except json.JSONDecodeError:
                        pass

                # Deduplicate by email
                email = candidate_info["email"].lower()
                updated = False
                if email and email not in ("unknown", ""):
                    for c in candidates:
                        if c.get("email", "").lower() == email:
                            if candidate_info["score"] > c.get("score", 0):
                                c.update(candidate_info)
                            updated = True
                            break

                if not updated:
                    candidates.append(candidate_info)

                # ── AI Email Agent: only send if score >= 80 (CV Shortlisting) ──
                if candidate_info["score"] >= 80:
                    email_result = send_shortlist_email(
                        candidate_name  = candidate_info["candidate_name"],
                        candidate_email = candidate_info["email"],
                        role            = candidate_info["role"],
                        score           = candidate_info["score"],
                        skills          = candidate_info.get("skills", []),
                        experience      = str(candidate_info.get("experience_years", "")),
                        college         = candidate_info.get("college", "")
                    )
                    candidate_info["email_sent"] = email_result.get("sent", False)
                else:
                    candidate_info["email_sent"] = False   # CV is Saved — no email

                # ── Now save with email_sent status included ──────────────────
                # Update the candidate in the list if it was updated
                for i, c in enumerate(candidates):
                    if c.get("id") == candidate_info["id"]:
                        candidates[i] = candidate_info
                        break

                with open(CANDIDATES_FILE, "w") as f:
                    json.dump(candidates, f, indent=2)

        return {"filename": file.filename, "results": results}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Other Endpoints ────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    return FileResponse("static/index.html")

@app.get("/api/health")
async def health():
    return {"status": "ok"}

@app.get("/api/candidates")
async def get_candidates():
    candidates = []
    if os.path.exists(CANDIDATES_FILE):
        try:
            with open(CANDIDATES_FILE) as f:
                candidates = json.load(f)
        except json.JSONDecodeError:
            pass
    candidates.sort(key=lambda x: x.get("score", 0), reverse=True)
    return {"candidates": candidates[:20]}

class FeedbackModel(BaseModel):
    role: str
    comments: str

@app.post("/api/feedback")
async def submit_feedback(feedback: FeedbackModel):
    try:
        data = {}
        if os.path.exists(FEEDBACK_FILE):
            with open(FEEDBACK_FILE) as f:
                data = json.load(f)
        data.setdefault(feedback.role, []).append({"comments": feedback.comments})
        with open(FEEDBACK_FILE, "w") as f:
            json.dump(data, f, indent=2)
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
