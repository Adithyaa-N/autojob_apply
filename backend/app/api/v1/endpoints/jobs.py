from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.core.database import get_db
from app.core.security import get_current_user
from app.schemas.job import JobResponse, JobSearch, JobMatchResult, JobStats
from app.services.job_service import JobService
from app.services.user_service import UserService
from app.services.ai_service import AIService

router = APIRouter()


@router.get("/search", response_model=List[JobResponse])
async def search_jobs(
    query: Optional[str] = Query(None, description="Search query"),
    location: Optional[str] = Query(None, description="Job location"),
    company: Optional[str] = Query(None, description="Company name"),
    experience_level: Optional[str] = Query(None, description="Experience level"),
    employment_type: Optional[str] = Query(None, description="Employment type"),
    salary_min: Optional[int] = Query(None, description="Minimum salary"),
    salary_max: Optional[int] = Query(None, description="Maximum salary"),
    is_easy_apply: Optional[bool] = Query(None, description="Easy Apply jobs only"),
    posted_within_days: Optional[int] = Query(None, description="Posted within days"),
    exclude_applied: bool = Query(True, description="Exclude already applied jobs"),
    limit: int = Query(50, le=100, description="Number of results"),
    offset: int = Query(0, description="Offset for pagination"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Search for jobs based on criteria"""
    user_id = int(current_user["sub"])
    job_service = JobService(db)
    
    search_params = JobSearch(
        query=query,
        location=location,
        company=company,
        experience_level=experience_level,
        employment_type=employment_type,
        salary_min=salary_min,
        salary_max=salary_max,
        is_easy_apply=is_easy_apply,
        posted_within_days=posted_within_days,
        exclude_applied=exclude_applied,
        limit=limit,
        offset=offset
    )
    
    jobs = job_service.search_jobs(search_params, user_id if exclude_applied else None)
    
    return jobs


@router.get("/recommendations", response_model=List[JobMatchResult])
async def get_job_recommendations(
    limit: int = Query(20, le=50, description="Number of recommendations"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get personalized job recommendations"""
    user_id = int(current_user["sub"])
    user_service = UserService(db)
    job_service = JobService(db)
    ai_service = AIService()
    
    # Get user and preferences
    user = user_service.get_user_by_id(user_id)
    if not user or not user.job_preferences:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Job preferences must be configured to get recommendations"
        )
    
    # Get jobs matching user preferences
    matching_jobs = job_service.get_jobs_for_user_preferences(user.job_preferences, user_id)
    
    # Calculate match scores and create recommendations
    recommendations = []
    for job in matching_jobs[:limit]:
        try:
            match_score = await ai_service.calculate_job_match_score(user, job)
            
            # Get user's primary resume for skill matching
            primary_resume = None
            for resume in user.resumes:
                if resume.is_primary and resume.is_processed:
                    primary_resume = resume
                    break
            
            # Calculate detailed match information
            keyword_matches = []
            skill_matches = []
            missing_skills = []
            match_reasons = []
            
            if primary_resume:
                user_skills = set()
                for skill_list in (primary_resume.skills or {}).values():
                    if isinstance(skill_list, list):
                        user_skills.update([skill.lower() for skill in skill_list])
                
                if job.required_skills:
                    job_skills = set([skill.lower() for skill in job.required_skills])
                    skill_matches = list(user_skills.intersection(job_skills))
                    missing_skills = list(job_skills - user_skills)
            
            # Generate match reasons
            if match_score > 0.8:
                match_reasons.append("Excellent match for your profile")
            elif match_score > 0.6:
                match_reasons.append("Good match for your skills")
            
            if job.is_easy_apply:
                match_reasons.append("Easy Apply available")
            
            if skill_matches:
                match_reasons.append(f"Matches {len(skill_matches)} of your skills")
            
            recommendation = JobMatchResult(
                job=job,
                relevance_score=match_score,
                keyword_matches=keyword_matches,
                skill_matches=skill_matches,
                missing_skills=missing_skills,
                match_reasons=match_reasons
            )
            
            recommendations.append(recommendation)
            
        except Exception as e:
            # Skip jobs that cause errors
            continue
    
    # Sort by relevance score
    recommendations.sort(key=lambda x: x.relevance_score, reverse=True)
    
    return recommendations


@router.get("/trending", response_model=List[JobResponse])
async def get_trending_jobs(
    limit: int = Query(20, le=50, description="Number of trending jobs"),
    db: Session = Depends(get_db)
):
    """Get trending/popular jobs"""
    job_service = JobService(db)
    trending_jobs = job_service.get_trending_jobs(limit)
    
    return trending_jobs


@router.get("/stats", response_model=JobStats)
async def get_job_stats(db: Session = Depends(get_db)):
    """Get job market statistics"""
    job_service = JobService(db)
    stats = job_service.get_job_stats()
    
    return stats


@router.get("/{job_id}", response_model=JobResponse)
async def get_job_details(
    job_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get detailed information about a specific job"""
    job_service = JobService(db)
    job = job_service.get_job_by_id(job_id)
    
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    return job


@router.get("/{job_id}/match-score")
async def get_job_match_score(
    job_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get match score for a specific job"""
    user_id = int(current_user["sub"])
    user_service = UserService(db)
    job_service = JobService(db)
    ai_service = AIService()
    
    # Get user and job
    user = user_service.get_user_by_id(user_id)
    job = job_service.get_job_by_id(job_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    # Calculate match score
    match_score = await ai_service.calculate_job_match_score(user, job)
    
    return {
        "job_id": job_id,
        "user_id": user_id,
        "match_score": match_score,
        "match_level": (
            "Excellent" if match_score > 0.8 else
            "Good" if match_score > 0.6 else
            "Fair" if match_score > 0.4 else
            "Poor"
        )
    }


@router.post("/{job_id}/save")
async def save_job(
    job_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Save a job for later (bookmark)"""
    # This would be implemented with a saved_jobs table
    # For now, return a placeholder response
    
    return {
        "message": f"Job {job_id} saved successfully",
        "job_id": job_id,
        "user_id": int(current_user["sub"])
    }


@router.delete("/{job_id}/save")
async def unsave_job(
    job_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Remove a job from saved jobs"""
    # This would be implemented with a saved_jobs table
    # For now, return a placeholder response
    
    return {
        "message": f"Job {job_id} removed from saved jobs",
        "job_id": job_id,
        "user_id": int(current_user["sub"])
    }


@router.get("/saved/list")
async def get_saved_jobs(
    limit: int = Query(50, le=100, description="Number of saved jobs"),
    offset: int = Query(0, description="Offset for pagination"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's saved jobs"""
    # This would be implemented with a saved_jobs table
    # For now, return empty list
    
    return []
