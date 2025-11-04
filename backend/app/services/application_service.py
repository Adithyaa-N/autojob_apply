from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import logging

from app.models.application import Application, ApplicationStatus
from app.models.job import Job
from app.models.user import User
from app.schemas.application import ApplicationCreate, ApplicationUpdate

logger = logging.getLogger(__name__)


class ApplicationService:
    def __init__(self, db: Session):
        self.db = db

    def get_application_by_id(self, application_id: int) -> Optional[Application]:
        """Get application by ID"""
        return self.db.query(Application).filter(Application.id == application_id).first()

    def create_application(self, user_id: int, application_data: ApplicationCreate) -> Application:
        """Create a new application"""
        application = Application(
            user_id=user_id,
            **application_data.dict()
        )
        
        self.db.add(application)
        self.db.commit()
        self.db.refresh(application)
        
        logger.info(f"Created application {application.id} for user {user_id}")
        return application

    def update_application(self, application_id: int, update_data: Dict[str, Any]) -> Optional[Application]:
        """Update application data"""
        application = self.get_application_by_id(application_id)
        
        if not application:
            return None
        
        for field, value in update_data.items():
            if hasattr(application, field):
                setattr(application, field, value)
        
        application.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(application)
        
        logger.info(f"Updated application {application_id}")
        return application

    def get_user_applications(
        self, 
        user_id: int, 
        status: Optional[ApplicationStatus] = None,
        auto_applied_only: bool = False,
        limit: int = 50,
        offset: int = 0
    ) -> List[Application]:
        """Get applications for a user"""
        query = self.db.query(Application).filter(Application.user_id == user_id)
        
        if status:
            query = query.filter(Application.status == status)
        
        if auto_applied_only:
            query = query.filter(Application.is_auto_applied == True)
        
        query = query.order_by(desc(Application.created_at))
        query = query.offset(offset).limit(limit)
        
        return query.all()

    def get_applications_with_jobs(self, user_id: int, limit: int = 50) -> List[Dict[str, Any]]:
        """Get applications with job details"""
        applications = self.db.query(Application, Job).join(
            Job, Application.job_id == Job.id
        ).filter(Application.user_id == user_id).order_by(
            desc(Application.created_at)
        ).limit(limit).all()
        
        result = []
        for application, job in applications:
            result.append({
                "application": application,
                "job": job
            })
        
        return result

    def get_user_stats(self, user_id: int) -> Dict[str, Any]:
        """Get user application statistics"""
        # Total applications
        total_applications = self.db.query(Application).filter(
            Application.user_id == user_id
        ).count()
        
        # Applications this week
        week_ago = datetime.utcnow() - timedelta(days=7)
        applications_this_week = self.db.query(Application).filter(
            and_(
                Application.user_id == user_id,
                Application.created_at >= week_ago
            )
        ).count()
        
        # Applications this month
        month_ago = datetime.utcnow() - timedelta(days=30)
        applications_this_month = self.db.query(Application).filter(
            and_(
                Application.user_id == user_id,
                Application.created_at >= month_ago
            )
        ).count()
        
        # Success rate (not rejected or error)
        successful_applications = self.db.query(Application).filter(
            and_(
                Application.user_id == user_id,
                ~Application.status.in_([ApplicationStatus.REJECTED, ApplicationStatus.ERROR])
            )
        ).count()
        
        success_rate = (successful_applications / total_applications * 100) if total_applications > 0 else 0
        
        # Interviews scheduled
        interviews_scheduled = self.db.query(Application).filter(
            and_(
                Application.user_id == user_id,
                Application.status.in_([
                    ApplicationStatus.INTERVIEW_SCHEDULED,
                    ApplicationStatus.INTERVIEW_COMPLETED
                ])
            )
        ).count()
        
        # Offers received
        offers_received = self.db.query(Application).filter(
            and_(
                Application.user_id == user_id,
                Application.status.in_([
                    ApplicationStatus.OFFER_RECEIVED,
                    ApplicationStatus.ACCEPTED
                ])
            )
        ).count()
        
        return {
            "total_applications": total_applications,
            "applications_this_week": applications_this_week,
            "applications_this_month": applications_this_month,
            "success_rate": round(success_rate, 2),
            "interviews_scheduled": interviews_scheduled,
            "offers_received": offers_received
        }

    def get_auto_apply_stats(self, user_id: int) -> Dict[str, Any]:
        """Get auto-apply specific statistics"""
        # Auto applications
        auto_applications = self.db.query(Application).filter(
            and_(
                Application.user_id == user_id,
                Application.is_auto_applied == True
            )
        ).count()
        
        # Auto applications this week
        week_ago = datetime.utcnow() - timedelta(days=7)
        auto_applications_this_week = self.db.query(Application).filter(
            and_(
                Application.user_id == user_id,
                Application.is_auto_applied == True,
                Application.created_at >= week_ago
            )
        ).count()
        
        # Success rate for auto applications
        successful_auto_applications = self.db.query(Application).filter(
            and_(
                Application.user_id == user_id,
                Application.is_auto_applied == True,
                ~Application.status.in_([ApplicationStatus.REJECTED, ApplicationStatus.ERROR])
            )
        ).count()
        
        auto_success_rate = (successful_auto_applications / auto_applications * 100) if auto_applications > 0 else 0
        
        # Average relevance score
        avg_relevance_score = self.db.query(
            func.avg(Application.relevance_score)
        ).filter(
            and_(
                Application.user_id == user_id,
                Application.is_auto_applied == True,
                Application.relevance_score.isnot(None)
            )
        ).scalar()
        
        # Applications by status
        status_counts = self.db.query(
            Application.status,
            func.count(Application.id).label('count')
        ).filter(
            and_(
                Application.user_id == user_id,
                Application.is_auto_applied == True
            )
        ).group_by(Application.status).all()
        
        applications_by_status = {status.value: count for status, count in status_counts}
        
        # Top companies applied to
        top_companies = self.db.query(
            Job.company_name,
            func.count(Application.id).label('count')
        ).join(Job, Application.job_id == Job.id).filter(
            and_(
                Application.user_id == user_id,
                Application.is_auto_applied == True
            )
        ).group_by(Job.company_name).order_by(desc('count')).limit(5).all()
        
        return {
            "auto_applications": auto_applications,
            "auto_applications_this_week": auto_applications_this_week,
            "auto_success_rate": round(auto_success_rate, 2),
            "average_relevance_score": round(float(avg_relevance_score), 2) if avg_relevance_score else 0,
            "applications_by_status": applications_by_status,
            "top_companies_applied": [{"name": name, "count": count} for name, count in top_companies]
        }

    def get_application_analytics(self, user_id: int, days: int = 30) -> Dict[str, Any]:
        """Get detailed application analytics"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # Applications over time (daily)
        daily_applications = self.db.query(
            func.date(Application.created_at).label('date'),
            func.count(Application.id).label('count')
        ).filter(
            and_(
                Application.user_id == user_id,
                Application.created_at >= cutoff_date
            )
        ).group_by(func.date(Application.created_at)).order_by('date').all()
        
        # Response rate over time
        response_rate_data = []
        for date, count in daily_applications:
            responses = self.db.query(Application).filter(
                and_(
                    Application.user_id == user_id,
                    func.date(Application.created_at) == date,
                    Application.response_received_at.isnot(None)
                )
            ).count()
            
            response_rate = (responses / count * 100) if count > 0 else 0
            response_rate_data.append({
                "date": date.isoformat(),
                "applications": count,
                "responses": responses,
                "response_rate": round(response_rate, 2)
            })
        
        # Average response time
        avg_response_time = self.db.query(
            func.avg(
                func.extract('epoch', Application.response_received_at - Application.applied_at) / 86400
            )
        ).filter(
            and_(
                Application.user_id == user_id,
                Application.applied_at.isnot(None),
                Application.response_received_at.isnot(None),
                Application.created_at >= cutoff_date
            )
        ).scalar()
        
        return {
            "period_days": days,
            "daily_applications": response_rate_data,
            "average_response_time_days": round(float(avg_response_time), 1) if avg_response_time else None
        }

    def update_application_status(
        self, 
        application_id: int, 
        status: ApplicationStatus,
        additional_data: Optional[Dict[str, Any]] = None
    ) -> Optional[Application]:
        """Update application status with additional data"""
        application = self.get_application_by_id(application_id)
        
        if not application:
            return None
        
        application.status = status
        
        # Update additional fields based on status
        if status == ApplicationStatus.SUBMITTED and not application.applied_at:
            application.applied_at = datetime.utcnow()
        
        if additional_data:
            for field, value in additional_data.items():
                if hasattr(application, field):
                    setattr(application, field, value)
        
        application.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(application)
        
        logger.info(f"Updated application {application_id} status to {status}")
        return application

    def bulk_update_applications(
        self, 
        user_id: int, 
        application_ids: List[int], 
        update_data: Dict[str, Any]
    ) -> int:
        """Bulk update multiple applications"""
        updated_count = self.db.query(Application).filter(
            and_(
                Application.id.in_(application_ids),
                Application.user_id == user_id
            )
        ).update(update_data, synchronize_session=False)
        
        self.db.commit()
        
        logger.info(f"Bulk updated {updated_count} applications for user {user_id}")
        return updated_count

    def delete_application(self, application_id: int, user_id: int) -> bool:
        """Delete an application"""
        application = self.db.query(Application).filter(
            and_(
                Application.id == application_id,
                Application.user_id == user_id
            )
        ).first()
        
        if not application:
            return False
        
        self.db.delete(application)
        self.db.commit()
        
        logger.info(f"Deleted application {application_id}")
        return True

    def get_applications_needing_followup(self, user_id: int, days_since_applied: int = 7) -> List[Application]:
        """Get applications that might need follow-up"""
        cutoff_date = datetime.utcnow() - timedelta(days=days_since_applied)
        
        return self.db.query(Application).filter(
            and_(
                Application.user_id == user_id,
                Application.status == ApplicationStatus.SUBMITTED,
                Application.applied_at <= cutoff_date,
                Application.response_received_at.is_(None)
            )
        ).order_by(Application.applied_at).all()

    def mark_application_viewed(self, application_id: int) -> bool:
        """Mark application as viewed by employer"""
        return self.update_application_status(
            application_id, 
            ApplicationStatus.VIEWED,
            {"response_received_at": datetime.utcnow(), "response_type": "viewed"}
        ) is not None
