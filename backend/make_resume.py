from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm

W, H = A4
c = canvas.Canvas("dummy_resume.pdf", pagesize=A4)

def line(text, x, y, size=11, bold=False):
    font = "Helvetica-Bold" if bold else "Helvetica"
    c.setFont(font, size)
    c.drawString(x, y, text)

def section(title, y):
    c.setFont("Helvetica-Bold", 12)
    c.drawString(30*mm, y, title)
    c.setLineWidth(0.5)
    c.line(30*mm, y-2, W-30*mm, y-2)
    return y - 18

y = H - 30*mm

# ── Header ────────────────────────────────────────────────────────────────────
line("Arjun Mehta", 30*mm, y, size=22, bold=True);        y -= 14
line("Senior Backend & Full Stack Developer", 30*mm, y, size=12); y -= 12
line("av87868@gmail.com  |  +91-9876543210  |  github.com/arjunmehta  |  India", 30*mm, y, size=10); y -= 20

# ── Summary ───────────────────────────────────────────────────────────────────
y = section("PROFESSIONAL SUMMARY", y)
summary = (
    "Experienced Backend Developer with 4+ years of expertise in designing and building "
    "scalable REST APIs, microservices, and real-time communication systems. "
    "Proficient in Node.js, Go, Python, PostgreSQL, MongoDB, Docker, and Kubernetes. "
    "Strong background in JWT authentication, WebSocket integration, CI/CD pipelines, "
    "and cloud deployments on AWS and GCP. Passionate about clean architecture, "
    "test-driven development, and delivering high-performance backend solutions."
)
c.setFont("Helvetica", 10)
from reportlab.lib.utils import simpleSplit
words = simpleSplit(summary, "Helvetica", 10, W - 60*mm)
for w in words:
    c.drawString(30*mm, y, w);  y -= 13
y -= 6

# ── Experience ────────────────────────────────────────────────────────────────
y = section("EXPERIENCE", y)

jobs = [
    ("Senior Backend Developer", "Razorpay India Pvt. Ltd.", "Jan 2022 – Present",
     ["Designed and maintained scalable REST APIs using Node.js and Express.js serving 10M+ requests/day.",
      "Built real-time payment notification system using WebSockets and Socket.IO.",
      "Integrated JWT and OAuth2 authentication across multiple microservices.",
      "Optimized PostgreSQL queries and MongoDB aggregation pipelines reducing latency by 40%.",
      "Containerized services with Docker and deployed on AWS using GitHub Actions CI/CD.",
     ]),
    ("Backend Developer", "Swiggy Pvt. Ltd.", "Jun 2020 – Dec 2021",
     ["Developed RESTful APIs for order management using Node.js, Express, and MongoDB.",
      "Implemented JWT-based authentication and role-based access control.",
      "Integrated third-party logistics APIs and payment gateways.",
      "Reduced API response time from 800ms to under 200ms through indexing and caching.",
     ]),
    ("Junior Backend Developer", "Infosys Ltd.", "Jul 2019 – May 2020",
     ["Built backend modules in Python (FastAPI) and Node.js for enterprise clients.",
      "Managed relational databases using PostgreSQL and MySQL.",
      "Participated in code reviews, unit testing with Jest, and agile sprints.",
     ]),
]

for title, company, period, bullets in jobs:
    line(title, 30*mm, y, size=11, bold=True);  y -= 13
    c.setFont("Helvetica", 10)
    c.drawString(30*mm, y, f"{company}  ·  {period}");  y -= 13
    for b in bullets:
        parts = simpleSplit(f"• {b}", "Helvetica", 10, W - 65*mm)
        for p in parts:
            c.drawString(33*mm, y, p);  y -= 12
    y -= 6

# ── Education ─────────────────────────────────────────────────────────────────
y = section("EDUCATION", y)
line("B.Tech — Computer Science and Engineering", 30*mm, y, bold=True); y -= 13
c.setFont("Helvetica", 10)
c.drawString(30*mm, y, "Indian Institute of Technology (IIT) Delhi  ·  2015 – 2019  ·  CGPA: 8.6/10"); y -= 20

# ── Technical Skills ──────────────────────────────────────────────────────────
y = section("TECHNICAL SKILLS", y)
skills = [
    ("Languages",   "JavaScript, TypeScript, Go, Python, Java, SQL"),
    ("Backend",     "Node.js, Express.js, FastAPI, REST APIs, GraphQL, gRPC"),
    ("Databases",   "PostgreSQL, MongoDB, MySQL, Redis, Elasticsearch"),
    ("DevOps",      "Docker, Kubernetes, GitHub Actions, Jenkins, Nginx, AWS, GCP"),
    ("Auth & Sec",  "JWT, OAuth2, HTTPS, Rate Limiting, API Gateway"),
    ("Tools",       "Git, Postman, VS Code, Jira, Linux, Bash"),
]
for cat, val in skills:
    c.setFont("Helvetica-Bold", 10);  c.drawString(30*mm, y, f"{cat}:")
    c.setFont("Helvetica", 10);       c.drawString(60*mm, y, val); y -= 13
y -= 6

# ── Projects ──────────────────────────────────────────────────────────────────
y = section("KEY PROJECTS", y)
projects = [
    ("PayTrack API Gateway",
     "Built a high-performance API gateway in Go handling 50K RPS with JWT auth, rate limiting, and load balancing."),
    ("RealChat Platform",
     "Developed real-time chat using Node.js, Socket.IO, MongoDB; supports 5000+ concurrent users with sub-50ms latency."),
    ("DevDeploy CI/CD Pipeline",
     "Automated Docker-based deployment pipeline using GitHub Actions + AWS ECS for zero-downtime deployments."),
]
for name, desc in projects:
    line(name, 30*mm, y, bold=True, size=10); y -= 12
    parts = simpleSplit(f"• {desc}", "Helvetica", 10, W - 65*mm)
    for p in parts:
        c.setFont("Helvetica", 10); c.drawString(33*mm, y, p); y -= 12
    y -= 4

# ── Certifications ────────────────────────────────────────────────────────────
y = section("CERTIFICATIONS", y)
certs = [
    "AWS Certified Solutions Architect – Associate  (2023)",
    "Google Cloud Professional Data Engineer  (2022)",
    "Node.js Application Development (LFW212) – Linux Foundation  (2021)",
]
for cert in certs:
    c.setFont("Helvetica", 10); c.drawString(30*mm, y, f"• {cert}"); y -= 13

c.save()
print("✅  dummy_resume.pdf created successfully!")
