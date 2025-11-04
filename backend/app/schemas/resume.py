from pydantic import BaseModel, validator
from typing import Optional, List, Dict, Any
from datetime import datetime


class ResumeBase(BaseModel):
    filename: str
    is_primary: bool = False


class ResumeCreate(ResumeBase):
    original_filename: str
    file_path: str
    file_size: int
    file_type: str


class ResumeUpdate(BaseModel):
    filename: Optional[str] = None
    is_primary: Optional[bool] = None
    is_active: Optional[bool] = None
    personal_info: Optional[Dict[str, Any]] = None
    work_experience: Optional[List[Dict[str, Any]]] = None
    education: Optional[List[Dict[str, Any]]] = None
    skills: Optional[Dict[str, List[str]]] = None
    certifications: Optional[List[Dict[str, Any]]] = None
    projects: Optional[List[Dict[str, Any]]] = None


class ResumeResponse(ResumeBase):
    id: int
    user_id: int
    original_filename: str
    file_path: str
    file_size: int
    file_type: str
    raw_text: Optional[str] = None
    personal_info: Optional[Dict[str, Any]] = None
    work_experience: Optional[List[Dict[str, Any]]] = None
    education: Optional[List[Dict[str, Any]]] = None
    skills: Optional[Dict[str, List[str]]] = None
    certifications: Optional[List[Dict[str, Any]]] = None
    projects: Optional[List[Dict[str, Any]]] = None
    keywords: Optional[List[str]] = None
    skill_categories: Optional[Dict[str, List[str]]] = None
    experience_years: Optional[int] = None
    is_active: bool
    is_processed: bool
    processing_error: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    processed_at: Optional[datetime] = None
    
    # Computed fields
    file_size_mb: float
    all_skills: List[str]
    total_experience_years: int
    
    class Config:
        from_attributes = True


class ResumeAnalysis(BaseModel):
    resume_id: int
    total_experience_years: int
    skill_count: int
    education_level: str
    certifications_count: int
    projects_count: int
    keywords: List[str]
    strengths: List[str]
    suggestions: List[str]
    ats_score: float  # ATS (Applicant Tracking System) compatibility score
    
    class Config:
        from_attributes = True


class ResumeUpload(BaseModel):
    file_data: bytes
    filename: str
    content_type: str
    
    @validator('filename')
    def validate_filename(cls, v):
        allowed_extensions = ['.pdf', '.doc', '.docx']
        if not any(v.lower().endswith(ext) for ext in allowed_extensions):
            raise ValueError(f'File type not supported. Allowed: {", ".join(allowed_extensions)}')
        return v
    
    @validator('file_data')
    def validate_file_size(cls, v):
        max_size = 10 * 1024 * 1024  # 10MB
        if len(v) > max_size:
            raise ValueError('File size cannot exceed 10MB')
        return v


class PersonalInfo(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None
    website: Optional[str] = None


class WorkExperience(BaseModel):
    company: str
    position: str
    start_date: str  # YYYY-MM format
    end_date: Optional[str] = None  # YYYY-MM format or "Present"
    description: Optional[str] = None
    technologies: Optional[List[str]] = None
    achievements: Optional[List[str]] = None


class Education(BaseModel):
    institution: str
    degree: str
    field: str
    start_date: str  # YYYY-MM format
    end_date: str  # YYYY-MM format
    gpa: Optional[str] = None
    honors: Optional[List[str]] = None


class Skills(BaseModel):
    technical: List[str] = []
    soft: List[str] = []
    languages: List[str] = []
    frameworks: List[str] = []
    tools: List[str] = []


class Certification(BaseModel):
    name: str
    issuer: str
    issue_date: str  # YYYY-MM format
    expiry_date: Optional[str] = None  # YYYY-MM format
    credential_id: Optional[str] = None
    url: Optional[str] = None


class Project(BaseModel):
    name: str
    description: str
    technologies: List[str]
    start_date: Optional[str] = None  # YYYY-MM format
    end_date: Optional[str] = None  # YYYY-MM format
    url: Optional[str] = None
    github_url: Optional[str] = None
