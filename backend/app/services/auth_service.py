from typing import Optional, Dict
from datetime import timedelta
from authlib.integrations.httpx_client import OAuth2Client
from sqlalchemy.orm import Session
from app.config import settings
from app.core.security import create_access_token
from app.repositories.user_repository import UserRepository
from app.schemas.auth import GoogleUserInfo, TokenResponse
from loguru import logger

class AuthService:
    """Authentication service for Google OAuth"""
    
    GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
    GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"
    
    def __init__(self, db: Session):
        self.db = db
        self.user_repo = UserRepository(db)
    
    async def exchange_code_for_token(self, code: str, redirect_uri: str) -> Dict:
        """Exchange authorization code for access token"""
        client = OAuth2Client(
            client_id=settings.GOOGLE_CLIENT_ID,
            client_secret=settings.GOOGLE_CLIENT_SECRET
        )
        
        try:
            token = client.fetch_token(
                self.GOOGLE_TOKEN_URL,
                grant_type="authorization_code",
                code=code,
                redirect_uri=redirect_uri
            )
            return token
        except Exception as e:
            logger.error(f"Error exchanging code for token: {e}")
            raise ValueError(f"Failed to exchange code for token: {str(e)}")
    
    async def get_google_user_info(self, access_token: str) -> GoogleUserInfo:
        """Get user info from Google using access token"""
        import httpx
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                self.GOOGLE_USERINFO_URL,
                headers={"Authorization": f"Bearer {access_token}"}
            )
            response.raise_for_status()
            user_data = response.json()
            
            return GoogleUserInfo(
                sub=user_data["sub"],
                email=user_data["email"],
                name=user_data.get("name", ""),
                picture=user_data.get("picture", "")
            )
    
    async def authenticate_google_user(self, code: str, redirect_uri: str) -> TokenResponse:
        """Authenticate user with Google OAuth code"""
        # Exchange code for token
        google_token = await self.exchange_code_for_token(code, redirect_uri)
        access_token = google_token["access_token"]
        
        # Get user info from Google
        google_user = await self.get_google_user_info(access_token)
        
        # Create or update user in database
        user = self.user_repo.create_or_update_from_google(
            google_id=google_user.sub,
            email=google_user.email,
            display_name=google_user.name,
            avatar_url=google_user.picture
        )
        
        # Create our JWT token
        token_data = {
            "sub": str(user.id),
            "email": user.email
        }
        jwt_token = create_access_token(
            data=token_data,
            expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        
        return TokenResponse(
            access_token=jwt_token,
            token_type="bearer",
            user_id=str(user.id),
            email=user.email,
            display_name=user.display_name,
            avatar_url=user.avatar_url
        )