"""
AI Resume Screening Agent
=========================
Architecture:
  Resume PDF → Parser → Structured Extractor → Semantic Embedding → Multi-Criteria Scorer → Ranked Results

Scoring Formula:
  Final Score = (Semantic Similarity × 40%) + (Experience Match × 30%) + (Skill Match × 20%) + (Education × 10%)

AI Engine: sentence-transformers (all-MiniLM-L6-v2) — runs 100% locally, no API key needed.
"""

import os
import re
import json
import datetime

FEEDBACK_FILE = "feedback.json"

PREDEFINED_ROLES = [
    "Backend Developer",
    "Full Stack Developer",
    "Frontend Developer",
    "Data Engineer",
    "DevOps Engineer"
]

# ─── Lazy-load the AI model (downloaded once ~90MB) ───────────────────────────
_model = None

def get_model():
    global _model
    if _model is None:
        print("Loading sentence-transformers model (first run may take a moment)...")
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer('all-MiniLM-L6-v2')
        print("Model loaded.")
    return _model

# ─── Structured Resume Parser ─────────────────────────────────────────────────

def _labeled(text, *keys):
    """Try to extract a labeled field like 'Name: John Doe' from resume text."""
    for key in keys:
        m = re.search(rf'(?:^|\n){key}\s*[:\-]\s*(.+)', text, re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return None

def extract_email(text):
    m = re.search(r'[\w\.\+\-]+@[\w\.\-]+\.\w{2,}', text)
    return m.group(0).strip() if m else "Unknown"

def extract_phone(text):
    m = re.search(r'(?:\+91[\s\-]?)?[6-9]\d{9}', text)
    if m: return m.group(0).strip()
    m = re.search(r'\b\d{10}\b', text)
    return m.group(0).strip() if m else "Unknown"

def extract_name(text):
    # 1. Labeled
    v = _labeled(text, "name", "candidate name", "full name")
    if v and len(v) < 60: return v
    # 2. Heuristic — first short line with 2-4 Title Case words
    for line in [l.strip() for l in text.split('\n') if l.strip()][:12]:
        if re.search(r'[@\|/\\\d]', line): continue
        if len(line) > 50: continue
        skip = {"resume", "curriculum vitae", "cv", "profile", "summary",
                "education", "experience", "skills", "projects", "contact",
                "technical skills", "objective"}
        if line.lower() in skip: continue
        words = line.split()
        if 2 <= len(words) <= 5 and all(w[0].isupper() for w in words if w.isalpha()):
            return line
    # 3. Derive from email
    email = extract_email(text)
    if email != "Unknown":
        parts = re.split(r'[\.\-_]', email.split('@')[0])
        if 2 <= len(parts) <= 4:
            name = ' '.join(p.capitalize() for p in parts if p.isalpha())
            if name: return name
    return "Unknown"

def extract_college(text):
    # 1. Labeled
    v = _labeled(text, "college", "university", "institution", "institute", "school", "education")
    if v and len(v) < 80: return v.rstrip('.,')
    # 2. Education section — first line after heading
    m = re.search(r'(?:education|academic)[^\n]*\n+([A-Z][^\n]{5,80})', text, re.IGNORECASE)
    if m:
        cand = m.group(1).strip().rstrip('.,')
        if len(cand) > 5: return cand
    # 3. Known institution patterns
    patterns = [
        r'((?:Indian\s+)?Institute\s+of\s+(?:Information\s+)?Technology[^\n,]{0,40})',
        r'\b((?:IIT|NIT|IIIT|BITS)\s+[A-Za-z\s]{2,25})',
        r'([A-Z][^\n,]{3,60}(?:University|College|Institute|Academy|School)[^\n,]{0,30})',
    ]
    for p in patterns:
        m = re.search(p, text, re.IGNORECASE)
        if m:
            cand = m.group(1).strip().rstrip('.,')
            if 5 < len(cand) < 80: return cand
    return "Unknown"

def extract_experience_years(text):
    """
    Calculates WORK experience only (not college/education dates).
    Uses month-level precision: Oct 2023 – Apr 2024 = 0.5 yrs, not 1 yr.
    """
    MONTHS = {
        'jan':1,'feb':2,'mar':3,'apr':4,'may':5,'jun':6,
        'jul':7,'aug':8,'sep':9,'oct':10,'nov':11,'dec':12
    }

    def parse_date(month_str, year_str):
        yr = int(year_str)
        mo = MONTHS.get((month_str or '').lower()[:3], 1)
        return yr, mo

    def months_diff(sy, sm, ey, em):
        return max(0, (ey - sy) * 12 + (em - sm))

    # 1. Labeled field: 'Experience: 6 Years' OR 'Total Experience: 3 Years'
    #    Only match if the value contains a digit (to avoid matching section headers)
    for key in ("total experience", "work experience", "years of experience", "experience"):
        v = _labeled(text, key)
        if v and len(v) < 80 and re.search(r'\d', v):
            m = re.search(r'(\d+\.?\d*)', v)
            if m: return float(m.group(1))

    # 2. Direct mention: '5+ years of experience'
    m = re.search(r'(\d+)\s*\+?\s*(?:years?|yrs?)[\s\w]{0,20}(?:experience|exp)', text, re.IGNORECASE)
    if m: return int(m.group(1))

    # 3. Isolate ONLY the EXPERIENCE / WORK HISTORY section
    exp_block = ""
    exp_match = re.search(
        r'(?:^|\n)[ \t]*(?:work\s+)?experience[ \t]*\n(.*?)'
        r'(?=\n[ \t]*(?:education|academic|projects?|skills?|certifications?|achievements?|activities|publications?)[ \t]*\n|\Z)',
        text, re.IGNORECASE | re.DOTALL
    )
    if exp_match:
        exp_block = exp_match.group(1)
        # Strip any degree lines that leaked in from education
        exp_block = re.sub(
            r'\b(?:B\.?Tech|M\.?Tech|B\.?E|MBA|BCA|MCA|B\.?Sc|M\.?Sc|Ph\.?D|'
            r'Intermediate|High\s+School|Secondary|Junior\s+College)[^\n]*\n?',
            '', exp_block, flags=re.IGNORECASE
        )
    else:
        return 0  # No experience section → fresher

    # 4. Parse date ranges with month-level precision
    # Handles:
    #   "Oct 2023 – Apr 2024"   → month start, month end
    #   "Jan 2020 – Present"    → month start, present (no end month)
    #   "2020 – 2022"           → year-only (fallback)
    month_names = r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?'
    date_re = re.compile(
        rf'({month_names})\s+(20\d{{2}}|19\d{{2}})'   # start: "Oct 2023"
        r'\s*[\-\–\—]+\s*'
        rf'(?:({month_names})\s+)?(20\d{{2}}|19\d{{2}}|present|current|now)',  # end: "Apr 2024" OR "Present"
        re.IGNORECASE
    )
    year_re = re.compile(
        r'(?<!\d)(20\d{2})\s*[\-\–\—]+\s*(20\d{2}|present|current|now)(?!\d)',
        re.IGNORECASE
    )

    import datetime
    now = datetime.datetime.now()
    current_year, current_month = now.year, now.month

    total_months = 0

    for m in date_re.finditer(exp_block):
        sm_str, sy_str = m.group(1), m.group(2)
        em_str, ey_str = m.group(3), m.group(4)   # em_str may be None (e.g. "Present" only)
        sy, sm = parse_date(sm_str, sy_str)
        if ey_str.lower() in ('present', 'current', 'now'):
            ey, em = current_year, current_month
        else:
            ey, em = parse_date(em_str, ey_str)
        if 2000 <= sy <= current_year:
            total_months += months_diff(sy, sm, ey, em)

    # Fallback: year-only ranges ("2020 – 2022") if no month ranges found
    if total_months == 0:
        for m in year_re.finditer(exp_block):
            sy = int(m.group(1))
            ey_raw = m.group(2)
            ey = current_year if ey_raw.lower() in ('present', 'current', 'now') else int(ey_raw)
            if 2000 <= sy <= current_year and sy <= ey:
                total_months += (ey - sy) * 12

    if total_months > 0:
        return min(round(total_months / 12, 1), 40)

    return 0  # Fresher / no work experience found


def format_experience(years_float):
    """
    Converts a float year value to a readable 'X yr Y mo' string.
    Examples: 0 → '0 mo', 0.5 → '6 mo', 6.0 → '6 yr', 9.1 → '9 yr 1 mo'
    """
    if not years_float or years_float == 0:
        return "Fresher"
    total_months = round(years_float * 12)
    yrs  = total_months // 12
    mos  = total_months % 12
    if yrs == 0:
        return f"{mos} mo"
    if mos == 0:
        return f"{yrs} yr"
    return f"{yrs} yr {mos} mo"


def extract_skills(text):
    """Extract skills — handles both same-line and multi-line formats."""
    skills_block = ""

    # Format 1: "Skills: Python, Java, C++" (everything on same line as header)
    m = re.search(
        r'(?:technical\s+skills?|skills?|technologies)\s*[:\-]?\s*([^\n]{3,})',
        text, re.IGNORECASE
    )
    if m:
        same_line = m.group(1).strip()
        # If line is short enough to be a real skills list (not a heading)
        if len(same_line) > 5 and ',' in same_line:
            skills_block = same_line

    # Format 2: Section heading followed by skills on next lines
    if not skills_block:
        m = re.search(
            r'(?:technical\s+skills?|skills?|technologies)[^\n]*\n(.*?)'  
            r'(?=\n[ \t]*(?:education|experience|projects?|certifications?|achievements?|activities)[^\n]*\n|\Z)',
            text, re.IGNORECASE | re.DOTALL
        )
        if m:
            skills_block = m.group(1)

    # Format 3: Fallback — use full text
    if not skills_block:
        skills_block = text

    # Strip category labels like "Languages:", "Backend:", "Tools:"
    skills_block = re.sub(
        r'(?:languages?|backend|frontend|databases?|tools?|libraries?|frameworks?|cloud|devops)\s*:',
        ',', skills_block, flags=re.IGNORECASE
    )

    # Split on commas, pipes, bullets, newlines
    tokens = re.split(r'[,|•\n/]+', skills_block)
    skills = []
    for token in tokens:
        clean = token.strip().strip('.-•()')
        # Valid skill: 2-40 chars, max 5 words, not a sentence
        if 1 < len(clean) <= 40 and len(clean.split()) <= 5 and not clean.endswith('.'):
            skills.append(clean)

    # Deduplicate preserving order
    seen, unique = set(), []
    for s in skills:
        key = s.lower()
        if key not in seen and len(key) > 1:
            seen.add(key)
            unique.append(s)
    return unique[:20]

def extract_education_level(text):
    """Returns numeric score for education level."""
    text_lower = text.lower()
    if any(x in text_lower for x in ['ph.d', 'phd', 'doctorate']): return 100
    if any(x in text_lower for x in ['m.tech', 'mtech', 'mba', 'm.e', 'm.sc', 'masters']): return 85
    if any(x in text_lower for x in ['b.tech', 'btech', 'b.e', 'be ', 'b.sc', 'bca', 'bachelor']): return 70
    if any(x in text_lower for x in ['diploma', 'polytechnic']): return 50
    return 40  # default

# ─── Multi-Criteria Scorer ────────────────────────────────────────────────────

def score_experience(candidate_years, jd_text):
    """Score experience match (0-100). Freshers get fair baseline score."""
    if candidate_years == 0:
        # Entry-level JD → freshers welcome
        if re.search(r'fresher|0[\s\-]+1\s*year|entry[\s\-]+level|internship', jd_text, re.IGNORECASE):
            return 85
        return 65  # Fresher baseline — skills + semantic can still push total above 60%
    # Extract required years from JD
    m = re.search(r'(\d+)\s*\+?\s*(?:years?|yrs?)', jd_text, re.IGNORECASE)
    required = int(m.group(1)) if m else 1
    if candidate_years >= required * 1.5: return 100
    if candidate_years >= required:       return 90
    if candidate_years >= required * 0.5: return 75
    return 60

def score_skills(candidate_skills, jd_text):
    """Score skill overlap (0-100)."""
    if not candidate_skills: return 30
    jd_lower = jd_text.lower()
    matched = sum(1 for s in candidate_skills if s.lower() in jd_lower)
    ratio = matched / max(len(candidate_skills), 1)
    return min(int(ratio * 150), 100)  # scale up

def semantic_similarity(text_a, text_b, model):
    """Cosine similarity between two texts using sentence-transformers."""
    from sentence_transformers import util
    import torch
    emb_a = model.encode(text_a, convert_to_tensor=True)
    emb_b = model.encode(text_b, convert_to_tensor=True)
    sim = util.cos_sim(emb_a, emb_b).item()
    return max(0.0, sim)  # ensure non-negative

# ─── Main Screening Function ──────────────────────────────────────────────────

def screen_resume_all_roles(resume_text, jobs_list=None):
    """
    Full AI pipeline:
    1. Parse & extract structured fields from resume
    2. For each JD: compute multi-criteria score
       - Semantic similarity (40%)
       - Experience match (30%)
       - Skill keyword match (20%)
       - Education level (10%)
    3. Return results sorted by score descending
    """
    if not jobs_list:
        jobs_list = [{"title": role, "description": ""} for role in PREDEFINED_ROLES]

    # ── Step 1: Extract candidate info ───────────────────────────────────────
    candidate_name   = extract_name(resume_text)
    email            = extract_email(resume_text)
    phone            = extract_phone(resume_text)
    college          = extract_college(resume_text)
    experience_years = extract_experience_years(resume_text)
    skills           = extract_skills(resume_text)
    edu_score        = extract_education_level(resume_text)

    # ── Step 2: Load AI model ─────────────────────────────────────────────────
    model = get_model()

    results = []

    for job in jobs_list:
        jd_text = job.get("description", "").strip()
        if not jd_text:
            jd_text = job.get("title", "")

        # Component 1: Semantic similarity (40%)
        sem_sim = semantic_similarity(resume_text[:3000], jd_text[:2000], model)
        sem_score = min(int(sem_sim * 130), 100)  # scale 0-1 → 0-100

        # Component 2: Experience match (30%)
        exp_score = score_experience(experience_years, jd_text)

        # Component 3: Skill keyword match (20%)
        skill_score = score_skills(skills, jd_text)

        # Component 4: Education match (10%)
        # (already a 0-100 score)

        # ── Weighted Final Score ──────────────────────────────────────────────
        final_score = int(
            sem_score   * 0.40 +
            exp_score   * 0.30 +
            skill_score * 0.20 +
            edu_score   * 0.10
        )
        final_score = min(final_score, 100)

        # ── Identify matching & missing skills ───────────────────────────────
        jd_lower = jd_text.lower()
        matching_skills = [s for s in skills if s.lower() in jd_lower]
        # Extract JD keywords to find missing ones
        jd_keywords = re.findall(r'\b[A-Za-z][A-Za-z0-9\.\+\#]{2,}\b', jd_text)
        jd_keywords = list(set(k for k in jd_keywords if len(k) > 2))
        candidate_text_lower = resume_text.lower()
        missing_skills = [k for k in jd_keywords if k.lower() not in candidate_text_lower][:8]

        # ── Recommendation tier ───────────────────────────────────────────────
        if final_score >= 80:
            recommendation = "Recommend Interview"
        elif final_score >= 60:
            recommendation = "Manual Review"
        else:
            recommendation = "Reject"

        results.append({
            "role":             job["title"],
            "score":            final_score,
            "recommendation":   recommendation,
            "score_breakdown": {
                "semantic":    sem_score,
                "experience":  exp_score,
                "skills":      skill_score,
                "education":   edu_score
            },
            "justification":    f"Semantic: {sem_score}% | Experience: {exp_score}% | Skills: {skill_score}% | Education: {edu_score}%",
            "matching_skills":  matching_skills[:8],
            "missing_skills":   missing_skills[:8],
            "red_flags":        [],
            "structured_data": {
                "candidate_name":   candidate_name,
                "email":            email,
                "phone":            phone,
                "college":          college,
                "experience_years": format_experience(experience_years),
                "skills":           skills,
                "education":        "See resume",
                "certifications":   []
            }
        })

    results.sort(key=lambda x: x.get("score", 0), reverse=True)
    return results


def get_feedback():
    if os.path.exists(FEEDBACK_FILE):
        try:
            with open(FEEDBACK_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}
