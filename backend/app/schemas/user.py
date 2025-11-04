from pydantic import BaseModel, EmailStr, validator
from typing import Optional, Dict, Any, List
from datetime import datetime


class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    headline: Optional[str] = None
    location: Optional[str] = None
    phone: Optional[str] = None


class UserCreate(UserBase):
    password: Optional[str] = None  # Optional for OAuth users
    
    @validator('password')
    def validate_password(cls, v, values):
        if not v and not values.get('linkedin_id'):
            raise ValueError('Password is required for non-OAuth users')
        if v and len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    headline: Optional[str] = None
    location: Optional[str] = None
    phone: Optional[str] = None
    job_preferences: Optional[Dict[str, Any]] = None
    max_applications_per_day: Optional[int] = None
    max_applications_per_hour: Optional[int] = None
    auto_apply_enabled: Optional[bool] = None
    email_notifications: Optional[bool] = None
    notification_preferences: Optional[Dict[str, Any]] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class JobPreferences(BaseModel):
    job_titles: List[str] = []
    locations: List[str] = []
    experience_levels: List[str] = []
    keywords_include: List[str] = []
    keywords_exclude: List[str] = []
    company_preferences: Dict[str, List[str]] = {"include": [], "exclude": []}
    salary_range: Dict[str, int] = {"min": 0, "max": 999999}
    remote_preference: str = "any"  # any, remote, onsite, hybrid


class UserResponse(UserBase):
    id: int
    is_active: bool
    is_verified: bool
    linkedin_id: Optional[str] = None
    profile_picture_url: Optional[str] = None
    job_preferences: Optional[Dict[str, Any]] = None
    max_applications_per_day: int
    max_applications_per_hour: int
    auto_apply_enabled: bool
    email_notifications: bool
    notification_preferences: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    last_login: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class UserStats(BaseModel):
    total_applications: int
    applications_this_week: int
    applications_this_month: int
    success_rate: float
    interviews_scheduled: int
    offers_received: int
    
    class Config:
        from_attributes = True
