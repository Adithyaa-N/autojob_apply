from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional, List, Dict, Any
import logging
import os
import uuid
from pathlib import Path
import PyPDF2
import docx
import re

from app.core.config import settings
from app.models.resume import Resume
from app.models.user import User

logger = logging.getLogger(__name__)


class ResumeService:
    def __init__(self, db: Session):
        self.db = db

    def get_resume_by_id(self, resume_id: int) -> Optional[Resume]:
        """Get resume by ID"""
        return self.db.query(Resume).filter(Resume.id == resume_id).first()

    def get_user_resumes(self, user_id: int) -> List[Resume]:
        """Get all resumes for a user"""
        return self.db.query(Resume).filter(
            Resume.user_id == user_id
        ).order_by(Resume.created_at.desc()).all()

    def get_primary_resume(self, user_id: int) -> Optional[Resume]:
        """Get user's primary resume"""
        return self.db.query(Resume).filter(
            Resume.user_id == user_id,
            Resume.is_primary == True,
            Resume.is_active == True
        ).first()

    async def upload_resume(
        self, 
        user_id: int, 
        file_data: bytes, 
        filename: str, 
        content_type: str
    ) -> Resume:
        """Upload and process a new resume"""
        try:
            # Generate unique filename
            file_extension = Path(filename).suffix.lower()
            unique_filename = f"{uuid.uuid4()}{file_extension}"
            file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)
            
            # Save file
            with open(file_path, 'wb') as f:
                f.write(file_data)
            
            # Create resume record
            resume = Resume(
                user_id=user_id,
                filename=unique_filename,
                original_filename=filename,
                file_path=file_path,
                file_size=len(file_data),
                file_type=file_extension[1:],  # Remove the dot
                is_primary=False,  # Will be set to True if it's the first resume
                is_processed=False
            )
            
            # Set as primary if it's the user's first resume
            existing_resumes = self.get_user_resumes(user_id)
            if not existing_resumes:
                resume.is_primary = True
            
            self.db.add(resume)
            self.db.commit()
            self.db.refresh(resume)
            
            # Process resume in background
            await self._process_resume(resume)
            
            logger.info(f"Uploaded resume {resume.id} for user {user_id}")
            return resume
            
        except Exception as e:
            logger.error(f"Error uploading resume: {e}")
            raise

    async def _process_resume(self, resume: Resume):
        """Process resume to extract text and structured data"""
        try:
            # Extract text from file
            raw_text = await self._extract_text_from_file(resume.file_path, resume.file_type)
            resume.raw_text = raw_text
            
            # Parse structured data
            parsed_data = await self._parse_resume_content(raw_text)
            
            # Update resume with parsed data
            resume.personal_info = parsed_data.get('personal_info')
            resume.work_experience = parsed_data.get('work_experience')
            resume.education = parsed_data.get('education')
            resume.skills = parsed_data.get('skills')
            resume.certifications = parsed_data.get('certifications')
            resume.projects = parsed_data.get('projects')
            resume.keywords = parsed_data.get('keywords')
            resume.experience_years = parsed_data.get('experience_years')
            
            resume.is_processed = True
            resume.processed_at = datetime.utcnow()
            
            self.db.commit()
            
            logger.info(f"Successfully processed resume {resume.id}")
            
        except Exception as e:
            logger.error(f"Error processing resume {resume.id}: {e}")
            resume.processing_error = str(e)
            resume.is_processed = False
            self.db.commit()

    async def _extract_text_from_file(self, file_path: str, file_type: str) -> str:
        """Extract text from resume file"""
        try:
            if file_type == 'pdf':
                return self._extract_text_from_pdf(file_path)
            elif file_type in ['doc', 'docx']:
                return self._extract_text_from_docx(file_path)
            else:
                raise ValueError(f"Unsupported file type: {file_type}")
                
        except Exception as e:
            logger.error(f"Error extracting text from {file_path}: {e}")
            return ""

    def _extract_text_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF file"""
        text = ""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n"
        except Exception as e:
            logger.error(f"Error reading PDF {file_path}: {e}")
        
        return text.strip()

    def _extract_text_from_docx(self, file_path: str) -> str:
        """Extract text from DOCX file"""
        text = ""
        try:
            doc = docx.Document(file_path)
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
        except Exception as e:
            logger.error(f"Error reading DOCX {file_path}: {e}")
        
        return text.strip()

    async def _parse_resume_content(self, text: str) -> Dict[str, Any]:
        """Parse resume text into structured data"""
        parsed_data = {
            'personal_info': {},
            'work_experience': [],
            'education': [],
            'skills': {},
            'certifications': [],
            'projects': [],
            'keywords': [],
            'experience_years': 0
        }
        
        try:
            # Extract personal information
            parsed_data['personal_info'] = self._extract_personal_info(text)
            
            # Extract work experience
            parsed_data['work_experience'] = self._extract_work_experience(text)
            
            # Extract education
            parsed_data['education'] = self._extract_education(text)
            
            # Extract skills
            parsed_data['skills'] = self._extract_skills(text)
            
            # Extract certifications
            parsed_data['certifications'] = self._extract_certifications(text)
            
            # Extract projects
            parsed_data['projects'] = self._extract_projects(text)
            
            # Extract keywords
            parsed_data['keywords'] = self._extract_keywords(text)
            
            # Calculate experience years
            parsed_data['experience_years'] = self._calculate_experience_years(parsed_data['work_experience'])
            
        except Exception as e:
            logger.error(f"Error parsing resume content: {e}")
        
        return parsed_data

    def _extract_personal_info(self, text: str) -> Dict[str, str]:
        """Extract personal information from resume text"""
        personal_info = {}
        
        # Extract email
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        email_match = re.search(email_pattern, text)
        if email_match:
            personal_info['email'] = email_match.group()
        
        # Extract phone
        phone_pattern = r'(\+?1?[-.\s]?)?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})'
        phone_match = re.search(phone_pattern, text)
        if phone_match:
            personal_info['phone'] = phone_match.group()
        
        # Extract LinkedIn
        linkedin_pattern = r'linkedin\.com/in/[\w-]+'
        linkedin_match = re.search(linkedin_pattern, text, re.IGNORECASE)
        if linkedin_match:
            personal_info['linkedin'] = linkedin_match.group()
        
        # Extract GitHub
        github_pattern = r'github\.com/[\w-]+'
        github_match = re.search(github_pattern, text, re.IGNORECASE)
        if github_match:
            personal_info['github'] = github_match.group()
        
        return personal_info

    def _extract_work_experience(self, text: str) -> List[Dict[str, Any]]:
        """Extract work experience from resume text"""
        experience = []
        
        # This is a simplified extraction - in production, you'd use more sophisticated NLP
        # Look for common patterns like "Company Name" followed by dates
        
        # Split text into sections
        sections = re.split(r'\n\s*\n', text)
        
        for section in sections:
            if any(keyword in section.lower() for keyword in ['experience', 'employment', 'work history']):
                # Extract job entries from this section
                job_entries = self._parse_job_entries(section)
                experience.extend(job_entries)
        
        return experience[:5]  # Limit to 5 most recent jobs

    def _parse_job_entries(self, section: str) -> List[Dict[str, Any]]:
        """Parse individual job entries from experience section"""
        jobs = []
        
        # Look for date patterns to identify job entries
        date_pattern = r'(\d{4}|\d{1,2}/\d{4}|\w+\s+\d{4})'
        lines = section.split('\n')
        
        current_job = {}
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check if line contains dates (likely a job header)
            if re.search(date_pattern, line):
                if current_job:
                    jobs.append(current_job)
                
                # Start new job entry
                current_job = {
                    'position': '',
                    'company': '',
                    'start_date': '',
                    'end_date': '',
                    'description': ''
                }
                
                # Try to extract position and company from line
                parts = line.split('-')
                if len(parts) >= 2:
                    current_job['position'] = parts[0].strip()
                    current_job['company'] = parts[1].strip()
            else:
                # Add to description
                if current_job:
                    current_job['description'] += line + ' '
        
        if current_job:
            jobs.append(current_job)
        
        return jobs

    def _extract_education(self, text: str) -> List[Dict[str, Any]]:
        """Extract education information from resume text"""
        education = []
        
        # Look for education section
        education_section = ""
        sections = re.split(r'\n\s*\n', text)
        
        for section in sections:
            if any(keyword in section.lower() for keyword in ['education', 'academic', 'degree']):
                education_section = section
                break
        
        if education_section:
            # Extract degree information
            degree_patterns = [
                r'(bachelor|master|phd|doctorate|associate).*?in\s+([^,\n]+)',
                r'(b\.?s\.?|m\.?s\.?|ph\.?d\.?|m\.?a\.?|b\.?a\.?)\s+([^,\n]+)'
            ]
            
            for pattern in degree_patterns:
                matches = re.finditer(pattern, education_section, re.IGNORECASE)
                for match in matches:
                    education.append({
                        'degree': match.group(1),
                        'field': match.group(2).strip(),
                        'institution': '',  # Would need more sophisticated parsing
                        'start_date': '',
                        'end_date': ''
                    })
        
        return education[:3]  # Limit to 3 degrees

    def _extract_skills(self, text: str) -> Dict[str, List[str]]:
        """Extract skills from resume text"""
        skills = {
            'technical': [],
            'soft': [],
            'languages': [],
            'frameworks': [],
            'tools': []
        }
        
        # Common technical skills
        tech_skills = [
            'python', 'java', 'javascript', 'react', 'node.js', 'sql', 'html', 'css',
            'aws', 'docker', 'kubernetes', 'git', 'linux', 'windows', 'mongodb',
            'postgresql', 'mysql', 'redis', 'elasticsearch', 'tensorflow', 'pytorch'
        ]
        
        # Common frameworks
        frameworks = [
            'react', 'angular', 'vue', 'django', 'flask', 'spring', 'express',
            'laravel', 'rails', 'asp.net', 'bootstrap', 'jquery'
        ]
        
        # Common tools
        tools = [
            'git', 'docker', 'jenkins', 'jira', 'confluence', 'slack', 'trello',
            'photoshop', 'illustrator', 'figma', 'sketch', 'tableau', 'excel'
        ]
        
        text_lower = text.lower()
        
        # Extract technical skills
        for skill in tech_skills:
            if skill in text_lower:
                skills['technical'].append(skill.title())
        
        # Extract frameworks
        for framework in frameworks:
            if framework in text_lower:
                skills['frameworks'].append(framework.title())
        
        # Extract tools
        for tool in tools:
            if tool in text_lower:
                skills['tools'].append(tool.title())
        
        # Remove duplicates
        for category in skills:
            skills[category] = list(set(skills[category]))
        
        return skills

    def _extract_certifications(self, text: str) -> List[Dict[str, Any]]:
        """Extract certifications from resume text"""
        certifications = []
        
        # Look for certification keywords
        cert_keywords = ['certified', 'certification', 'certificate', 'aws', 'microsoft', 'google', 'cisco']
        
        lines = text.split('\n')
        for line in lines:
            line_lower = line.lower()
            if any(keyword in line_lower for keyword in cert_keywords):
                certifications.append({
                    'name': line.strip(),
                    'issuer': '',
                    'issue_date': '',
                    'expiry_date': ''
                })
        
        return certifications[:5]  # Limit to 5 certifications

    def _extract_projects(self, text: str) -> List[Dict[str, Any]]:
        """Extract projects from resume text"""
        projects = []
        
        # Look for project section
        sections = re.split(r'\n\s*\n', text)
        
        for section in sections:
            if any(keyword in section.lower() for keyword in ['project', 'portfolio']):
                # Extract project information
                project_lines = section.split('\n')
                for line in project_lines:
                    if line.strip() and not any(keyword in line.lower() for keyword in ['project', 'portfolio']):
                        projects.append({
                            'name': line.strip(),
                            'description': '',
                            'technologies': [],
                            'url': ''
                        })
        
        return projects[:5]  # Limit to 5 projects

    def _extract_keywords(self, text: str) -> List[str]:
        """Extract important keywords from resume"""
        # Common job-related keywords
        keywords = []
        
        keyword_list = [
            'leadership', 'management', 'team', 'project', 'development', 'design',
            'analysis', 'strategy', 'planning', 'coordination', 'communication',
            'problem solving', 'innovation', 'optimization', 'automation'
        ]
        
        text_lower = text.lower()
        for keyword in keyword_list:
            if keyword in text_lower:
                keywords.append(keyword)
        
        return keywords

    def _calculate_experience_years(self, work_experience: List[Dict[str, Any]]) -> int:
        """Calculate total years of experience"""
        total_months = 0
        
        for job in work_experience:
            # This is simplified - in production, you'd parse actual dates
            # For now, assume each job is 2 years on average
            total_months += 24
        
        return total_months // 12

    def set_primary_resume(self, user_id: int, resume_id: int) -> bool:
        """Set a resume as primary for a user"""
        try:
            # Remove primary flag from all user's resumes
            self.db.query(Resume).filter(Resume.user_id == user_id).update(
                {'is_primary': False}
            )
            
            # Set the specified resume as primary
            resume = self.get_resume_by_id(resume_id)
            if resume and resume.user_id == user_id:
                resume.is_primary = True
                self.db.commit()
                
                logger.info(f"Set resume {resume_id} as primary for user {user_id}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error setting primary resume: {e}")
            return False

    def delete_resume(self, resume_id: int, user_id: int) -> bool:
        """Delete a resume"""
        try:
            resume = self.db.query(Resume).filter(
                Resume.id == resume_id,
                Resume.user_id == user_id
            ).first()
            
            if not resume:
                return False
            
            # Delete file from disk
            if os.path.exists(resume.file_path):
                os.remove(resume.file_path)
            
            # Delete from database
            self.db.delete(resume)
            self.db.commit()
            
            logger.info(f"Deleted resume {resume_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting resume: {e}")
            return False

    def update_resume(self, resume_id: int, update_data: Dict[str, Any]) -> Optional[Resume]:
        """Update resume data"""
        resume = self.get_resume_by_id(resume_id)
        
        if not resume:
            return None
        
        for field, value in update_data.items():
            if hasattr(resume, field):
                setattr(resume, field, value)
        
        resume.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(resume)
        
        logger.info(f"Updated resume {resume_id}")
        return resume
