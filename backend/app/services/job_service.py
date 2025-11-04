from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import logging

from app.models.job import Job
from app.schemas.job import JobCreate, JobUpdate, JobSearch

logger = logging.getLogger(__name__)


class JobService:
    def __init__(self, db: Session):
        self.db = db

    def get_job_by_id(self, job_id: int) -> Optional[Job]:
        """Get job by ID"""
        return self.db.query(Job).filter(Job.id == job_id).first()

    def get_job_by_linkedin_id(self, linkedin_job_id: str) -> Optional[Job]:
        """Get job by LinkedIn job ID"""
        return self.db.query(Job).filter(Job.linkedin_job_id == linkedin_job_id).first()

    def create_job(self, job_data: Dict[str, Any]) -> Job:
        """Create a new job"""
        job = Job(**job_data)
        
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        
        logger.info(f"Created new job: {job.title} at {job.company_name}")
        return job

    def update_job(self, job_id: int, update_data: Dict[str, Any]) -> Optional[Job]:
        """Update job data"""
        job = self.get_job_by_id(job_id)
        
        if not job:
            return None
        
        for field, value in update_data.items():
            if hasattr(job, field):
                setattr(job, field, value)
        
        job.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(job)
        
        logger.info(f"Updated job {job_id}")
        return job

    def search_jobs(self, search_params: JobSearch, user_id: Optional[int] = None) -> List[Job]:
        """Search jobs based on criteria"""
        query = self.db.query(Job).filter(Job.is_active == True)
        
        # Text search in title and description
        if search_params.query:
            search_term = f"%{search_params.query}%"
            query = query.filter(
                or_(
                    Job.title.ilike(search_term),
                    Job.description.ilike(search_term),
                    Job.company_name.ilike(search_term)
                )
            )
        
        # Location filter
        if search_params.location:
            location_term = f"%{search_params.location}%"
            query = query.filter(Job.location.ilike(location_term))
        
        # Company filter
        if search_params.company:
            company_term = f"%{search_params.company}%"
            query = query.filter(Job.company_name.ilike(company_term))
        
        # Experience level filter
        if search_params.experience_level:
            query = query.filter(Job.experience_level == search_params.experience_level)
        
        # Employment type filter
        if search_params.employment_type:
            query = query.filter(Job.employment_type == search_params.employment_type)
        
        # Salary range filter
        if search_params.salary_min:
            query = query.filter(
                or_(
                    Job.salary_min >= search_params.salary_min,
                    Job.salary_max >= search_params.salary_min
                )
            )
        
        if search_params.salary_max:
            query = query.filter(
                or_(
                    Job.salary_min <= search_params.salary_max,
                    Job.salary_max <= search_params.salary_max
                )
            )
        
        # Easy Apply filter
        if search_params.is_easy_apply is not None:
            query = query.filter(Job.is_easy_apply == search_params.is_easy_apply)
        
        # Posted within days filter
        if search_params.posted_within_days:
            cutoff_date = datetime.utcnow() - timedelta(days=search_params.posted_within_days)
            query = query.filter(Job.posted_date >= cutoff_date)
        
        # Keywords filter
        if search_params.keywords:
            for keyword in search_params.keywords:
                keyword_term = f"%{keyword}%"
                query = query.filter(
                    or_(
                        Job.title.ilike(keyword_term),
                        Job.description.ilike(keyword_term),
                        Job.keywords.contains([keyword])
                    )
                )
        
        # Exclude already applied jobs
        if search_params.exclude_applied and user_id:
            from app.models.application import Application
            applied_job_ids = self.db.query(Application.job_id).filter(
                Application.user_id == user_id
            ).subquery()
            
            query = query.filter(~Job.id.in_(applied_job_ids))
        
        # Order by posted date (newest first)
        query = query.order_by(desc(Job.posted_date))
        
        # Apply pagination
        query = query.offset(search_params.offset).limit(search_params.limit)
        
        return query.all()

    def get_jobs_for_user_preferences(self, user_preferences: Dict[str, Any], user_id: int) -> List[Job]:
        """Get jobs matching user preferences"""
        query = self.db.query(Job).filter(Job.is_active == True)
        
        # Job titles
        if user_preferences.get("job_titles"):
            title_filters = []
            for title in user_preferences["job_titles"]:
                title_filters.append(Job.title.ilike(f"%{title}%"))
            query = query.filter(or_(*title_filters))
        
        # Locations
        if user_preferences.get("locations"):
            location_filters = []
            for location in user_preferences["locations"]:
                if location.lower() == "remote":
                    location_filters.append(Job.location.ilike("%remote%"))
                else:
                    location_filters.append(Job.location.ilike(f"%{location}%"))
            query = query.filter(or_(*location_filters))
        
        # Experience levels
        if user_preferences.get("experience_levels"):
            query = query.filter(Job.experience_level.in_(user_preferences["experience_levels"]))
        
        # Keywords to include
        if user_preferences.get("keywords_include"):
            for keyword in user_preferences["keywords_include"]:
                keyword_term = f"%{keyword}%"
                query = query.filter(
                    or_(
                        Job.title.ilike(keyword_term),
                        Job.description.ilike(keyword_term)
                    )
                )
        
        # Keywords to exclude
        if user_preferences.get("keywords_exclude"):
            for keyword in user_preferences["keywords_exclude"]:
                keyword_term = f"%{keyword}%"
                query = query.filter(
                    and_(
                        ~Job.title.ilike(keyword_term),
                        ~Job.description.ilike(keyword_term)
                    )
                )
        
        # Company preferences
        company_prefs = user_preferences.get("company_preferences", {})
        
        # Include specific companies
        if company_prefs.get("include"):
            include_filters = []
            for company in company_prefs["include"]:
                include_filters.append(Job.company_name.ilike(f"%{company}%"))
            query = query.filter(or_(*include_filters))
        
        # Exclude specific companies
        if company_prefs.get("exclude"):
            for company in company_prefs["exclude"]:
                query = query.filter(~Job.company_name.ilike(f"%{company}%"))
        
        # Salary range
        salary_range = user_preferences.get("salary_range", {})
        if salary_range.get("min"):
            query = query.filter(
                or_(
                    Job.salary_min >= salary_range["min"],
                    Job.salary_max >= salary_range["min"]
                )
            )
        
        if salary_range.get("max"):
            query = query.filter(
                or_(
                    Job.salary_min <= salary_range["max"],
                    Job.salary_max <= salary_range["max"]
                )
            )
        
        # Remote preference
        remote_pref = user_preferences.get("remote_preference", "any")
        if remote_pref == "remote":
            query = query.filter(Job.location.ilike("%remote%"))
        elif remote_pref == "onsite":
            query = query.filter(~Job.location.ilike("%remote%"))
        # "hybrid" and "any" don't add filters
        
        # Only Easy Apply jobs if specified
        if user_preferences.get("apply_to_easy_apply_only", True):
            query = query.filter(Job.is_easy_apply == True)
        
        # Exclude already applied jobs
        from app.models.application import Application
        applied_job_ids = self.db.query(Application.job_id).filter(
            Application.user_id == user_id
        ).subquery()
        
        query = query.filter(~Job.id.in_(applied_job_ids))
        
        # Only recent jobs (last 7 days)
        cutoff_date = datetime.utcnow() - timedelta(days=7)
        query = query.filter(Job.posted_date >= cutoff_date)
        
        # Order by posted date (newest first)
        query = query.order_by(desc(Job.posted_date))
        
        # Limit results
        query = query.limit(50)
        
        return query.all()

    def get_trending_jobs(self, limit: int = 20) -> List[Job]:
        """Get trending/popular jobs"""
        # For now, just return recent Easy Apply jobs
        # In the future, this could be based on application rates, views, etc.
        
        cutoff_date = datetime.utcnow() - timedelta(days=3)
        
        return self.db.query(Job).filter(
            and_(
                Job.is_active == True,
                Job.is_easy_apply == True,
                Job.posted_date >= cutoff_date
            )
        ).order_by(desc(Job.posted_date)).limit(limit).all()

    def get_job_stats(self) -> Dict[str, Any]:
        """Get job statistics"""
        total_jobs = self.db.query(Job).filter(Job.is_active == True).count()
        easy_apply_jobs = self.db.query(Job).filter(
            and_(Job.is_active == True, Job.is_easy_apply == True)
        ).count()
        
        # Jobs this week
        week_ago = datetime.utcnow() - timedelta(days=7)
        jobs_this_week = self.db.query(Job).filter(
            and_(
                Job.is_active == True,
                Job.posted_date >= week_ago
            )
        ).count()
        
        # Average salary (where available)
        from sqlalchemy import func
        avg_salary_result = self.db.query(
            func.avg((Job.salary_min + Job.salary_max) / 2)
        ).filter(
            and_(
                Job.salary_min.isnot(None),
                Job.salary_max.isnot(None)
            )
        ).scalar()
        
        average_salary = float(avg_salary_result) if avg_salary_result else None
        
        # Top companies
        top_companies = self.db.query(
            Job.company_name,
            func.count(Job.id).label('job_count')
        ).filter(Job.is_active == True).group_by(
            Job.company_name
        ).order_by(desc('job_count')).limit(10).all()
        
        # Top locations
        top_locations = self.db.query(
            Job.location,
            func.count(Job.id).label('job_count')
        ).filter(
            and_(Job.is_active == True, Job.location.isnot(None))
        ).group_by(Job.location).order_by(desc('job_count')).limit(10).all()
        
        return {
            "total_jobs": total_jobs,
            "easy_apply_jobs": easy_apply_jobs,
            "jobs_this_week": jobs_this_week,
            "average_salary": average_salary,
            "top_companies": [{"name": name, "count": count} for name, count in top_companies],
            "top_locations": [{"name": name, "count": count} for name, count in top_locations]
        }

    def delete_job(self, job_id: int) -> bool:
        """Delete a job (soft delete by setting inactive)"""
        job = self.get_job_by_id(job_id)
        
        if not job:
            return False
        
        job.is_active = False
        job.updated_at = datetime.utcnow()
        
        self.db.commit()
        
        logger.info(f"Deleted job {job_id}")
        return True

    def cleanup_old_jobs(self, days_old: int = 30):
        """Clean up old inactive jobs"""
        cutoff_date = datetime.utcnow() - timedelta(days=days_old)
        
        old_jobs = self.db.query(Job).filter(
            and_(
                Job.is_active == False,
                Job.updated_at < cutoff_date
            )
        ).all()
        
        for job in old_jobs:
            self.db.delete(job)
        
        self.db.commit()
        
        logger.info(f"Cleaned up {len(old_jobs)} old jobs")
        return len(old_jobs)
