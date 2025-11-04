from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
import httpx

from app.core.database import get_db
from app.core.security import (
    create_access_token, verify_password, get_password_hash,
    generate_linkedin_state, create_linkedin_auth_url
)
from app.core.config import settings
from app.schemas.auth import Token, LinkedInAuthRequest, LinkedInAuthResponse, LinkedInProfile
from app.schemas.user import UserCreate, UserResponse
from app.services.user_service import UserService
from app.services.linkedin_service import LinkedInService

router = APIRouter()


@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """Login with email and password"""
    user_service = UserService(db)
    user = user_service.authenticate_user(form_data.username, form_data.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user.id), "email": user.email},
        expires_delta=access_token_expires
    )
    
    # Update last login
    user_service.update_last_login(user.id)
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "is_verified": user.is_verified
        }
    }


@router.post("/register", response_model=UserResponse)
async def register(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    """Register a new user"""
    user_service = UserService(db)
    
    # Check if user already exists
    if user_service.get_user_by_email(user_data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Hash password if provided
    hashed_password = None
    if user_data.password:
        hashed_password = get_password_hash(user_data.password)
    
    # Create user
    user = user_service.create_user(
        email=user_data.email,
        full_name=user_data.full_name,
        hashed_password=hashed_password,
        headline=user_data.headline,
        location=user_data.location,
        phone=user_data.phone
    )
    
    return user


@router.get("/linkedin/auth-url", response_model=LinkedInAuthResponse)
async def get_linkedin_auth_url():
    """Get LinkedIn OAuth authorization URL"""
    state = generate_linkedin_state()
    auth_url = create_linkedin_auth_url(state)
    
    return {
        "auth_url": auth_url,
        "state": state
    }


@router.post("/linkedin/callback", response_model=Token)
async def linkedin_callback(
    auth_request: LinkedInAuthRequest,
    db: Session = Depends(get_db)
):
    """Handle LinkedIn OAuth callback"""
    linkedin_service = LinkedInService()
    user_service = UserService(db)
    
    try:
        # Exchange code for access token
        token_data = await linkedin_service.exchange_code_for_token(
            auth_request.code,
            auth_request.state
        )
        
        # Get LinkedIn profile
        profile_data = await linkedin_service.get_profile(token_data["access_token"])
        
        # Check if user exists
        user = user_service.get_user_by_linkedin_id(profile_data["id"])
        
        if not user:
            # Check if user exists by email
            user = user_service.get_user_by_email(profile_data["email"])
            
            if user:
                # Link LinkedIn account to existing user
                user_service.link_linkedin_account(
                    user.id,
                    profile_data["id"],
                    token_data["access_token"],
                    token_data.get("refresh_token"),
                    token_data.get("expires_in")
                )
            else:
                # Create new user
                user = user_service.create_user_from_linkedin(
                    linkedin_id=profile_data["id"],
                    email=profile_data["email"],
                    full_name=f"{profile_data['first_name']} {profile_data['last_name']}",
                    headline=profile_data.get("headline"),
                    location=profile_data.get("location"),
                    profile_picture_url=profile_data.get("profile_picture_url"),
                    access_token=token_data["access_token"],
                    refresh_token=token_data.get("refresh_token"),
                    expires_in=token_data.get("expires_in")
                )
        else:
            # Update existing LinkedIn user tokens
            user_service.update_linkedin_tokens(
                user.id,
                token_data["access_token"],
                token_data.get("refresh_token"),
                token_data.get("expires_in")
            )
        
        # Create JWT token
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": str(user.id), "email": user.email},
            expires_delta=access_token_expires
        )
        
        # Update last login
        user_service.update_last_login(user.id)
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "user": {
                "id": user.id,
                "email": user.email,
                "full_name": user.full_name,
                "is_verified": user.is_verified,
                "linkedin_connected": True
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"LinkedIn authentication failed: {str(e)}"
        )


@router.post("/logout")
async def logout():
    """Logout user (client-side token removal)"""
    return {"message": "Successfully logged out"}


@router.post("/refresh-token")
async def refresh_token():
    """Refresh JWT token (placeholder for future implementation)"""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Token refresh not implemented yet"
    )
