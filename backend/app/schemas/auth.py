from pydantic import BaseModel
from typing import Optional


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: dict


class TokenData(BaseModel):
    email: Optional[str] = None
    user_id: Optional[int] = None


class LinkedInAuthRequest(BaseModel):
    code: str
    state: str


class LinkedInAuthResponse(BaseModel):
    auth_url: str
    state: str


class LinkedInProfile(BaseModel):
    id: str
    email: str
    first_name: str
    last_name: str
    headline: Optional[str] = None
    location: Optional[str] = None
    profile_picture_url: Optional[str] = None


class PasswordReset(BaseModel):
    email: str


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str
