from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=True)  # Nullable for OAuth users
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    
    # LinkedIn OAuth fields
    linkedin_id = Column(String, unique=True, nullable=True)
    linkedin_access_token = Column(Text, nullable=True)  # Encrypted
    linkedin_refresh_token = Column(Text, nullable=True)  # Encrypted
    linkedin_token_expires_at = Column(DateTime, nullable=True)
    
    # Profile information
    profile_picture_url = Column(String, nullable=True)
    headline = Column(String, nullable=True)
    location = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    
    # Job search preferences
    job_preferences = Column(JSON, nullable=True)  # Store as JSON
    # Example structure:
    # {
    #     "job_titles": ["Software Engineer", "Full Stack Developer"],
    #     "locations": ["San Francisco", "Remote"],
    #     "experience_levels": ["mid", "senior"],
    #     "keywords_include": ["python", "react"],
    #     "keywords_exclude": ["php"],
    #     "company_preferences": {
    #         "include": ["Google", "Microsoft"],
    #         "exclude": ["Facebook"]
    #     },
    #     "salary_range": {"min": 80000, "max": 150000},
    #     "remote_preference": "hybrid"
    # }
    
    # Application settings
    max_applications_per_day = Column(Integer, default=50)
    max_applications_per_hour = Column(Integer, default=10)
    auto_apply_enabled = Column(Boolean, default=False)
    
    # Notification preferences
    email_notifications = Column(Boolean, default=True)
    notification_preferences = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    resumes = relationship("Resume", back_populates="user", cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}', full_name='{self.full_name}')>"
