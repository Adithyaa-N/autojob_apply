import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import random

from app.core.database import get_db, get_redis
from app.core.config import settings
from app.models.user import User
from app.models.job import Job
from app.models.application import Application, ApplicationStatus
from app.services.user_service import UserService
from app.services.job_service import JobService
from app.services.auto_apply_service import AutoApplyService
from app.services.ai_service import AIService

logger = logging.getLogger(__name__)


class JobMonitoringService:
    """Real-time job monitoring and auto-apply trigger service"""
    
    def __init__(self):
        self.redis_client = get_redis()
        self.is_running = False
        self.monitoring_tasks = {}
        
    async def start_monitoring(self):
        """Start the job monitoring service"""
        if self.is_running:
            logger.warning("Job monitoring is already running")
            return
            
        self.is_running = True
        logger.info("🚀 Starting LinkedIn job monitoring service...")
        
        # Start monitoring loop
        asyncio.create_task(self._monitoring_loop())
        
    async def stop_monitoring(self):
        """Stop the job monitoring service"""
        self.is_running = False
        
        # Cancel all monitoring tasks
        for task in self.monitoring_tasks.values():
            task.cancel()
        
        self.monitoring_tasks.clear()
        logger.info("🛑 Stopped LinkedIn job monitoring service")
        
    async def _monitoring_loop(self):
        """Main monitoring loop"""
        while self.is_running:
            try:
                # Get database session
                db = next(get_db())
                
                # Get users with auto-apply enabled
                user_service = UserService(db)
                active_users = user_service.get_users_with_auto_apply_enabled()
                
                logger.info(f"Monitoring jobs for {len(active_users)} active users")
                
                # Process each user
                for user in active_users:
                    if not self.is_running:
                        break
                        
                    try:
                        await self._monitor_user_jobs(user, db)
                    except Exception as e:
                        logger.error(f"Error monitoring jobs for user {user.id}: {e}")
                    
                    # Rate limiting between users
                    await asyncio.sleep(random.uniform(2, 5))
                
                db.close()
                
                # Wait before next monitoring cycle
                await asyncio.sleep(300)  # 5 minutes between cycles
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error
                
    async def _monitor_user_jobs(self, user: User, db: Session):
        """Monitor jobs for a specific user"""
        try:
            # Check rate limits
            if not await self._check_rate_limits(user.id):
                logger.info(f"Rate limit reached for user {user.id}")
                return
            
            # Get user's job preferences
            preferences = user.job_preferences or {}
            if not preferences:
                logger.warning(f"No job preferences set for user {user.id}")
                return
            
            # Search for new jobs
            job_service = JobService(db)
            new_jobs = await self._search_linkedin_jobs(user, preferences, db)
            
            if not new_jobs:
                logger.info(f"No new jobs found for user {user.id}")
                return
            
            logger.info(f"Found {len(new_jobs)} new jobs for user {user.id}")
            
            # Process each new job
            auto_apply_service = AutoApplyService(db)
            ai_service = AIService()
            
            for job_data in new_jobs:
                try:
                    # Create job record
                    job = job_service.create_job(job_data)
                    
                    # Check if job matches user criteria
                    match_score = await ai_service.calculate_job_match_score(user, job)
                    
                    if match_score < 0.7:  # Minimum relevance threshold
                        logger.info(f"Job {job.id} relevance score too low: {match_score}")
                        continue
                    
                    # Check if it's Easy Apply
                    if not job.is_easy_apply:
                        logger.info(f"Job {job.id} is not Easy Apply, skipping")
                        continue
                    
                    # Trigger auto-apply
                    success = await auto_apply_service.apply_to_job(user.id, job.id, match_score)
                    
                    if success:
                        logger.info(f"✅ Successfully applied to job {job.id} for user {user.id}")
                        await self._update_rate_limit_counter(user.id)
                    else:
                        logger.warning(f"❌ Failed to apply to job {job.id} for user {user.id}")
                    
                    # Rate limiting between applications
                    await asyncio.sleep(random.uniform(10, 30))
                    
                except Exception as e:
                    logger.error(f"Error processing job for user {user.id}: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error monitoring user {user.id}: {e}")
            
    async def _search_linkedin_jobs(self, user: User, preferences: Dict[str, Any], db: Session) -> List[Dict[str, Any]]:
        """Search LinkedIn for new jobs matching user preferences"""
        try:
            # Get LinkedIn access token
            user_service = UserService(db)
            access_token = user_service.get_linkedin_access_token(user.id)
            
            if not access_token:
                logger.warning(f"No valid LinkedIn token for user {user.id}")
                return []
            
            # Use Selenium for job scraping (since LinkedIn API has limited job search)
            driver = await self._create_selenium_driver()
            
            try:
                # Login to LinkedIn
                await self._linkedin_login(driver, access_token)
                
                # Search for jobs
                jobs = await self._scrape_job_listings(driver, preferences, db)
                
                return jobs
                
            finally:
                driver.quit()
                
        except Exception as e:
            logger.error(f"Error searching LinkedIn jobs: {e}")
            return []
            
    async def _create_selenium_driver(self):
        """Create Selenium WebDriver instance"""
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        
        # Use remote Selenium if configured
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
        
    async def _linkedin_login(self, driver, access_token: str):
        """Login to LinkedIn using access token (simplified approach)"""
        try:
            # Navigate to LinkedIn
            driver.get("https://www.linkedin.com")
            
            # This is a simplified approach - in production, you'd need to handle
            # OAuth token-based authentication properly
            # For now, we'll assume the user needs to be logged in manually
            # or use cookie-based session management
            
            await asyncio.sleep(2)
            
        except Exception as e:
            logger.error(f"LinkedIn login failed: {e}")
            raise
            
    async def _scrape_job_listings(self, driver, preferences: Dict[str, Any], db: Session) -> List[Dict[str, Any]]:
        """Scrape job listings from LinkedIn"""
        jobs = []
        
        try:
            # Build search URL
            search_params = self._build_search_params(preferences)
            search_url = f"https://www.linkedin.com/jobs/search/?{search_params}"
            
            logger.info(f"Searching LinkedIn jobs: {search_url}")
            driver.get(search_url)
            
            # Wait for job listings to load
            wait = WebDriverWait(driver, 10)
            wait.until(EC.presence_of_element_located((By.CLASS_NAME, "jobs-search-results-list")))
            
            # Get job cards
            job_cards = driver.find_elements(By.CSS_SELECTOR, ".jobs-search-results__list-item")
            
            for card in job_cards[:20]:  # Limit to first 20 jobs
                try:
                    job_data = await self._extract_job_data(card, driver, db)
                    if job_data:
                        jobs.append(job_data)
                        
                except Exception as e:
                    logger.error(f"Error extracting job data: {e}")
                    continue
                    
            logger.info(f"Scraped {len(jobs)} jobs from LinkedIn")
            
        except TimeoutException:
            logger.error("Timeout waiting for LinkedIn job listings to load")
        except Exception as e:
            logger.error(f"Error scraping LinkedIn jobs: {e}")
            
        return jobs
        
    def _build_search_params(self, preferences: Dict[str, Any]) -> str:
        """Build LinkedIn job search parameters"""
        params = []
        
        # Keywords (job titles)
        if preferences.get("job_titles"):
            keywords = " OR ".join(preferences["job_titles"])
            params.append(f"keywords={keywords.replace(' ', '%20')}")
        
        # Location
        if preferences.get("locations"):
            location = preferences["locations"][0]  # Use first location
            params.append(f"location={location.replace(' ', '%20')}")
        
        # Experience level
        if preferences.get("experience_levels"):
            exp_map = {
                "entry": "1",
                "associate": "2", 
                "mid": "3",
                "senior": "4",
                "director": "5",
                "executive": "6"
            }
            exp_levels = [exp_map.get(level) for level in preferences["experience_levels"] if level in exp_map]
            if exp_levels:
                params.append(f"f_E={','.join(exp_levels)}")
        
        # Easy Apply filter
        params.append("f_LF=f_AL")  # Easy Apply filter
        
        # Posted time (last 24 hours)
        params.append("f_TPR=r86400")
        
        return "&".join(params)
        
    async def _extract_job_data(self, job_card, driver, db: Session) -> Optional[Dict[str, Any]]:
        """Extract job data from a job card element"""
        try:
            # Click on job card to load details
            job_card.click()
            await asyncio.sleep(2)
            
            # Extract basic info
            title_element = job_card.find_element(By.CSS_SELECTOR, ".job-card-list__title")
            company_element = job_card.find_element(By.CSS_SELECTOR, ".job-card-container__company-name")
            location_element = job_card.find_element(By.CSS_SELECTOR, ".job-card-container__metadata-item")
            
            title = title_element.text.strip()
            company = company_element.text.strip()
            location = location_element.text.strip()
            
            # Get job ID from URL or data attributes
            job_link = title_element.find_element(By.TAG_NAME, "a")
            job_url = job_link.get_attribute("href")
            linkedin_job_id = self._extract_job_id_from_url(job_url)
            
            # Check if job already exists
            job_service = JobService(db)
            if job_service.get_job_by_linkedin_id(linkedin_job_id):
                return None  # Job already exists
            
            # Get job description from right panel
            try:
                description_element = driver.find_element(By.CSS_SELECTOR, ".jobs-description-content__text")
                description = description_element.text.strip()
            except NoSuchElementException:
                description = "Description not available"
            
            # Check for Easy Apply button
            is_easy_apply = False
            try:
                easy_apply_btn = driver.find_element(By.CSS_SELECTOR, ".jobs-apply-button--top-card")
                is_easy_apply = "Easy Apply" in easy_apply_btn.text
            except NoSuchElementException:
                pass
            
            return {
                "linkedin_job_id": linkedin_job_id,
                "title": title,
                "company_name": company,
                "location": location,
                "description": description,
                "application_url": job_url,
                "is_easy_apply": is_easy_apply,
                "posted_date": datetime.utcnow(),
                "scraped_at": datetime.utcnow()
            }
            
        except Exception as e:
            logger.error(f"Error extracting job data: {e}")
            return None
            
    def _extract_job_id_from_url(self, url: str) -> str:
        """Extract LinkedIn job ID from URL"""
        try:
            # LinkedIn job URLs typically contain the job ID
            # Example: https://www.linkedin.com/jobs/view/1234567890/
            import re
            match = re.search(r'/jobs/view/(\d+)', url)
            if match:
                return match.group(1)
            return url.split('/')[-1] or str(hash(url))
        except:
            return str(hash(url))
            
    async def _check_rate_limits(self, user_id: int) -> bool:
        """Check if user has exceeded rate limits"""
        try:
            # Check daily limit
            daily_key = f"applications:daily:{user_id}:{datetime.now().strftime('%Y-%m-%d')}"
            daily_count = int(self.redis_client.get(daily_key) or 0)
            
            # Check hourly limit
            hourly_key = f"applications:hourly:{user_id}:{datetime.now().strftime('%Y-%m-%d:%H')}"
            hourly_count = int(self.redis_client.get(hourly_key) or 0)
            
            # Get user limits from database
            db = next(get_db())
            user_service = UserService(db)
            user = user_service.get_user_by_id(user_id)
            db.close()
            
            if not user:
                return False
            
            # Check limits
            if daily_count >= user.max_applications_per_day:
                logger.warning(f"Daily limit reached for user {user_id}: {daily_count}")
                return False
                
            if hourly_count >= user.max_applications_per_hour:
                logger.warning(f"Hourly limit reached for user {user_id}: {hourly_count}")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error checking rate limits: {e}")
            return False
            
    async def _update_rate_limit_counter(self, user_id: int):
        """Update rate limit counters after successful application"""
        try:
            # Update daily counter
            daily_key = f"applications:daily:{user_id}:{datetime.now().strftime('%Y-%m-%d')}"
            self.redis_client.incr(daily_key)
            self.redis_client.expire(daily_key, 86400)  # 24 hours
            
            # Update hourly counter
            hourly_key = f"applications:hourly:{user_id}:{datetime.now().strftime('%Y-%m-%d:%H')}"
            self.redis_client.incr(hourly_key)
            self.redis_client.expire(hourly_key, 3600)  # 1 hour
            
        except Exception as e:
            logger.error(f"Error updating rate limit counters: {e}")


# Global monitoring service instance
job_monitoring_service = JobMonitoringService()
