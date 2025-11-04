from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List, Optional

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.config import settings
from app.schemas.resume import ResumeResponse, ResumeUpdate, ResumeAnalysis
from app.services.resume_service import ResumeService

router = APIRouter()


@router.post("/upload", response_model=ResumeResponse)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload a new resume"""
    user_id = int(current_user["sub"])
    
    # Validate file type
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No file provided"
        )
    
    file_extension = file.filename.lower().split('.')[-1]
    if file_extension not in ['pdf', 'doc', 'docx']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF, DOC, and DOCX files are supported"
        )
    
    # Validate file size
    file_data = await file.read()
    if len(file_data) > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size exceeds maximum limit of {settings.MAX_FILE_SIZE // (1024*1024)}MB"
        )
    
    # Upload and process resume
    resume_service = ResumeService(db)
    
    try:
        resume = await resume_service.upload_resume(
            user_id=user_id,
            file_data=file_data,
            filename=file.filename,
            content_type=file.content_type or "application/octet-stream"
        )
        
        return resume
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload resume: {str(e)}"
        )


@router.get("/", response_model=List[ResumeResponse])
async def get_user_resumes(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all resumes for the current user"""
    user_id = int(current_user["sub"])
    resume_service = ResumeService(db)
    
    resumes = resume_service.get_user_resumes(user_id)
    return resumes


@router.get("/primary", response_model=ResumeResponse)
async def get_primary_resume(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's primary resume"""
    user_id = int(current_user["sub"])
    resume_service = ResumeService(db)
    
    resume = resume_service.get_primary_resume(user_id)
    
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No primary resume found"
        )
    
    return resume


@router.get("/{resume_id}", response_model=ResumeResponse)
async def get_resume_details(
    resume_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get detailed information about a specific resume"""
    user_id = int(current_user["sub"])
    resume_service = ResumeService(db)
    
    resume = resume_service.get_resume_by_id(resume_id)
    
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    
    # Ensure user owns this resume
    if resume.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    return resume


@router.put("/{resume_id}", response_model=ResumeResponse)
async def update_resume(
    resume_id: int,
    resume_update: ResumeUpdate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update resume information"""
    user_id = int(current_user["sub"])
    resume_service = ResumeService(db)
    
    # Check if resume exists and belongs to user
    resume = resume_service.get_resume_by_id(resume_id)
    
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    
    if resume.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Update resume
    updated_resume = resume_service.update_resume(
        resume_id, 
        resume_update.dict(exclude_unset=True)
    )
    
    return updated_resume


@router.post("/{resume_id}/set-primary")
async def set_primary_resume(
    resume_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Set a resume as the primary resume"""
    user_id = int(current_user["sub"])
    resume_service = ResumeService(db)
    
    success = resume_service.set_primary_resume(user_id, resume_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found or access denied"
        )
    
    return {"message": "Resume set as primary successfully"}


@router.delete("/{resume_id}")
async def delete_resume(
    resume_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a resume"""
    user_id = int(current_user["sub"])
    resume_service = ResumeService(db)
    
    success = resume_service.delete_resume(resume_id, user_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found or access denied"
        )
    
    return {"message": "Resume deleted successfully"}


@router.get("/{resume_id}/analysis", response_model=ResumeAnalysis)
async def get_resume_analysis(
    resume_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get AI-powered resume analysis"""
    user_id = int(current_user["sub"])
    resume_service = ResumeService(db)
    
    resume = resume_service.get_resume_by_id(resume_id)
    
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    
    if resume.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    if not resume.is_processed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Resume is still being processed"
        )
    
    # Generate resume analysis
    analysis = ResumeAnalysis(
        resume_id=resume.id,
        total_experience_years=resume.total_experience_years,
        skill_count=len(resume.all_skills),
        education_level=_determine_education_level(resume.education or []),
        certifications_count=len(resume.certifications or []),
        projects_count=len(resume.projects or []),
        keywords=resume.keywords or [],
        strengths=_analyze_strengths(resume),
        suggestions=_generate_suggestions(resume),
        ats_score=_calculate_ats_score(resume)
    )
    
    return analysis


@router.post("/{resume_id}/reprocess")
async def reprocess_resume(
    resume_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Reprocess a resume to extract updated information"""
    user_id = int(current_user["sub"])
    resume_service = ResumeService(db)
    
    resume = resume_service.get_resume_by_id(resume_id)
    
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    
    if resume.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Reset processing status and reprocess
    resume.is_processed = False
    resume.processing_error = None
    db.commit()
    
    # Trigger reprocessing
    await resume_service._process_resume(resume)
    
    return {"message": "Resume reprocessing started"}


@router.get("/{resume_id}/download")
async def download_resume(
    resume_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Download the original resume file"""
    user_id = int(current_user["sub"])
    resume_service = ResumeService(db)
    
    resume = resume_service.get_resume_by_id(resume_id)
    
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    
    if resume.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # In a real implementation, you would return the file
    # For now, return file information
    return {
        "filename": resume.original_filename,
        "file_path": resume.file_path,
        "file_size": resume.file_size,
        "download_url": f"/api/v1/resumes/{resume_id}/file"
    }


def _determine_education_level(education: List[dict]) -> str:
    """Determine the highest education level"""
    if not education:
        return "Not specified"
    
    levels = []
    for edu in education:
        degree = edu.get('degree', '').lower()
        if 'phd' in degree or 'doctorate' in degree:
            levels.append(4)
        elif 'master' in degree or 'm.s' in degree or 'm.a' in degree:
            levels.append(3)
        elif 'bachelor' in degree or 'b.s' in degree or 'b.a' in degree:
            levels.append(2)
        elif 'associate' in degree:
            levels.append(1)
    
    if not levels:
        return "Not specified"
    
    max_level = max(levels)
    level_names = {1: "Associate", 2: "Bachelor's", 3: "Master's", 4: "Doctorate"}
    return level_names.get(max_level, "Not specified")


def _analyze_strengths(resume) -> List[str]:
    """Analyze resume strengths"""
    strengths = []
    
    if resume.total_experience_years > 5:
        strengths.append("Extensive work experience")
    
    if len(resume.all_skills) > 15:
        strengths.append("Diverse skill set")
    
    if resume.education and len(resume.education) > 1:
        strengths.append("Strong educational background")
    
    if resume.certifications and len(resume.certifications) > 2:
        strengths.append("Multiple professional certifications")
    
    if resume.projects and len(resume.projects) > 3:
        strengths.append("Strong project portfolio")
    
    return strengths


def _generate_suggestions(resume) -> List[str]:
    """Generate improvement suggestions"""
    suggestions = []
    
    if len(resume.all_skills) < 10:
        suggestions.append("Consider adding more technical skills")
    
    if not resume.certifications:
        suggestions.append("Add relevant professional certifications")
    
    if not resume.projects:
        suggestions.append("Include personal or professional projects")
    
    if resume.total_experience_years < 2:
        suggestions.append("Highlight internships and volunteer work")
    
    return suggestions


def _calculate_ats_score(resume) -> float:
    """Calculate ATS (Applicant Tracking System) compatibility score"""
    score = 0.0
    
    # Check for structured sections
    if resume.personal_info:
        score += 0.2
    if resume.work_experience:
        score += 0.3
    if resume.education:
        score += 0.2
    if resume.skills:
        score += 0.2
    if resume.keywords:
        score += 0.1
    
    return min(1.0, score)
