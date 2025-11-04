import httpx
import logging
from typing import Dict, Any, Optional
from urllib.parse import urlencode

from app.core.config import settings

logger = logging.getLogger(__name__)


class LinkedInService:
    """LinkedIn OAuth and API service"""
    
    def __init__(self):
        self.client_id = settings.LINKEDIN_CLIENT_ID
        self.client_secret = settings.LINKEDIN_CLIENT_SECRET
        self.redirect_uri = settings.LINKEDIN_REDIRECT_URI
        self.scope = settings.LINKEDIN_SCOPE
        
        # LinkedIn API endpoints
        self.auth_url = "https://www.linkedin.com/oauth/v2/authorization"
        self.token_url = "https://www.linkedin.com/oauth/v2/accessToken"
        self.profile_url = "https://api.linkedin.com/v2/people/~"
        self.email_url = "https://api.linkedin.com/v2/emailAddress?q=members&projection=(elements*(handle~))"
    
    def get_authorization_url(self, state: str) -> str:
        """Generate LinkedIn OAuth authorization URL"""
        params = {
            "response_type": "code",
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "state": state,
            "scope": self.scope
        }
        
        return f"{self.auth_url}?{urlencode(params)}"
    
    async def exchange_code_for_token(self, code: str, state: str) -> Dict[str, Any]:
        """Exchange authorization code for access token"""
        try:
            async with httpx.AsyncClient() as client:
                data = {
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": self.redirect_uri,
                    "client_id": self.client_id,
                    "client_secret": self.client_secret
                }
                
                headers = {
                    "Content-Type": "application/x-www-form-urlencoded"
                }
                
                response = await client.post(
                    self.token_url,
                    data=data,
                    headers=headers
                )
                
                if response.status_code != 200:
                    logger.error(f"LinkedIn token exchange failed: {response.text}")
                    raise Exception(f"Token exchange failed: {response.status_code}")
                
                token_data = response.json()
                logger.info("Successfully exchanged LinkedIn authorization code for token")
                
                return token_data
                
        except Exception as e:
            logger.error(f"Error exchanging LinkedIn code for token: {e}")
            raise
    
    async def get_profile(self, access_token: str) -> Dict[str, Any]:
        """Get LinkedIn profile information"""
        try:
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json"
                }
                
                # Get basic profile
                profile_response = await client.get(
                    self.profile_url,
                    headers=headers
                )
                
                if profile_response.status_code != 200:
                    logger.error(f"LinkedIn profile fetch failed: {profile_response.text}")
                    raise Exception(f"Profile fetch failed: {profile_response.status_code}")
                
                profile_data = profile_response.json()
                
                # Get email address
                email_response = await client.get(
                    self.email_url,
                    headers=headers
                )
                
                email_data = {}
                if email_response.status_code == 200:
                    email_data = email_response.json()
                
                # Combine profile and email data
                combined_data = self._parse_profile_data(profile_data, email_data)
                
                logger.info(f"Successfully fetched LinkedIn profile for user {combined_data.get('id')}")
                return combined_data
                
        except Exception as e:
            logger.error(f"Error fetching LinkedIn profile: {e}")
            raise
    
    def _parse_profile_data(self, profile_data: Dict[str, Any], email_data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse LinkedIn profile data into standardized format"""
        parsed_data = {
            "id": profile_data.get("id"),
            "first_name": "",
            "last_name": "",
            "email": "",
            "headline": "",
            "location": "",
            "profile_picture_url": ""
        }
        
        # Parse name
        localized_first_name = profile_data.get("localizedFirstName", "")
        localized_last_name = profile_data.get("localizedLastName", "")
        
        parsed_data["first_name"] = localized_first_name
        parsed_data["last_name"] = localized_last_name
        
        # Parse headline
        parsed_data["headline"] = profile_data.get("localizedHeadline", "")
        
        # Parse location
        location_data = profile_data.get("location", {})
        if location_data:
            country = location_data.get("country", {}).get("localized", {}).get("en_US", "")
            parsed_data["location"] = country
        
        # Parse profile picture
        profile_picture = profile_data.get("profilePicture", {})
        if profile_picture:
            display_image = profile_picture.get("displayImage~", {})
            elements = display_image.get("elements", [])
            if elements:
                # Get the largest image
                largest_image = max(elements, key=lambda x: x.get("data", {}).get("com.linkedin.digitalmedia.mediaartifact.StillImage", {}).get("storageSize", {}).get("width", 0))
                identifiers = largest_image.get("identifiers", [])
                if identifiers:
                    parsed_data["profile_picture_url"] = identifiers[0].get("identifier", "")
        
        # Parse email
        email_elements = email_data.get("elements", [])
        if email_elements:
            email_handle = email_elements[0].get("handle~", {})
            parsed_data["email"] = email_handle.get("emailAddress", "")
        
        return parsed_data
    
    async def refresh_access_token(self, refresh_token: str) -> Dict[str, Any]:
        """Refresh LinkedIn access token"""
        try:
            async with httpx.AsyncClient() as client:
                data = {
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_token,
                    "client_id": self.client_id,
                    "client_secret": self.client_secret
                }
                
                headers = {
                    "Content-Type": "application/x-www-form-urlencoded"
                }
                
                response = await client.post(
                    self.token_url,
                    data=data,
                    headers=headers
                )
                
                if response.status_code != 200:
                    logger.error(f"LinkedIn token refresh failed: {response.text}")
                    raise Exception(f"Token refresh failed: {response.status_code}")
                
                token_data = response.json()
                logger.info("Successfully refreshed LinkedIn access token")
                
                return token_data
                
        except Exception as e:
            logger.error(f"Error refreshing LinkedIn token: {e}")
            raise
    
    async def get_user_connections(self, access_token: str) -> Dict[str, Any]:
        """Get user's LinkedIn connections (if available)"""
        try:
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json"
                }
                
                # Note: LinkedIn has restricted access to connections API
                # This endpoint may not be available for all applications
                connections_url = "https://api.linkedin.com/v2/connections?q=viewer"
                
                response = await client.get(
                    connections_url,
                    headers=headers
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    logger.warning(f"LinkedIn connections API not accessible: {response.status_code}")
                    return {"elements": []}
                    
        except Exception as e:
            logger.error(f"Error fetching LinkedIn connections: {e}")
            return {"elements": []}
    
    async def search_companies(self, access_token: str, query: str) -> Dict[str, Any]:
        """Search for companies on LinkedIn"""
        try:
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json"
                }
                
                # Company search endpoint
                search_url = f"https://api.linkedin.com/v2/companySearch?q=name&name={query}"
                
                response = await client.get(
                    search_url,
                    headers=headers
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    logger.warning(f"LinkedIn company search failed: {response.status_code}")
                    return {"elements": []}
                    
        except Exception as e:
            logger.error(f"Error searching LinkedIn companies: {e}")
            return {"elements": []}
    
    async def validate_token(self, access_token: str) -> bool:
        """Validate if LinkedIn access token is still valid"""
        try:
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json"
                }
                
                response = await client.get(
                    self.profile_url,
                    headers=headers
                )
                
                return response.status_code == 200
                
        except Exception as e:
            logger.error(f"Error validating LinkedIn token: {e}")
            return False
    
    async def revoke_token(self, access_token: str) -> bool:
        """Revoke LinkedIn access token"""
        try:
            async with httpx.AsyncClient() as client:
                data = {
                    "token": access_token,
                    "client_id": self.client_id,
                    "client_secret": self.client_secret
                }
                
                headers = {
                    "Content-Type": "application/x-www-form-urlencoded"
                }
                
                # LinkedIn doesn't have a standard revoke endpoint
                # Token will expire naturally or can be invalidated by changing password
                logger.info("LinkedIn token revocation requested (will expire naturally)")
                return True
                
        except Exception as e:
            logger.error(f"Error revoking LinkedIn token: {e}")
            return False
