from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.core.database import Base


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign key
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Resume metadata
    filename = Column(String, nullable=False)
    original_filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_size = Column(Integer, nullable=False)
    file_type = Column(String, nullable=False)  # pdf, doc, docx
    
    # Resume content (parsed)
    raw_text = Column(Text, nullable=True)
    
    # Parsed resume sections
    personal_info = Column(JSON, nullable=True)
    # Example structure:
    # {
    #     "name": "John Doe",
    #     "email": "john@example.com",
    #     "phone": "+1234567890",
    #     "location": "San Francisco, CA",
    #     "linkedin": "linkedin.com/in/johndoe",
    #     "github": "github.com/johndoe"
    # }
    
    work_experience = Column(JSON, nullable=True)
    # Example structure:
    # [
    #     {
    #         "company": "Tech Corp",
    #         "position": "Software Engineer",
    #         "start_date": "2020-01",
    #         "end_date": "2023-05",
    #         "description": "Developed web applications...",
    #         "technologies": ["Python", "React", "PostgreSQL"]
    #     }
    # ]
    
    education = Column(JSON, nullable=True)
    # Example structure:
    # [
    #     {
    #         "institution": "University of California",
    #         "degree": "Bachelor of Science",
    #         "field": "Computer Science",
    #         "start_date": "2016-09",
    #         "end_date": "2020-05",
    #         "gpa": "3.8"
    #     }
    # ]
    
    skills = Column(JSON, nullable=True)
    # Example structure:
    # {
    #     "technical": ["Python", "JavaScript", "React", "Node.js", "PostgreSQL"],
    #     "soft": ["Leadership", "Communication", "Problem Solving"],
    #     "languages": ["English", "Spanish"]
    # }
    
    certifications = Column(JSON, nullable=True)
    projects = Column(JSON, nullable=True)
    
    # AI/ML extracted features
    keywords = Column(JSON, nullable=True)  # Extracted keywords
    skill_categories = Column(JSON, nullable=True)  # Categorized skills
    experience_years = Column(Integer, nullable=True)  # Calculated total experience
    
    # Resume settings
    is_primary = Column(Boolean, default=False)  # Primary resume for auto-apply
    is_active = Column(Boolean, default=True)
    
    # Processing status
    is_processed = Column(Boolean, default=False)
    processing_error = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    processed_at = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="resumes")
    applications = relationship("Application", back_populates="resume")
    
    def __repr__(self):
        return f"<Resume(id={self.id}, user_id={self.user_id}, filename='{self.filename}')>"
    
    @property
    def file_size_mb(self) -> float:
        """Return file size in MB"""
        return round(self.file_size / (1024 * 1024), 2)
    
    @property
    def all_skills(self) -> list:
        """Return all skills as a flat list"""
        if not self.skills:
            return []
        
        all_skills = []
        for category, skills in self.skills.items():
            if isinstance(skills, list):
                all_skills.extend(skills)
        
        return list(set(all_skills))  # Remove duplicates
    
    @property
    def total_experience_years(self) -> int:
        """Calculate total years of experience from work history"""
        if not self.work_experience:
            return 0
        
        from datetime import datetime
        total_months = 0
        
        for job in self.work_experience:
            start_date = job.get('start_date')
            end_date = job.get('end_date', datetime.now().strftime('%Y-%m'))
            
            if start_date and end_date:
                try:
                    start = datetime.strptime(start_date, '%Y-%m')
                    end = datetime.strptime(end_date, '%Y-%m')
                    months = (end.year - start.year) * 12 + (end.month - start.month)
                    total_months += months
                except ValueError:
                    continue
        
        return max(0, total_months // 12)
