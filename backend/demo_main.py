from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import uvicorn

# Simple demo version without complex dependencies
app = FastAPI(
    title="LinkedIn Auto-Apply API Demo",
    description="Demo version of the intelligent job application automation API",
    version="1.0.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Demo data models
class User(BaseModel):
    id: int
    email: str
    full_name: str
    is_verified: bool = True

class Job(BaseModel):
    id: int
    title: str
    company_name: str
    location: str
    description: str
    is_easy_apply: bool = True
    posted_date: str = "2024-01-15"
    relevance_score: float = 0.85

class Application(BaseModel):
    id: int
    job_id: int
    status: str = "submitted"
    applied_at: str = "2024-01-15T10:00:00"
    is_auto_applied: bool = True
    days_since_applied: int = 5

class Stats(BaseModel):
    total_applications: int = 25
    applications_this_week: int = 8
    applications_this_month: int = 25
    success_rate: float = 76.0
    interviews_scheduled: int = 3
    offers_received: int = 1

# Demo data
demo_user = User(id=1, email="demo@example.com", full_name="Demo User")

demo_jobs = [
    Job(
        id=1,
        title="Senior Software Engineer",
        company_name="TechCorp Inc.",
        location="San Francisco, CA",
        description="We are looking for a Senior Software Engineer to join our team. You will be responsible for developing scalable web applications using modern technologies like React, Node.js, and Python. The ideal candidate has 5+ years of experience in full-stack development.",
        relevance_score=0.92
    ),
    Job(
        id=2,
        title="Full Stack Developer",
        company_name="StartupXYZ",
        location="Remote",
        description="Join our fast-growing startup as a Full Stack Developer. Work with cutting-edge technologies including React, Python, and AWS. We offer competitive salary, equity, and flexible work arrangements.",
        relevance_score=0.88
    ),
    Job(
        id=3,
        title="Python Developer",
        company_name="DataTech Solutions",
        location="New York, NY",
        description="Looking for a Python Developer to work on data processing and machine learning projects. Experience with Django, FastAPI, and data science libraries preferred.",
        relevance_score=0.85
    ),
]

demo_applications = [
    Application(id=1, job_id=1, status="interview_scheduled", days_since_applied=3),
    Application(id=2, job_id=2, status="submitted", days_since_applied=5),
    Application(id=3, job_id=3, status="viewed", days_since_applied=7),
]

# API Routes
@app.get("/")
async def root():
    return {
        "message": "LinkedIn Auto-Apply API Demo",
        "version": "1.0.0",
        "docs": "/docs",
        "status": "active"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy", "environment": "demo"}

# Auth endpoints
@app.get("/api/v1/users/me")
async def get_current_user():
    return demo_user

@app.get("/api/v1/users/me/stats")
async def get_user_stats():
    return Stats()

@app.get("/api/v1/users/me/preferences")
async def get_user_preferences():
    return {
        "job_preferences": {
            "job_titles": ["Software Engineer", "Full Stack Developer"],
            "locations": ["San Francisco", "Remote", "New York"],
            "experience_levels": ["mid", "senior"],
            "keywords_include": ["Python", "React", "JavaScript"],
            "keywords_exclude": ["PHP"],
            "salary_range": {"min": 80000, "max": 150000},
            "remote_preference": "hybrid"
        },
        "max_applications_per_day": 50,
        "max_applications_per_hour": 10,
        "auto_apply_enabled": True,
        "email_notifications": True
    }

# Jobs endpoints
@app.get("/api/v1/jobs/search")
async def search_jobs(query: Optional[str] = None, limit: int = 20):
    return demo_jobs[:limit]

@app.get("/api/v1/jobs/recommendations")
async def get_job_recommendations(limit: int = 20):
    return [
        {
            "job": job,
            "relevance_score": job.relevance_score,
            "keyword_matches": ["Python", "React"],
            "skill_matches": ["JavaScript", "FastAPI"],
            "missing_skills": ["AWS"],
            "match_reasons": ["Excellent match for your profile", "Easy Apply available"]
        }
        for job in demo_jobs[:limit]
    ]

# Applications endpoints
@app.get("/api/v1/applications/with-jobs")
async def get_applications_with_jobs(limit: int = 50):
    return [
        {
            **app.dict(),
            "job": next(job for job in demo_jobs if job.id == app.job_id).dict()
        }
        for app in demo_applications[:limit]
    ]

@app.get("/api/v1/applications/stats")
async def get_application_stats():
    return {
        "total_applications": 25,
        "pending_applications": 5,
        "submitted_applications": 15,
        "interview_applications": 3,
        "rejected_applications": 2,
        "success_rate": 76.0,
        "applications_by_status": {
            "submitted": 15,
            "viewed": 5,
            "interview_scheduled": 3,
            "rejected": 2
        },
        "applications_by_month": {"2024-01": 25},
        "top_companies_applied": [
            {"name": "TechCorp Inc.", "count": 5},
            {"name": "StartupXYZ", "count": 3}
        ]
    }

# Automation endpoints
@app.get("/api/v1/automation/monitoring-status")
async def get_monitoring_status():
    return {
        "auto_apply_enabled": True,
        "monitoring_service_running": True,
        "linkedin_connected": True,
        "preferences_configured": True,
        "max_applications_per_day": 50,
        "max_applications_per_hour": 10
    }

@app.get("/api/v1/automation/settings")
async def get_auto_apply_settings():
    return {
        "enabled": True,
        "max_applications_per_day": 50,
        "max_applications_per_hour": 10,
        "minimum_relevance_score": 0.7,
        "use_ai_cover_letter": True,
        "apply_to_easy_apply_only": True,
        "exclude_companies": [],
        "required_keywords": [],
        "excluded_keywords": []
    }

@app.post("/api/v1/automation/start-monitoring")
async def start_monitoring():
    return {
        "message": "Job monitoring started successfully",
        "status": "active"
    }

@app.post("/api/v1/automation/stop-monitoring")
async def stop_monitoring():
    return {
        "message": "Job monitoring stopped successfully",
        "status": "inactive"
    }

@app.post("/api/v1/automation/apply-to-job/{job_id}")
async def apply_to_job(job_id: int):
    return {
        "message": f"Application process started for job {job_id}",
        "job_id": job_id,
        "status": "success"
    }

# Resumes endpoints
@app.get("/api/v1/resumes/")
async def get_resumes():
    return [
        {
            "id": 1,
            "filename": "resume_2024.pdf",
            "original_filename": "John_Doe_Resume_2024.pdf",
            "file_size": 1024000,
            "file_type": "pdf",
            "is_primary": True,
            "is_processed": True,
            "created_at": "2024-01-01T10:00:00",
            "file_size_mb": 1.0,
            "all_skills": ["Python", "JavaScript", "React", "FastAPI", "SQL"],
            "total_experience_years": 5
        }
    ]

if __name__ == "__main__":
    print("🚀 Starting LinkedIn Auto-Apply Demo API...")
    print("📖 API Documentation: http://localhost:8000/docs")
    print("🌐 Frontend should be available at: http://localhost:3000")
    
    uvicorn.run(
        "demo_main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
