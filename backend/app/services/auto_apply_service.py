import asyncio
import logging
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import random

from app.core.config import settings
from app.models.user import User
from app.models.job import Job
from app.models.application import Application, ApplicationStatus
from app.models.resume import Resume
from app.services.user_service import UserService
from app.services.job_service import JobService
from app.services.resume_service import ResumeService
from app.services.ai_service import AIService

logger = logging.getLogger(__name__)


class AutoApplyService:
    """Automated job application service"""
    
    def __init__(self, db: Session):
        self.db = db
        self.user_service = UserService(db)
        self.job_service = JobService(db)
        self.resume_service = ResumeService(db)
        self.ai_service = AIService()
        
    async def apply_to_job(self, user_id: int, job_id: int, relevance_score: float) -> bool:
        """Apply to a specific job automatically"""
        try:
            # Get user and job
            user = self.user_service.get_user_by_id(user_id)
            job = self.job_service.get_job_by_id(job_id)
            
            if not user or not job:
                logger.error(f"User {user_id} or job {job_id} not found")
                return False
            
            # Check if already applied
            existing_application = self.db.query(Application).filter(
                Application.user_id == user_id,
                Application.job_id == job_id
            ).first()
            
            if existing_application:
                logger.info(f"Already applied to job {job_id}")
                return False
            
            # Get user's primary resume
            resume = self.resume_service.get_primary_resume(user_id)
            if not resume:
                logger.error(f"No primary resume found for user {user_id}")
                return False
            
            # Create application record
            application = Application(
                user_id=user_id,
                job_id=job_id,
                resume_id=resume.id,
                status=ApplicationStatus.PENDING,
                relevance_score=relevance_score,
                is_auto_applied=True,
                auto_apply_attempted_at=datetime.utcnow()
            )
            
            self.db.add(application)
            self.db.commit()
            self.db.refresh(application)
            
            # Generate cover letter if needed
            cover_letter = None
            if user.job_preferences and user.job_preferences.get("use_ai_cover_letter", True):
                cover_letter = await self.ai_service.generate_cover_letter(user, job, resume)
                application.cover_letter = cover_letter
                self.db.commit()
            
            # Perform the actual application
            success = await self._perform_linkedin_application(user, job, resume, application, cover_letter)
            
            if success:
                application.status = ApplicationStatus.SUBMITTED
                application.applied_at = datetime.utcnow()
                logger.info(f"✅ Successfully applied to {job.title} at {job.company_name}")
            else:
                application.status = ApplicationStatus.ERROR
                application.error_message = "Failed to complete application process"
                logger.error(f"❌ Failed to apply to {job.title} at {job.company_name}")
            
            self.db.commit()
            return success
            
        except Exception as e:
            logger.error(f"Error in auto-apply process: {e}")
            
            # Update application status on error
            if 'application' in locals():
                application.status = ApplicationStatus.ERROR
                application.error_message = str(e)
                self.db.commit()
            
            return False
    
    async def _perform_linkedin_application(
        self, 
        user: User, 
        job: Job, 
        resume: Resume, 
        application: Application,
        cover_letter: Optional[str] = None
    ) -> bool:
        """Perform the actual LinkedIn application process"""
        driver = None
        
        try:
            # Create Selenium driver
            driver = await self._create_selenium_driver()
            
            # Navigate to job page
            driver.get(job.application_url)
            await asyncio.sleep(random.uniform(2, 4))
            
            # Find and click Easy Apply button
            easy_apply_button = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, ".jobs-apply-button--top-card"))
            )
            
            if "Easy Apply" not in easy_apply_button.text:
                logger.warning(f"Job {job.id} is not Easy Apply")
                return False
            
            easy_apply_button.click()
            await asyncio.sleep(random.uniform(2, 3))
            
            # Handle multi-step application process
            step_count = 0
            max_steps = 5
            
            while step_count < max_steps:
                try:
                    # Check if we're on a form step
                    if await self._handle_application_step(driver, user, resume, cover_letter):
                        step_count += 1
                        
                        # Look for Next button
                        next_button = self._find_next_button(driver)
                        if next_button:
                            next_button.click()
                            await asyncio.sleep(random.uniform(2, 3))
                        else:
                            # Look for Submit button (final step)
                            submit_button = self._find_submit_button(driver)
                            if submit_button:
                                # Final confirmation before submitting
                                logger.info(f"Submitting application for job {job.id}")
                                submit_button.click()
                                await asyncio.sleep(3)
                                
                                # Check for success confirmation
                                if await self._check_application_success(driver):
                                    return True
                                else:
                                    logger.error("Application submission may have failed")
                                    return False
                            else:
                                logger.error("No Next or Submit button found")
                                break
                    else:
                        logger.error(f"Failed to handle application step {step_count}")
                        break
                        
                except TimeoutException:
                    logger.error(f"Timeout on application step {step_count}")
                    break
                except Exception as e:
                    logger.error(f"Error on application step {step_count}: {e}")
                    break
            
            return False
            
        except Exception as e:
            logger.error(f"Error performing LinkedIn application: {e}")
            return False
            
        finally:
            if driver:
                driver.quit()
    
    async def _create_selenium_driver(self):
        """Create Selenium WebDriver for application process"""
        from selenium.webdriver.chrome.options import Options
        
        chrome_options = Options()
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        
        # Don't run headless for applications to avoid detection
        # chrome_options.add_argument("--headless")
        
        if settings.SELENIUM_HUB_URL:
            driver = webdriver.Remote(
                command_executor=settings.SELENIUM_HUB_URL,
                options=chrome_options
            )
        else:
            driver = webdriver.Chrome(options=chrome_options)
        
        driver.implicitly_wait(settings.SELENIUM_IMPLICIT_WAIT)
        driver.set_page_load_timeout(settings.SELENIUM_PAGE_LOAD_TIMEOUT)
        
        return driver
    
    async def _handle_application_step(
        self, 
        driver, 
        user: User, 
        resume: Resume, 
        cover_letter: Optional[str] = None
    ) -> bool:
        """Handle a single step in the application process"""
        try:
            # Wait for form to load
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ".jobs-easy-apply-content"))
            )
            
            # Handle different types of form fields
            success = True
            
            # Handle text inputs
            text_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='text'], input[type='email'], input[type='tel']")
            for input_field in text_inputs:
                field_name = self._get_field_name(input_field)
                value = self._get_field_value(field_name, user, resume)
                
                if value:
                    input_field.clear()
                    input_field.send_keys(value)
                    await asyncio.sleep(0.5)
            
            # Handle textareas (cover letter, additional info)
            textareas = driver.find_elements(By.CSS_SELECTOR, "textarea")
            for textarea in textareas:
                field_name = self._get_field_name(textarea)
                
                if "cover" in field_name.lower() and cover_letter:
                    textarea.clear()
                    textarea.send_keys(cover_letter)
                elif "additional" in field_name.lower() or "message" in field_name.lower():
                    # Use a generic message
                    message = "I am very interested in this position and believe my skills and experience make me a strong candidate."
                    textarea.clear()
                    textarea.send_keys(message)
                
                await asyncio.sleep(0.5)
            
            # Handle dropdowns/selects
            selects = driver.find_elements(By.CSS_SELECTOR, "select")
            for select in selects:
                field_name = self._get_field_name(select)
                value = self._get_field_value(field_name, user, resume)
                
                if value:
                    select_element = Select(select)
                    try:
                        select_element.select_by_visible_text(value)
                    except:
                        try:
                            select_element.select_by_value(value)
                        except:
                            # Select first non-empty option as fallback
                            options = select_element.options
                            if len(options) > 1:
                                select_element.select_by_index(1)
                
                await asyncio.sleep(0.5)
            
            # Handle file uploads (resume)
            file_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
            for file_input in file_inputs:
                if resume and resume.file_path:
                    file_input.send_keys(resume.file_path)
                    await asyncio.sleep(2)
            
            # Handle checkboxes and radio buttons
            checkboxes = driver.find_elements(By.CSS_SELECTOR, "input[type='checkbox']")
            for checkbox in checkboxes:
                # Generally check required checkboxes (terms, etc.)
                if not checkbox.is_selected():
                    label_text = self._get_associated_label_text(driver, checkbox)
                    if any(keyword in label_text.lower() for keyword in ["agree", "terms", "privacy", "consent"]):
                        checkbox.click()
                        await asyncio.sleep(0.5)
            
            return success
            
        except Exception as e:
            logger.error(f"Error handling application step: {e}")
            return False
    
    def _get_field_name(self, element) -> str:
        """Get field name from element attributes"""
        name = element.get_attribute("name") or ""
        placeholder = element.get_attribute("placeholder") or ""
        aria_label = element.get_attribute("aria-label") or ""
        id_attr = element.get_attribute("id") or ""
        
        return f"{name} {placeholder} {aria_label} {id_attr}".lower()
    
    def _get_field_value(self, field_name: str, user: User, resume: Resume) -> Optional[str]:
        """Get appropriate value for a form field"""
        field_name = field_name.lower()
        
        # Personal information
        if "first" in field_name and "name" in field_name:
            return user.full_name.split()[0] if user.full_name else ""
        elif "last" in field_name and "name" in field_name:
            parts = user.full_name.split() if user.full_name else []
            return parts[-1] if len(parts) > 1 else ""
        elif "email" in field_name:
            return user.email
        elif "phone" in field_name:
            return user.phone or ""
        elif "location" in field_name or "city" in field_name:
            return user.location or ""
        
        # Resume information
        if resume and resume.personal_info:
            personal_info = resume.personal_info
            
            if "linkedin" in field_name:
                return personal_info.get("linkedin", "")
            elif "github" in field_name:
                return personal_info.get("github", "")
            elif "website" in field_name:
                return personal_info.get("website", "")
        
        # Experience-related fields
        if "experience" in field_name and resume:
            return str(resume.total_experience_years) if resume.total_experience_years else "0"
        
        # Salary expectations
        if "salary" in field_name:
            if user.job_preferences:
                salary_range = user.job_preferences.get("salary_range", {})
                return str(salary_range.get("min", ""))
        
        return None
    
    def _get_associated_label_text(self, driver, element) -> str:
        """Get text from associated label element"""
        try:
            # Try to find label by 'for' attribute
            element_id = element.get_attribute("id")
            if element_id:
                label = driver.find_element(By.CSS_SELECTOR, f"label[for='{element_id}']")
                return label.text
            
            # Try to find parent label
            parent = element.find_element(By.XPATH, "..")
            if parent.tag_name.lower() == "label":
                return parent.text
            
            return ""
        except:
            return ""
    
    def _find_next_button(self, driver):
        """Find the Next button in the application form"""
        selectors = [
            "button[aria-label*='Continue']",
            "button[aria-label*='Next']",
            "button:contains('Next')",
            "button:contains('Continue')",
            ".jobs-easy-apply-footer button[data-control-name='continue_unify']"
        ]
        
        for selector in selectors:
            try:
                button = driver.find_element(By.CSS_SELECTOR, selector)
                if button.is_enabled():
                    return button
            except NoSuchElementException:
                continue
        
        return None
    
    def _find_submit_button(self, driver):
        """Find the Submit button in the application form"""
        selectors = [
            "button[aria-label*='Submit']",
            "button[aria-label*='Send']",
            "button:contains('Submit')",
            "button:contains('Send application')",
            ".jobs-easy-apply-footer button[data-control-name='submit_unify']"
        ]
        
        for selector in selectors:
            try:
                button = driver.find_element(By.CSS_SELECTOR, selector)
                if button.is_enabled():
                    return button
            except NoSuchElementException:
                continue
        
        return None
    
    async def _check_application_success(self, driver) -> bool:
        """Check if application was submitted successfully"""
        try:
            # Wait for success message or confirmation
            success_indicators = [
                ".jobs-easy-apply-confirmation",
                "[data-test-modal-id='application-submitted-modal']",
                "h3:contains('Application sent')",
                "h3:contains('Your application was sent')"
            ]
            
            for indicator in success_indicators:
                try:
                    WebDriverWait(driver, 5).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, indicator))
                    )
                    return True
                except TimeoutException:
                    continue
            
            # Check for error messages
            error_indicators = [
                ".jobs-easy-apply-error",
                ".error-message",
                "[role='alert']"
            ]
            
            for indicator in error_indicators:
                try:
                    error_element = driver.find_element(By.CSS_SELECTOR, indicator)
                    if error_element.is_displayed():
                        logger.error(f"Application error: {error_element.text}")
                        return False
                except NoSuchElementException:
                    continue
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking application success: {e}")
            return False
