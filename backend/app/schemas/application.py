from pydantic import BaseModel, validator
from typing import Optional, List
from datetime import datetime
from app.models.application import ApplicationStatus


class ApplicationBase(BaseModel):
    cover_letter: Optional[str] = None
    custom_message: Optional[str] = None


class ApplicationCreate(ApplicationBase):
    job_id: int
    resume_id: Optional[int] = None
    
    @validator('cover_letter')
    def validate_cover_letter(cls, v):
        if v and len(v) > 2000:
            raise ValueError('Cover letter cannot exceed 2000 characters')
        return v


class ApplicationUpdate(BaseModel):
    status: Optional[ApplicationStatus] = None
    cover_letter: Optional[str] = None
    custom_message: Optional[str] = None
    response_received_at: Optional[datetime] = None
    response_type: Optional[str] = None
    response_content: Optional[str] = None
    interview_scheduled_at: Optional[datetime] = None
    interview_completed_at: Optional[datetime] = None
    interview_feedback: Optional[str] = None
    interview_round: Optional[int] = None
    offer_received_at: Optional[datetime] = None
    offer_salary: Optional[int] = None
    offer_details: Optional[str] = None
    offer_deadline: Optional[datetime] = None


class ApplicationResponse(ApplicationBase):
    id: int
    user_id: int
    job_id: int
    resume_id: Optional[int] = None
    status: ApplicationStatus
    applied_at: Optional[datetime] = None
    relevance_score: Optional[float] = None
    keyword_match_score: Optional[float] = None
    skill_match_score: Optional[float] = None
    linkedin_application_id: Optional[str] = None
    application_url: Optional[str] = None
    response_received_at: Optional[datetime] = None
    response_type: Optional[str] = None
    response_content: Optional[str] = None
    interview_scheduled_at: Optional[datetime] = None
    interview_completed_at: Optional[datetime] = None
    interview_feedback: Optional[str] = None
    interview_round: int
    offer_received_at: Optional[datetime] = None
    offer_salary: Optional[int] = None
    offer_details: Optional[str] = None
    offer_deadline: Optional[datetime] = None
    error_message: Optional[str] = None
    retry_count: int
    is_auto_applied: bool
    auto_apply_attempted_at: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    # Computed fields
    is_successful: bool
    is_in_progress: bool
    days_since_applied: int
    
    class Config:
        from_attributes = True


class ApplicationWithJob(ApplicationResponse):
    job: dict  # JobResponse
    
    class Config:
        from_attributes = True


class ApplicationStats(BaseModel):
    total_applications: int
    pending_applications: int
    submitted_applications: int
    interview_applications: int
    rejected_applications: int
    success_rate: float
    average_response_time_days: Optional[float] = None
    applications_by_status: dict
    applications_by_month: dict
    top_companies_applied: List[dict]
    
    class Config:
        from_attributes = True


class BulkApplicationRequest(BaseModel):
    job_ids: List[int]
    cover_letter_template: Optional[str] = None
    custom_message: Optional[str] = None
    resume_id: Optional[int] = None
    
    @validator('job_ids')
    def validate_job_ids(cls, v):
        if len(v) > 50:
            raise ValueError('Cannot apply to more than 50 jobs at once')
        return v


class AutoApplySettings(BaseModel):
    enabled: bool = False
    max_applications_per_day: int = 50
    max_applications_per_hour: int = 10
    minimum_relevance_score: float = 0.7
    use_ai_cover_letter: bool = True
    apply_to_easy_apply_only: bool = True
    exclude_companies: List[str] = []
    required_keywords: List[str] = []
    excluded_keywords: List[str] = []
