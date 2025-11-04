from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.core.database import get_db
from app.core.security import get_current_user
from app.schemas.application import (
    ApplicationCreate, ApplicationUpdate, ApplicationResponse, 
    ApplicationWithJob, ApplicationStats, BulkApplicationRequest
)
from app.models.application import ApplicationStatus
from app.services.application_service import ApplicationService
from app.services.auto_apply_service import AutoApplyService

router = APIRouter()


@router.post("/", response_model=ApplicationResponse)
async def create_application(
    application_data: ApplicationCreate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new job application"""
    user_id = int(current_user["sub"])
    application_service = ApplicationService(db)
    
    # Check if user already applied to this job
    existing_applications = application_service.get_user_applications(
        user_id=user_id,
        limit=1000  # Get all to check
    )
    
    for app in existing_applications:
        if app.job_id == application_data.job_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You have already applied to this job"
            )
    
    application = application_service.create_application(user_id, application_data)
    return application


@router.get("/", response_model=List[ApplicationResponse])
async def get_user_applications(
    status_filter: Optional[ApplicationStatus] = Query(None, description="Filter by status"),
    auto_applied_only: bool = Query(False, description="Show only auto-applied jobs"),
    limit: int = Query(50, le=100, description="Number of applications"),
    offset: int = Query(0, description="Offset for pagination"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's job applications"""
    user_id = int(current_user["sub"])
    application_service = ApplicationService(db)
    
    applications = application_service.get_user_applications(
        user_id=user_id,
        status=status_filter,
        auto_applied_only=auto_applied_only,
        limit=limit,
        offset=offset
    )
    
    return applications


@router.get("/with-jobs", response_model=List[ApplicationWithJob])
async def get_applications_with_jobs(
    limit: int = Query(50, le=100, description="Number of applications"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's applications with job details"""
    user_id = int(current_user["sub"])
    application_service = ApplicationService(db)
    
    applications_with_jobs = application_service.get_applications_with_jobs(user_id, limit)
    
    result = []
    for item in applications_with_jobs:
        result.append({
            **item["application"].__dict__,
            "job": item["job"].__dict__
        })
    
    return result


@router.get("/stats", response_model=ApplicationStats)
async def get_application_stats(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's application statistics"""
    user_id = int(current_user["sub"])
    application_service = ApplicationService(db)
    
    stats = application_service.get_user_stats(user_id)
    return stats


@router.get("/analytics")
async def get_application_analytics(
    days: int = Query(30, le=365, description="Number of days to analyze"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get detailed application analytics"""
    user_id = int(current_user["sub"])
    application_service = ApplicationService(db)
    
    analytics = application_service.get_application_analytics(user_id, days)
    return analytics


@router.get("/{application_id}", response_model=ApplicationResponse)
async def get_application_details(
    application_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get detailed information about a specific application"""
    user_id = int(current_user["sub"])
    application_service = ApplicationService(db)
    
    application = application_service.get_application_by_id(application_id)
    
    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found"
        )
    
    # Ensure user owns this application
    if application.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    return application


@router.put("/{application_id}", response_model=ApplicationResponse)
async def update_application(
    application_id: int,
    application_update: ApplicationUpdate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update an application"""
    user_id = int(current_user["sub"])
    application_service = ApplicationService(db)
    
    # Check if application exists and belongs to user
    application = application_service.get_application_by_id(application_id)
    
    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found"
        )
    
    if application.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Update application
    updated_application = application_service.update_application(
        application_id, 
        application_update.dict(exclude_unset=True)
    )
    
    return updated_application


@router.delete("/{application_id}")
async def delete_application(
    application_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete an application"""
    user_id = int(current_user["sub"])
    application_service = ApplicationService(db)
    
    success = application_service.delete_application(application_id, user_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found or access denied"
        )
    
    return {"message": "Application deleted successfully"}


@router.post("/bulk-apply")
async def bulk_apply_to_jobs(
    bulk_request: BulkApplicationRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Apply to multiple jobs at once"""
    user_id = int(current_user["sub"])
    application_service = ApplicationService(db)
    auto_apply_service = AutoApplyService(db)
    
    results = []
    successful_applications = 0
    
    for job_id in bulk_request.job_ids:
        try:
            # Check if already applied
            existing_applications = application_service.get_user_applications(user_id, limit=1000)
            already_applied = any(app.job_id == job_id for app in existing_applications)
            
            if already_applied:
                results.append({
                    "job_id": job_id,
                    "status": "skipped",
                    "message": "Already applied to this job"
                })
                continue
            
            # Apply to job
            success = await auto_apply_service.apply_to_job(user_id, job_id, 0.8)  # Manual bulk apply gets high score
            
            if success:
                successful_applications += 1
                results.append({
                    "job_id": job_id,
                    "status": "success",
                    "message": "Application submitted successfully"
                })
            else:
                results.append({
                    "job_id": job_id,
                    "status": "failed",
                    "message": "Failed to submit application"
                })
                
        except Exception as e:
            results.append({
                "job_id": job_id,
                "status": "error",
                "message": str(e)
            })
    
    return {
        "total_jobs": len(bulk_request.job_ids),
        "successful_applications": successful_applications,
        "results": results
    }


@router.put("/bulk-update")
async def bulk_update_applications(
    application_ids: List[int],
    status: ApplicationStatus,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Bulk update application status"""
    user_id = int(current_user["sub"])
    application_service = ApplicationService(db)
    
    update_data = {"status": status}
    updated_count = application_service.bulk_update_applications(
        user_id, application_ids, update_data
    )
    
    return {
        "message": f"Updated {updated_count} applications",
        "updated_count": updated_count,
        "new_status": status
    }


@router.get("/followup/needed")
async def get_applications_needing_followup(
    days_since_applied: int = Query(7, description="Days since application was submitted"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get applications that might need follow-up"""
    user_id = int(current_user["sub"])
    application_service = ApplicationService(db)
    
    applications = application_service.get_applications_needing_followup(
        user_id, days_since_applied
    )
    
    return applications


@router.post("/{application_id}/mark-viewed")
async def mark_application_viewed(
    application_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mark application as viewed by employer"""
    user_id = int(current_user["sub"])
    application_service = ApplicationService(db)
    
    # Verify application belongs to user
    application = application_service.get_application_by_id(application_id)
    
    if not application or application.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found or access denied"
        )
    
    success = application_service.mark_application_viewed(application_id)
    
    if success:
        return {"message": "Application marked as viewed"}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update application status"
        )


@router.get("/status/{status}")
async def get_applications_by_status(
    status: ApplicationStatus,
    limit: int = Query(50, le=100, description="Number of applications"),
    offset: int = Query(0, description="Offset for pagination"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get applications filtered by specific status"""
    user_id = int(current_user["sub"])
    application_service = ApplicationService(db)
    
    applications = application_service.get_user_applications(
        user_id=user_id,
        status=status,
        limit=limit,
        offset=offset
    )
    
    return applications
