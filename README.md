# AI Resume Screening Agent

An end-to-end, privacy-focused resume screening application built for hackathons. This tool allows recruiters to quickly upload a candidate's resume (PDF) and automatically evaluates it against multiple predefined job roles, ranking the best matches.

## 🚀 Key Features

*   **Multi-Role Ranking**: Automatically evaluates a single resume against 5 predefined roles simultaneously:
    *   Backend Developer
    *   Frontend Developer
    *   QA Engineer
    *   Product Manager
    *   Data Engineer
*   **100% Local Processing**: No external AI APIs (like OpenAI or Gemini) are required. The system uses a fast, lightweight, and robust local heuristic algorithm to perform intelligent keyword extraction and matching. Your data stays on your machine.
*   **Premium User Interface**: Features a stunning, responsive Single Page Application (SPA) with dark-mode, glassmorphism UI components, vibrant gradients, and micro-animations.
*   **Detailed Analytics**: Provides a clear percentage match score, a summarized justification, and a detailed breakdown of both "Matching Skills" and "Missing Skills" for every role.

## 🏗️ Architecture

*   **Backend**: Built with **Python** and **FastAPI**. It provides a high-performance REST API for file uploading and serves the static frontend files. It uses `pypdf` to extract raw text from PDF documents.
*   **Frontend**: Built entirely with **Vanilla JavaScript, HTML, and CSS**. This ensures maximum performance, zero build-step overhead, and easy portability across any environment.
*   **Matching Engine**: A custom Python algorithm (`agent.py`) that sanitizes text, removes common English stopwords, and performs exact keyword mapping to calculate compatibility scores.

## 🛠️ Setup Instructions

### Prerequisites
- Python 3.10+
- `pip` (Python package manager)

### 1. Installation
Clone the repository or navigate to the `backend` folder:
```bash
cd /home/amit/hackthon/backend
```

Create and activate a Python virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate
```

Install the required dependencies:
```bash
pip install -r requirements.txt
```

### 2. Running the Server
Start the FastAPI server using Uvicorn:
```bash
python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Usage
1. Open your web browser and navigate to **[http://localhost:8000](http://localhost:8000)**.
2. Drag and drop a PDF resume into the upload area (or click to browse).
3. Click **"Match Against All Roles"**.
4. The system will process the PDF and instantly display a ranked leaderboard of the roles the candidate is best suited for!

## 📁 Project Structure

```text
hackthon/
└── backend/
    ├── main.py              # FastAPI server logic and routing
    ├── agent.py             # Heuristic matching engine and role definitions
    ├── requirements.txt     # Python dependencies
    └── static/              # Frontend assets served by FastAPI
        ├── index.html       # Main UI structure
        ├── style.css        # Premium glassmorphism styling
        └── app.js           # Frontend logic and API integration
```
