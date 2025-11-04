from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float, ForeignKey, Enum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from app.core.database import Base


class ApplicationStatus(str, enum.Enum):
    PENDING = "pending"
    SUBMITTED = "submitted"
    VIEWED = "viewed"
    UNDER_REVIEW = "under_review"
    INTERVIEW_SCHEDULED = "interview_scheduled"
    INTERVIEW_COMPLETED = "interview_completed"
    REJECTED = "rejected"
    OFFER_RECEIVED = "offer_received"
    ACCEPTED = "accepted"
    WITHDRAWN = "withdrawn"
    ERROR = "error"


class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign keys
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    resume_id = Column(Integer, ForeignKey("resumes.id"), nullable=True)
    
    # Application details
    status = Column(Enum(ApplicationStatus), default=ApplicationStatus.PENDING, index=True)
    applied_at = Column(DateTime(timezone=True), nullable=True)
    
    # Application data
    cover_letter = Column(Text, nullable=True)
    custom_message = Column(Text, nullable=True)
    
    # AI matching scores
    relevance_score = Column(Float, nullable=True)  # 0.0 to 1.0
    keyword_match_score = Column(Float, nullable=True)
    skill_match_score = Column(Float, nullable=True)
    
    # Application tracking
    linkedin_application_id = Column(String, nullable=True)
    application_url = Column(String, nullable=True)
    
    # Response tracking
    response_received_at = Column(DateTime, nullable=True)
    response_type = Column(String, nullable=True)  # email, linkedin_message, phone_call
    response_content = Column(Text, nullable=True)
    
    # Interview tracking
    interview_scheduled_at = Column(DateTime, nullable=True)
    interview_completed_at = Column(DateTime, nullable=True)
    interview_feedback = Column(Text, nullable=True)
    interview_round = Column(Integer, default=1)
    
    # Offer tracking
    offer_received_at = Column(DateTime, nullable=True)
    offer_salary = Column(Integer, nullable=True)
    offer_details = Column(Text, nullable=True)
    offer_deadline = Column(DateTime, nullable=True)
    
    # Error handling
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    
    # Automation flags
    is_auto_applied = Column(Boolean, default=False)
    auto_apply_attempted_at = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="applications")
    job = relationship("Job", back_populates="applications")
    resume = relationship("Resume", back_populates="applications")
    
    def __repr__(self):
        return f"<Application(id={self.id}, user_id={self.user_id}, job_id={self.job_id}, status='{self.status}')>"
    
    @property
    def is_successful(self) -> bool:
        """Check if application was successful (not rejected or error)"""
        return self.status not in [ApplicationStatus.REJECTED, ApplicationStatus.ERROR, ApplicationStatus.WITHDRAWN]
    
    @property
    def is_in_progress(self) -> bool:
        """Check if application is still in progress"""
        return self.status in [
            ApplicationStatus.PENDING,
            ApplicationStatus.SUBMITTED,
            ApplicationStatus.VIEWED,
            ApplicationStatus.UNDER_REVIEW,
            ApplicationStatus.INTERVIEW_SCHEDULED,
            ApplicationStatus.INTERVIEW_COMPLETED
        ]
    
    @property
    def days_since_applied(self) -> int:
        """Calculate days since application was submitted"""
        if not self.applied_at:
            return 0
        from datetime import datetime
        return (datetime.utcnow() - self.applied_at).days
