from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import pypdf
import io
import os
from agent import screen_resume_all_roles, FEEDBACK_FILE
import json
import os
from pydantic import BaseModel

app = FastAPI()

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

class FeedbackModel(BaseModel):
    role: str
    comments: str

@app.post("/api/feedback")
async def submit_feedback(feedback: FeedbackModel):
    try:
        feedback_data = {}
        if os.path.exists(FEEDBACK_FILE):
            with open(FEEDBACK_FILE, "r") as f:
                feedback_data = json.load(f)
                
        if feedback.role not in feedback_data:
            feedback_data[feedback.role] = []
            
        feedback_data[feedback.role].append({
            "comments": feedback.comments
        })
        
        with open(FEEDBACK_FILE, "w") as f:
            json.dump(feedback_data, f, indent=4)
            
        return {"status": "success", "message": "Feedback saved."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/screen")
async def screen(file: UploadFile = File(...)):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    
    try:
        # Read PDF content
        content = await file.read()
        pdf_reader = pypdf.PdfReader(io.BytesIO(content))
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text() + "\n"
        
        if not text.strip():
            raise HTTPException(status_code=400, detail="Could not extract text from PDF.")
        
        # Screen resume against all predefined roles
        results = screen_resume_all_roles(text)
        return {
            "filename": file.filename,
            "results": results
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
async def root():
    return FileResponse("static/index.html")

@app.get("/api/health")
async def health():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
