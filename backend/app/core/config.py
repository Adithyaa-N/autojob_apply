from pydantic_settings import BaseSettings
from typing import List, Optional
import os
from pathlib import Path


class Settings(BaseSettings):
    # Application
    PROJECT_NAME: str = "LinkedIn Auto-Apply"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # Security
    SECRET_KEY: str = "your-super-secret-jwt-key-change-this-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    ENCRYPTION_KEY: str = "your-32-character-encryption-key"
    
    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/linkedin_autoapply"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]
    
    # LinkedIn OAuth
    LINKEDIN_CLIENT_ID: Optional[str] = None
    LINKEDIN_CLIENT_SECRET: Optional[str] = None
    LINKEDIN_REDIRECT_URI: str = "http://localhost:3000/auth/callback"
    LINKEDIN_SCOPE: str = "r_liteprofile r_emailaddress"
    
    # OpenAI
    OPENAI_API_KEY: Optional[str] = None
    
    # Email Configuration
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USERNAME: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    
    # Selenium
    SELENIUM_HUB_URL: str = "http://localhost:4444/wd/hub"
    SELENIUM_IMPLICIT_WAIT: int = 10
    SELENIUM_PAGE_LOAD_TIMEOUT: int = 30
    
    # Rate Limiting
    MAX_APPLICATIONS_PER_DAY: int = 50
    MAX_APPLICATIONS_PER_HOUR: int = 10
    REQUEST_DELAY_SECONDS: int = 5
    
    # File Upload
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    UPLOAD_DIR: str = "uploads"
    ALLOWED_EXTENSIONS: List[str] = [".pdf", ".doc", ".docx"]
    
    # AI/NLP Settings
    SIMILARITY_THRESHOLD: float = 0.7
    MAX_COVER_LETTER_LENGTH: int = 500
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Create settings instance
settings = Settings()

# Ensure upload directory exists
upload_path = Path(settings.UPLOAD_DIR)
upload_path.mkdir(exist_ok=True)
