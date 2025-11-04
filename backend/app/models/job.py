from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.core.database import Base


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    
    # LinkedIn job information
    linkedin_job_id = Column(String, unique=True, index=True, nullable=False)
    title = Column(String, nullable=False, index=True)
    company_name = Column(String, nullable=False, index=True)
    company_linkedin_id = Column(String, nullable=True)
    
    # Job details
    description = Column(Text, nullable=False)
    location = Column(String, nullable=True)
    employment_type = Column(String, nullable=True)  # full-time, part-time, contract, etc.
    experience_level = Column(String, nullable=True)  # entry, mid, senior, executive
    industry = Column(String, nullable=True)
    
    # Salary information
    salary_min = Column(Integer, nullable=True)
    salary_max = Column(Integer, nullable=True)
    salary_currency = Column(String, default="USD")
    
    # Application details
    application_url = Column(String, nullable=False)
    is_easy_apply = Column(Boolean, default=False)
    application_deadline = Column(DateTime, nullable=True)
    
    # Job metadata
    posted_date = Column(DateTime, nullable=True)
    scraped_at = Column(DateTime(timezone=True), server_default=func.now())
    is_active = Column(Boolean, default=True)
    
    # AI/ML features
    keywords = Column(JSON, nullable=True)  # Extracted keywords from description
    required_skills = Column(JSON, nullable=True)  # Parsed required skills
    preferred_skills = Column(JSON, nullable=True)  # Parsed preferred skills
    
    # Job matching scores (computed against user profiles)
    # This will be computed dynamically, but we can cache results
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    applications = relationship("Application", back_populates="job", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Job(id={self.id}, title='{self.title}', company='{self.company_name}')>"
    
    @property
    def salary_range_str(self) -> str:
        """Return formatted salary range string"""
        if self.salary_min and self.salary_max:
            return f"{self.salary_currency} {self.salary_min:,} - {self.salary_max:,}"
        elif self.salary_min:
            return f"{self.salary_currency} {self.salary_min:,}+"
        elif self.salary_max:
            return f"Up to {self.salary_currency} {self.salary_max:,}"
        return "Salary not specified"
