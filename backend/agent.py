import os
import json
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

# Configure Gemini
API_KEY = os.getenv("GEMINI_API_KEY")
if API_KEY:
    genai.configure(api_key=API_KEY)
    model = genai.GenerativeModel('gemini-1.5-flash')
else:
    model = None

PREDEFINED_ROLES = [
    "Backend Developer",
    "Frontend Developer",
    "QA Engineer",
    "Product Manager",
    "Data Engineer"
]

FEEDBACK_FILE = "feedback.json"

def get_feedback():
    if os.path.exists(FEEDBACK_FILE):
        try:
            with open(FEEDBACK_FILE, "r") as f:
                return json.load(f)
        except:
            return {}
    return {}

def screen_resume_all_roles(resume_text):
    """
    Evaluates the resume against all predefined roles using an LLM.
    """
    if not model:
        # Mock fallback if API key is not set
        return [{"role": role, "score": 0, "justification": "API Key not configured. Please set GEMINI_API_KEY in .env.", "matching_skills": [], "missing_skills": [], "red_flags": [], "structured_data": {}} for role in PREDEFINED_ROLES]

    feedback_data = get_feedback()
    feedback_str = ""
    if feedback_data:
        feedback_str = "### PREVIOUS RECRUITER FEEDBACK (Use this to adjust your scoring and logic):\n"
        for role, feedbacks in feedback_data.items():
            feedback_str += f"- For {role}:\n"
            for fb in feedbacks:
                feedback_str += f"  * {fb['comments']}\n"

    prompt = f"""
    You are an advanced expert HR recruiter AI Agent. Your task is to screen the following resume against 5 predefined job roles:
    1. Backend Developer
    2. Frontend Developer
    3. QA Engineer
    4. Product Manager
    5. Data Engineer

    {feedback_str}
    
    ### Resume Text:
    {resume_text}
    
    ### Instructions:
    For EACH of the 5 roles, evaluate the candidate and extract structured information.
    Specifically look for Red Flags (e.g., employment gaps, short stints, job hopping, missing core degrees if usually required).
    
    Respond ONLY with a valid JSON array of objects, where each object represents the evaluation for one of the 5 roles.
    
    Example Schema for ONE role object:
    {{
        "role": "Backend Developer",
        "score": 85,
        "justification": "Strong match due to 5 years of Python and API experience, but lacks AWS.",
        "matching_skills": ["Python", "SQL", "Docker"],
        "missing_skills": ["AWS", "Microservices"],
        "red_flags": ["6 month employment gap in 2022", "Short 3-month stint at previous company"],
        "structured_data": {{
            "experience_years": 5,
            "education": "BS in Computer Science",
            "certifications": ["AWS Certified Developer"]
        }}
    }}
    
    Make sure to provide all 5 role objects in the JSON array. Output strictly valid JSON.
    """
    
    try:
        response = model.generate_content(prompt)
        text = response.text.strip()
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        elif "```" in text:
            text = text.split("```")[1].split("```")[0].strip()
            
        results = json.loads(text)
        
        # Ensure it's sorted by score descending
        results.sort(key=lambda x: x.get('score', 0), reverse=True)
        return results
    except Exception as e:
        print(f"LLM Error: {e}")
        return [{"role": role, "score": 0, "justification": f"Error during AI screening: {str(e)}", "matching_skills": [], "missing_skills": [], "red_flags": [], "structured_data": {}} for role in PREDEFINED_ROLES]
