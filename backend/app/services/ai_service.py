import openai
import logging
from typing import Optional, List, Dict, Any, Tuple
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import re
from datetime import datetime

from app.core.config import settings
from app.models.user import User
from app.models.job import Job
from app.models.resume import Resume

logger = logging.getLogger(__name__)


class AIService:
    """AI-powered job matching and cover letter generation service"""
    
    def __init__(self):
        # Initialize OpenAI client if API key is available
        if settings.OPENAI_API_KEY:
            openai.api_key = settings.OPENAI_API_KEY
            self.openai_available = True
        else:
            self.openai_available = False
            logger.warning("OpenAI API key not configured - AI features will be limited")
        
        # Initialize sentence transformer for semantic similarity
        try:
            self.sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
            self.embeddings_available = True
        except Exception as e:
            logger.error(f"Failed to load sentence transformer: {e}")
            self.embeddings_available = False
    
    async def calculate_job_match_score(self, user: User, job: Job) -> float:
        """Calculate how well a job matches a user's profile and preferences"""
        try:
            # Get user's resume
            primary_resume = None
            for resume in user.resumes:
                if resume.is_primary and resume.is_processed:
                    primary_resume = resume
                    break
            
            if not primary_resume:
                logger.warning(f"No processed primary resume found for user {user.id}")
                return 0.5  # Default score
            
            # Calculate different matching components
            title_score = self._calculate_title_match(user, job)
            skills_score = self._calculate_skills_match(primary_resume, job)
            experience_score = self._calculate_experience_match(primary_resume, job)
            location_score = self._calculate_location_match(user, job)
            company_score = self._calculate_company_preference_match(user, job)
            keyword_score = self._calculate_keyword_match(user, job)
            
            # Weighted average of all scores
            weights = {
                'title': 0.25,
                'skills': 0.30,
                'experience': 0.20,
                'location': 0.10,
                'company': 0.10,
                'keyword': 0.05
            }
            
            final_score = (
                title_score * weights['title'] +
                skills_score * weights['skills'] +
                experience_score * weights['experience'] +
                location_score * weights['location'] +
                company_score * weights['company'] +
                keyword_score * weights['keyword']
            )
            
            logger.info(f"Job match score for job {job.id}: {final_score:.2f}")
            return min(1.0, max(0.0, final_score))
            
        except Exception as e:
            logger.error(f"Error calculating job match score: {e}")
            return 0.5
    
    def _calculate_title_match(self, user: User, job: Job) -> float:
        """Calculate how well job title matches user preferences"""
        if not user.job_preferences or not user.job_preferences.get("job_titles"):
            return 0.5
        
        preferred_titles = [title.lower() for title in user.job_preferences["job_titles"]]
        job_title = job.title.lower()
        
        # Exact match
        if job_title in preferred_titles:
            return 1.0
        
        # Partial match using semantic similarity
        if self.embeddings_available:
            try:
                job_embedding = self.sentence_model.encode([job_title])
                title_embeddings = self.sentence_model.encode(preferred_titles)
                
                similarities = cosine_similarity(job_embedding, title_embeddings)[0]
                max_similarity = np.max(similarities)
                
                return float(max_similarity)
            except Exception as e:
                logger.error(f"Error in semantic title matching: {e}")
        
        # Fallback: keyword matching
        for preferred_title in preferred_titles:
            if any(word in job_title for word in preferred_title.split()):
                return 0.7
        
        return 0.3
    
    def _calculate_skills_match(self, resume: Resume, job: Job) -> float:
        """Calculate skills match between resume and job requirements"""
        if not resume.skills or not job.required_skills:
            return 0.5
        
        user_skills = set()
        for skill_category in resume.skills.values():
            if isinstance(skill_category, list):
                user_skills.update([skill.lower() for skill in skill_category])
        
        required_skills = set([skill.lower() for skill in job.required_skills])
        preferred_skills = set([skill.lower() for skill in (job.preferred_skills or [])])
        
        # Calculate matches
        required_matches = len(user_skills.intersection(required_skills))
        preferred_matches = len(user_skills.intersection(preferred_skills))
        
        # Score based on required skills match
        required_score = required_matches / len(required_skills) if required_skills else 0
        
        # Bonus for preferred skills
        preferred_bonus = (preferred_matches / len(preferred_skills)) * 0.2 if preferred_skills else 0
        
        return min(1.0, required_score + preferred_bonus)
    
    def _calculate_experience_match(self, resume: Resume, job: Job) -> float:
        """Calculate experience level match"""
        if not job.experience_level or not resume.experience_years:
            return 0.5
        
        user_experience = resume.experience_years
        job_level = job.experience_level.lower()
        
        # Define experience ranges for different levels
        experience_ranges = {
            'entry': (0, 2),
            'associate': (1, 3),
            'mid': (3, 7),
            'senior': (5, 12),
            'director': (8, 15),
            'executive': (10, 25)
        }
        
        if job_level in experience_ranges:
            min_exp, max_exp = experience_ranges[job_level]
            
            if min_exp <= user_experience <= max_exp:
                return 1.0
            elif user_experience < min_exp:
                # Underqualified
                gap = min_exp - user_experience
                return max(0.3, 1.0 - (gap * 0.2))
            else:
                # Overqualified
                excess = user_experience - max_exp
                return max(0.6, 1.0 - (excess * 0.1))
        
        return 0.5
    
    def _calculate_location_match(self, user: User, job: Job) -> float:
        """Calculate location preference match"""
        if not user.job_preferences or not user.job_preferences.get("locations"):
            return 0.5
        
        preferred_locations = [loc.lower() for loc in user.job_preferences["locations"]]
        job_location = (job.location or "").lower()
        
        # Remote preference
        if "remote" in preferred_locations and "remote" in job_location:
            return 1.0
        
        # Exact location match
        for preferred_loc in preferred_locations:
            if preferred_loc in job_location or job_location in preferred_loc:
                return 1.0
        
        # Partial match (same city/state)
        for preferred_loc in preferred_locations:
            if any(word in job_location for word in preferred_loc.split() if len(word) > 2):
                return 0.7
        
        return 0.2
    
    def _calculate_company_preference_match(self, user: User, job: Job) -> float:
        """Calculate company preference match"""
        if not user.job_preferences or not user.job_preferences.get("company_preferences"):
            return 0.5
        
        company_prefs = user.job_preferences["company_preferences"]
        company_name = job.company_name.lower()
        
        # Check exclude list first
        exclude_companies = [comp.lower() for comp in company_prefs.get("exclude", [])]
        for excluded in exclude_companies:
            if excluded in company_name:
                return 0.0
        
        # Check include list
        include_companies = [comp.lower() for comp in company_prefs.get("include", [])]
        if include_companies:
            for included in include_companies:
                if included in company_name:
                    return 1.0
            return 0.3  # Not in preferred list
        
        return 0.5  # Neutral
    
    def _calculate_keyword_match(self, user: User, job: Job) -> float:
        """Calculate keyword preference match"""
        if not user.job_preferences:
            return 0.5
        
        job_text = f"{job.title} {job.description}".lower()
        
        # Check excluded keywords first
        excluded_keywords = user.job_preferences.get("keywords_exclude", [])
        for keyword in excluded_keywords:
            if keyword.lower() in job_text:
                return 0.0
        
        # Check included keywords
        included_keywords = user.job_preferences.get("keywords_include", [])
        if included_keywords:
            matches = sum(1 for keyword in included_keywords if keyword.lower() in job_text)
            return matches / len(included_keywords)
        
        return 0.5
    
    async def generate_cover_letter(self, user: User, job: Job, resume: Resume) -> Optional[str]:
        """Generate a personalized cover letter using AI"""
        if not self.openai_available:
            logger.warning("OpenAI not available - using template cover letter")
            return self._generate_template_cover_letter(user, job, resume)
        
        try:
            # Prepare context for GPT
            user_info = self._prepare_user_context(user, resume)
            job_info = self._prepare_job_context(job)
            
            prompt = f"""
            Write a professional cover letter for the following job application:

            CANDIDATE INFORMATION:
            {user_info}

            JOB INFORMATION:
            {job_info}

            REQUIREMENTS:
            - Keep it concise (under 300 words)
            - Highlight relevant skills and experience
            - Show enthusiasm for the role and company
            - Use a professional but personable tone
            - Don't repeat information that's already in the resume
            - Focus on value proposition and fit for the role

            Cover Letter:
            """
            
            response = await openai.ChatCompletion.acreate(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a professional career counselor helping candidates write compelling cover letters."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=400,
                temperature=0.7
            )
            
            cover_letter = response.choices[0].message.content.strip()
            
            # Clean up the cover letter
            cover_letter = self._clean_cover_letter(cover_letter)
            
            logger.info(f"Generated AI cover letter for user {user.id}, job {job.id}")
            return cover_letter
            
        except Exception as e:
            logger.error(f"Error generating AI cover letter: {e}")
            return self._generate_template_cover_letter(user, job, resume)
    
    def _prepare_user_context(self, user: User, resume: Resume) -> str:
        """Prepare user context for cover letter generation"""
        context = f"Name: {user.full_name}\n"
        
        if resume.personal_info:
            personal_info = resume.personal_info
            if personal_info.get("email"):
                context += f"Email: {personal_info['email']}\n"
            if personal_info.get("phone"):
                context += f"Phone: {personal_info['phone']}\n"
            if personal_info.get("location"):
                context += f"Location: {personal_info['location']}\n"
        
        if resume.work_experience:
            context += "\nWork Experience:\n"
            for job in resume.work_experience[:3]:  # Latest 3 jobs
                context += f"- {job.get('position', 'N/A')} at {job.get('company', 'N/A')} ({job.get('start_date', 'N/A')} - {job.get('end_date', 'Present')})\n"
                if job.get('description'):
                    context += f"  {job['description'][:100]}...\n"
        
        if resume.skills:
            context += "\nKey Skills:\n"
            all_skills = []
            for skill_list in resume.skills.values():
                if isinstance(skill_list, list):
                    all_skills.extend(skill_list)
            context += f"- {', '.join(all_skills[:10])}\n"  # Top 10 skills
        
        if resume.education:
            context += "\nEducation:\n"
            for edu in resume.education[:2]:  # Latest 2 degrees
                context += f"- {edu.get('degree', 'N/A')} in {edu.get('field', 'N/A')} from {edu.get('institution', 'N/A')}\n"
        
        return context
    
    def _prepare_job_context(self, job: Job) -> str:
        """Prepare job context for cover letter generation"""
        context = f"Job Title: {job.title}\n"
        context += f"Company: {job.company_name}\n"
        
        if job.location:
            context += f"Location: {job.location}\n"
        
        if job.employment_type:
            context += f"Employment Type: {job.employment_type}\n"
        
        if job.experience_level:
            context += f"Experience Level: {job.experience_level}\n"
        
        # Include relevant parts of job description
        description = job.description[:500] + "..." if len(job.description) > 500 else job.description
        context += f"\nJob Description:\n{description}\n"
        
        if job.required_skills:
            context += f"\nRequired Skills: {', '.join(job.required_skills[:10])}\n"
        
        return context
    
    def _clean_cover_letter(self, cover_letter: str) -> str:
        """Clean and format the generated cover letter"""
        # Remove any unwanted prefixes
        cover_letter = re.sub(r'^(Dear|Cover Letter:?|Letter:?)\s*', '', cover_letter, flags=re.IGNORECASE)
        
        # Ensure proper formatting
        lines = cover_letter.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line = line.strip()
            if line:
                cleaned_lines.append(line)
        
        # Join with proper spacing
        cover_letter = '\n\n'.join(cleaned_lines)
        
        # Limit length
        if len(cover_letter) > settings.MAX_COVER_LETTER_LENGTH:
            cover_letter = cover_letter[:settings.MAX_COVER_LETTER_LENGTH] + "..."
        
        return cover_letter
    
    def _generate_template_cover_letter(self, user: User, job: Job, resume: Resume) -> str:
        """Generate a template-based cover letter as fallback"""
        template = f"""Dear Hiring Manager,

I am writing to express my strong interest in the {job.title} position at {job.company_name}. With my background and skills, I believe I would be a valuable addition to your team.

"""
        
        # Add experience summary
        if resume.work_experience:
            latest_job = resume.work_experience[0]
            template += f"In my recent role as {latest_job.get('position', 'a professional')} at {latest_job.get('company', 'my previous company')}, I have developed strong skills that align well with your requirements. "
        
        # Add skills match
        if resume.skills and job.required_skills:
            user_skills = set()
            for skill_list in resume.skills.values():
                if isinstance(skill_list, list):
                    user_skills.update([skill.lower() for skill in skill_list])
            
            matching_skills = [skill for skill in job.required_skills if skill.lower() in user_skills]
            if matching_skills:
                template += f"My expertise in {', '.join(matching_skills[:3])} makes me well-suited for this role. "
        
        template += f"""

I am excited about the opportunity to contribute to {job.company_name} and would welcome the chance to discuss how my skills and experience can benefit your team.

Thank you for your consideration.

Best regards,
{user.full_name}"""
        
        return template
    
    async def extract_job_keywords(self, job_description: str) -> List[str]:
        """Extract key skills and requirements from job description"""
        try:
            # Common tech skills and keywords
            tech_keywords = [
                'python', 'java', 'javascript', 'react', 'node.js', 'sql', 'aws', 'docker',
                'kubernetes', 'git', 'agile', 'scrum', 'machine learning', 'ai', 'data science',
                'html', 'css', 'angular', 'vue', 'mongodb', 'postgresql', 'redis', 'elasticsearch'
            ]
            
            # Business skills
            business_keywords = [
                'leadership', 'management', 'communication', 'teamwork', 'problem solving',
                'project management', 'strategy', 'analysis', 'planning', 'coordination'
            ]
            
            all_keywords = tech_keywords + business_keywords
            description_lower = job_description.lower()
            
            found_keywords = []
            for keyword in all_keywords:
                if keyword in description_lower:
                    found_keywords.append(keyword)
            
            return found_keywords[:20]  # Return top 20 keywords
            
        except Exception as e:
            logger.error(f"Error extracting job keywords: {e}")
            return []
