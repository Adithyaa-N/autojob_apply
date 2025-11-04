from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.core.security import get_current_user
from app.schemas.application import AutoApplySettings, ApplicationResponse
from app.services.user_service import UserService
from app.services.job_monitoring_service import job_monitoring_service
from app.services.auto_apply_service import AutoApplyService
from app.services.application_service import ApplicationService

router = APIRouter()


@router.post("/start-monitoring")
async def start_job_monitoring(
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Start real-time job monitoring for the current user"""
    user_id = int(current_user["sub"])
    user_service = UserService(db)
    
    # Check if user has LinkedIn connected
    user = user_service.get_user_by_id(user_id)
    if not user or not user.linkedin_access_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="LinkedIn account must be connected to start monitoring"
        )
    
    # Check if user has job preferences set
    if not user.job_preferences:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Job preferences must be configured before starting monitoring"
        )
    
    # Enable auto-apply for user
    user_service.update_user(user_id, {"auto_apply_enabled": True})
    
    # Start monitoring service if not already running
    if not job_monitoring_service.is_running:
        background_tasks.add_task(job_monitoring_service.start_monitoring)
    
    return {
        "message": "Job monitoring started successfully",
        "status": "active",
        "user_id": user_id
    }


@router.post("/stop-monitoring")
async def stop_job_monitoring(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Stop job monitoring for the current user"""
    user_id = int(current_user["sub"])
    user_service = UserService(db)
    
    # Disable auto-apply for user
    user_service.update_user(user_id, {"auto_apply_enabled": False})
    
    return {
        "message": "Job monitoring stopped successfully",
        "status": "inactive",
        "user_id": user_id
    }


@router.get("/monitoring-status")
async def get_monitoring_status(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get current monitoring status for the user"""
    user_id = int(current_user["sub"])
    user_service = UserService(db)
    
    user = user_service.get_user_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return {
        "user_id": user_id,
        "auto_apply_enabled": user.auto_apply_enabled,
        "monitoring_service_running": job_monitoring_service.is_running,
        "linkedin_connected": bool(user.linkedin_access_token),
        "preferences_configured": bool(user.job_preferences),
        "max_applications_per_day": user.max_applications_per_day,
        "max_applications_per_hour": user.max_applications_per_hour
    }


@router.put("/settings")
async def update_auto_apply_settings(
    settings: AutoApplySettings,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update auto-apply settings"""
    user_id = int(current_user["sub"])
    user_service = UserService(db)
    
    # Update user settings
    update_data = {
        "auto_apply_enabled": settings.enabled,
        "max_applications_per_day": settings.max_applications_per_day,
        "max_applications_per_hour": settings.max_applications_per_hour
    }
    
    # Update job preferences with auto-apply specific settings
    user = user_service.get_user_by_id(user_id)
    if user:
        preferences = user.job_preferences or {}
        preferences.update({
            "minimum_relevance_score": settings.minimum_relevance_score,
            "use_ai_cover_letter": settings.use_ai_cover_letter,
            "apply_to_easy_apply_only": settings.apply_to_easy_apply_only,
            "exclude_companies": settings.exclude_companies,
            "required_keywords": settings.required_keywords,
            "excluded_keywords": settings.excluded_keywords
        })
        update_data["job_preferences"] = preferences
    
    updated_user = user_service.update_user(user_id, update_data)
    
    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return {
        "message": "Auto-apply settings updated successfully",
        "settings": {
            "enabled": updated_user.auto_apply_enabled,
            "max_applications_per_day": updated_user.max_applications_per_day,
            "max_applications_per_hour": updated_user.max_applications_per_hour,
            "preferences": updated_user.job_preferences
        }
    }


@router.get("/settings")
async def get_auto_apply_settings(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get current auto-apply settings"""
    user_id = int(current_user["sub"])
    user_service = UserService(db)
    
    user = user_service.get_user_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    preferences = user.job_preferences or {}
    
    return {
        "enabled": user.auto_apply_enabled,
        "max_applications_per_day": user.max_applications_per_day,
        "max_applications_per_hour": user.max_applications_per_hour,
        "minimum_relevance_score": preferences.get("minimum_relevance_score", 0.7),
        "use_ai_cover_letter": preferences.get("use_ai_cover_letter", True),
        "apply_to_easy_apply_only": preferences.get("apply_to_easy_apply_only", True),
        "exclude_companies": preferences.get("exclude_companies", []),
        "required_keywords": preferences.get("required_keywords", []),
        "excluded_keywords": preferences.get("excluded_keywords", [])
    }


@router.post("/apply-to-job/{job_id}")
async def manual_apply_to_job(
    job_id: int,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Manually trigger auto-apply for a specific job"""
    user_id = int(current_user["sub"])
    
    # Add background task to apply to job
    background_tasks.add_task(
        _apply_to_job_background,
        user_id,
        job_id,
        db
    )
    
    return {
        "message": f"Application process started for job {job_id}",
        "job_id": job_id,
        "user_id": user_id
    }


@router.get("/recent-applications")
async def get_recent_auto_applications(
    limit: int = 20,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> List[ApplicationResponse]:
    """Get recent auto-applied applications"""
    user_id = int(current_user["sub"])
    application_service = ApplicationService(db)
    
    applications = application_service.get_user_applications(
        user_id=user_id,
        auto_applied_only=True,
        limit=limit
    )
    
    return applications


@router.get("/application-stats")
async def get_auto_apply_stats(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get auto-apply statistics"""
    user_id = int(current_user["sub"])
    application_service = ApplicationService(db)
    
    stats = application_service.get_auto_apply_stats(user_id)
    
    return stats


@router.post("/pause-monitoring")
async def pause_monitoring(
    duration_minutes: int = 60,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Temporarily pause monitoring for specified duration"""
    user_id = int(current_user["sub"])
    
    # This would be implemented with Redis to store pause state
    # For now, just disable auto-apply temporarily
    user_service = UserService(db)
    user_service.update_user(user_id, {"auto_apply_enabled": False})
    
    return {
        "message": f"Monitoring paused for {duration_minutes} minutes",
        "user_id": user_id,
        "duration_minutes": duration_minutes
    }


@router.post("/resume-monitoring")
async def resume_monitoring(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Resume paused monitoring"""
    user_id = int(current_user["sub"])
    
    user_service = UserService(db)
    user_service.update_user(user_id, {"auto_apply_enabled": True})
    
    return {
        "message": "Monitoring resumed",
        "user_id": user_id
    }


async def _apply_to_job_background(user_id: int, job_id: int, db: Session):
    """Background task to apply to a job"""
    try:
        auto_apply_service = AutoApplyService(db)
        success = await auto_apply_service.apply_to_job(user_id, job_id, 1.0)  # Manual apply gets max score
        
        if success:
            print(f"✅ Successfully applied to job {job_id} for user {user_id}")
        else:
            print(f"❌ Failed to apply to job {job_id} for user {user_id}")
            
    except Exception as e:
        print(f"Error in background apply task: {e}")
    finally:
        db.close()
