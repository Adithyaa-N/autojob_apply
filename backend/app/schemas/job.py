from pydantic import BaseModel, validator
from typing import Optional, List, Dict, Any
from datetime import datetime


class JobBase(BaseModel):
    title: str
    company_name: str
    description: str
    location: Optional[str] = None
    employment_type: Optional[str] = None
    experience_level: Optional[str] = None
    industry: Optional[str] = None


class JobCreate(JobBase):
    linkedin_job_id: str
    company_linkedin_id: Optional[str] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    salary_currency: str = "USD"
    application_url: str
    is_easy_apply: bool = False
    application_deadline: Optional[datetime] = None
    posted_date: Optional[datetime] = None
    keywords: Optional[List[str]] = None
    required_skills: Optional[List[str]] = None
    preferred_skills: Optional[List[str]] = None


class JobUpdate(BaseModel):
    title: Optional[str] = None
    company_name: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    employment_type: Optional[str] = None
    experience_level: Optional[str] = None
    industry: Optional[str] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    application_deadline: Optional[datetime] = None
    is_active: Optional[bool] = None
    keywords: Optional[List[str]] = None
    required_skills: Optional[List[str]] = None
    preferred_skills: Optional[List[str]] = None


class JobSearch(BaseModel):
    query: Optional[str] = None
    location: Optional[str] = None
    company: Optional[str] = None
    experience_level: Optional[str] = None
    employment_type: Optional[str] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    is_easy_apply: Optional[bool] = None
    posted_within_days: Optional[int] = None
    keywords: Optional[List[str]] = None
    exclude_applied: bool = True
    limit: int = 50
    offset: int = 0
    
    @validator('limit')
    def validate_limit(cls, v):
        if v > 100:
            raise ValueError('Limit cannot exceed 100')
        return v


class JobResponse(JobBase):
    id: int
    linkedin_job_id: str
    company_linkedin_id: Optional[str] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    salary_currency: str
    application_url: str
    is_easy_apply: bool
    application_deadline: Optional[datetime] = None
    posted_date: Optional[datetime] = None
    scraped_at: datetime
    is_active: bool
    keywords: Optional[List[str]] = None
    required_skills: Optional[List[str]] = None
    preferred_skills: Optional[List[str]] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    # Computed fields
    salary_range_str: Optional[str] = None
    relevance_score: Optional[float] = None
    days_since_posted: Optional[int] = None
    
    class Config:
        from_attributes = True


class JobMatchResult(BaseModel):
    job: JobResponse
    relevance_score: float
    keyword_matches: List[str]
    skill_matches: List[str]
    missing_skills: List[str]
    match_reasons: List[str]
    
    class Config:
        from_attributes = True


class JobStats(BaseModel):
    total_jobs: int
    easy_apply_jobs: int
    jobs_this_week: int
    average_salary: Optional[float] = None
    top_companies: List[Dict[str, Any]]
    top_locations: List[Dict[str, Any]]
    
    class Config:
        from_attributes = True
