from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.core.security import get_current_user
from app.schemas.user import UserResponse, UserUpdate, UserStats
from app.services.user_service import UserService
from app.services.application_service import ApplicationService

router = APIRouter()


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get current user profile"""
    user_service = UserService(db)
    user = user_service.get_user_by_id(int(current_user["sub"]))
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return user


@router.put("/me", response_model=UserResponse)
async def update_current_user_profile(
    user_update: UserUpdate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update current user profile"""
    user_service = UserService(db)
    user_id = int(current_user["sub"])
    
    user = user_service.update_user(user_id, user_update.dict(exclude_unset=True))
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return user


@router.get("/me/stats", response_model=UserStats)
async def get_user_stats(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user application statistics"""
    user_id = int(current_user["sub"])
    application_service = ApplicationService(db)
    
    stats = application_service.get_user_stats(user_id)
    return stats


@router.delete("/me")
async def delete_current_user_account(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete current user account"""
    user_service = UserService(db)
    user_id = int(current_user["sub"])
    
    success = user_service.delete_user(user_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return {"message": "Account deleted successfully"}


@router.post("/me/verify-email")
async def send_email_verification(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Send email verification"""
    # Placeholder for email verification implementation
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Email verification not implemented yet"
    )


@router.post("/me/change-password")
async def change_password(
    current_password: str,
    new_password: str,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Change user password"""
    user_service = UserService(db)
    user_id = int(current_user["sub"])
    
    success = user_service.change_password(user_id, current_password, new_password)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect"
        )
    
    return {"message": "Password changed successfully"}


@router.post("/me/linkedin/disconnect")
async def disconnect_linkedin(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Disconnect LinkedIn account"""
    user_service = UserService(db)
    user_id = int(current_user["sub"])
    
    success = user_service.disconnect_linkedin(user_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found or LinkedIn not connected"
        )
    
    return {"message": "LinkedIn account disconnected successfully"}


@router.get("/me/preferences")
async def get_user_preferences(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user job preferences"""
    user_service = UserService(db)
    user = user_service.get_user_by_id(int(current_user["sub"]))
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return {
        "job_preferences": user.job_preferences or {},
        "max_applications_per_day": user.max_applications_per_day,
        "max_applications_per_hour": user.max_applications_per_hour,
        "auto_apply_enabled": user.auto_apply_enabled,
        "email_notifications": user.email_notifications,
        "notification_preferences": user.notification_preferences or {}
    }


@router.put("/me/preferences")
async def update_user_preferences(
    preferences: dict,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update user job preferences"""
    user_service = UserService(db)
    user_id = int(current_user["sub"])
    
    user = user_service.update_user(user_id, {"job_preferences": preferences})
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return {"message": "Preferences updated successfully", "preferences": user.job_preferences}
