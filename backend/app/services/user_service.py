from sqlalchemy.orm import Session
from sqlalchemy import and_
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import logging

from app.models.user import User
from app.core.security import get_password_hash, verify_password, encrypt_data, decrypt_data

logger = logging.getLogger(__name__)


class UserService:
    def __init__(self, db: Session):
        self.db = db

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID"""
        return self.db.query(User).filter(User.id == user_id).first()

    def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        return self.db.query(User).filter(User.email == email).first()

    def get_user_by_linkedin_id(self, linkedin_id: str) -> Optional[User]:
        """Get user by LinkedIn ID"""
        return self.db.query(User).filter(User.linkedin_id == linkedin_id).first()

    def create_user(
        self,
        email: str,
        full_name: str,
        hashed_password: Optional[str] = None,
        **kwargs
    ) -> User:
        """Create a new user"""
        user = User(
            email=email,
            full_name=full_name,
            hashed_password=hashed_password,
            **kwargs
        )
        
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        
        logger.info(f"Created new user: {email}")
        return user

    def create_user_from_linkedin(
        self,
        linkedin_id: str,
        email: str,
        full_name: str,
        access_token: str,
        **kwargs
    ) -> User:
        """Create user from LinkedIn OAuth"""
        # Encrypt LinkedIn tokens
        encrypted_access_token = encrypt_data(access_token)
        encrypted_refresh_token = None
        
        if kwargs.get('refresh_token'):
            encrypted_refresh_token = encrypt_data(kwargs['refresh_token'])
        
        # Calculate token expiry
        expires_at = None
        if kwargs.get('expires_in'):
            expires_at = datetime.utcnow() + timedelta(seconds=kwargs['expires_in'])
        
        user = User(
            email=email,
            full_name=full_name,
            linkedin_id=linkedin_id,
            linkedin_access_token=encrypted_access_token,
            linkedin_refresh_token=encrypted_refresh_token,
            linkedin_token_expires_at=expires_at,
            is_verified=True,  # LinkedIn users are pre-verified
            **{k: v for k, v in kwargs.items() if k not in ['access_token', 'refresh_token', 'expires_in']}
        )
        
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        
        logger.info(f"Created new LinkedIn user: {email}")
        return user

    def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """Authenticate user with email and password"""
        user = self.get_user_by_email(email)
        
        if not user or not user.hashed_password:
            return None
        
        if not verify_password(password, user.hashed_password):
            return None
        
        return user

    def update_user(self, user_id: int, update_data: Dict[str, Any]) -> Optional[User]:
        """Update user data"""
        user = self.get_user_by_id(user_id)
        
        if not user:
            return None
        
        for field, value in update_data.items():
            if hasattr(user, field):
                setattr(user, field, value)
        
        user.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(user)
        
        logger.info(f"Updated user {user_id}: {list(update_data.keys())}")
        return user

    def update_last_login(self, user_id: int) -> bool:
        """Update user's last login timestamp"""
        user = self.get_user_by_id(user_id)
        
        if not user:
            return False
        
        user.last_login = datetime.utcnow()
        self.db.commit()
        
        return True

    def link_linkedin_account(
        self,
        user_id: int,
        linkedin_id: str,
        access_token: str,
        refresh_token: Optional[str] = None,
        expires_in: Optional[int] = None
    ) -> bool:
        """Link LinkedIn account to existing user"""
        user = self.get_user_by_id(user_id)
        
        if not user:
            return False
        
        # Encrypt tokens
        encrypted_access_token = encrypt_data(access_token)
        encrypted_refresh_token = None
        
        if refresh_token:
            encrypted_refresh_token = encrypt_data(refresh_token)
        
        # Calculate expiry
        expires_at = None
        if expires_in:
            expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
        
        user.linkedin_id = linkedin_id
        user.linkedin_access_token = encrypted_access_token
        user.linkedin_refresh_token = encrypted_refresh_token
        user.linkedin_token_expires_at = expires_at
        user.is_verified = True
        user.updated_at = datetime.utcnow()
        
        self.db.commit()
        
        logger.info(f"Linked LinkedIn account for user {user_id}")
        return True

    def update_linkedin_tokens(
        self,
        user_id: int,
        access_token: str,
        refresh_token: Optional[str] = None,
        expires_in: Optional[int] = None
    ) -> bool:
        """Update LinkedIn tokens for user"""
        user = self.get_user_by_id(user_id)
        
        if not user:
            return False
        
        # Encrypt tokens
        encrypted_access_token = encrypt_data(access_token)
        encrypted_refresh_token = None
        
        if refresh_token:
            encrypted_refresh_token = encrypt_data(refresh_token)
        
        # Calculate expiry
        expires_at = None
        if expires_in:
            expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
        
        user.linkedin_access_token = encrypted_access_token
        user.linkedin_refresh_token = encrypted_refresh_token
        user.linkedin_token_expires_at = expires_at
        user.updated_at = datetime.utcnow()
        
        self.db.commit()
        
        logger.info(f"Updated LinkedIn tokens for user {user_id}")
        return True

    def get_linkedin_access_token(self, user_id: int) -> Optional[str]:
        """Get decrypted LinkedIn access token"""
        user = self.get_user_by_id(user_id)
        
        if not user or not user.linkedin_access_token:
            return None
        
        # Check if token is expired
        if user.linkedin_token_expires_at and user.linkedin_token_expires_at < datetime.utcnow():
            logger.warning(f"LinkedIn token expired for user {user_id}")
            return None
        
        try:
            return decrypt_data(user.linkedin_access_token)
        except Exception as e:
            logger.error(f"Failed to decrypt LinkedIn token for user {user_id}: {e}")
            return None

    def disconnect_linkedin(self, user_id: int) -> bool:
        """Disconnect LinkedIn account"""
        user = self.get_user_by_id(user_id)
        
        if not user:
            return False
        
        user.linkedin_id = None
        user.linkedin_access_token = None
        user.linkedin_refresh_token = None
        user.linkedin_token_expires_at = None
        user.updated_at = datetime.utcnow()
        
        self.db.commit()
        
        logger.info(f"Disconnected LinkedIn for user {user_id}")
        return True

    def change_password(self, user_id: int, current_password: str, new_password: str) -> bool:
        """Change user password"""
        user = self.get_user_by_id(user_id)
        
        if not user or not user.hashed_password:
            return False
        
        if not verify_password(current_password, user.hashed_password):
            return False
        
        user.hashed_password = get_password_hash(new_password)
        user.updated_at = datetime.utcnow()
        
        self.db.commit()
        
        logger.info(f"Changed password for user {user_id}")
        return True

    def delete_user(self, user_id: int) -> bool:
        """Delete user account"""
        user = self.get_user_by_id(user_id)
        
        if not user:
            return False
        
        self.db.delete(user)
        self.db.commit()
        
        logger.info(f"Deleted user {user_id}")
        return True

    def get_users_with_auto_apply_enabled(self) -> list[User]:
        """Get all users with auto-apply enabled"""
        return self.db.query(User).filter(
            and_(
                User.auto_apply_enabled == True,
                User.is_active == True,
                User.linkedin_access_token.isnot(None)
            )
        ).all()
