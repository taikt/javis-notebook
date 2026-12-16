from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime

# ==================== Request Schemas ====================

class RegisterRequest(BaseModel):
    """Email/password registration request"""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=72)
    display_name: Optional[str] = Field(None, max_length=100)

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "password": "SecurePass123",
                "display_name": "John Doe"
            }
        }


class LoginRequest(BaseModel):
    """Email/password login request"""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=72)

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "password": "SecurePass123"
            }
        }


class ChangePasswordRequest(BaseModel):
    """Change password request"""
    old_password: str
    new_password: str = Field(..., min_length=8, max_length=72)

    class Config:
        json_schema_extra = {
            "example": {
                "old_password": "OldPass123",
                "new_password": "NewPass456"
            }
        }


class GoogleUserInfo(BaseModel):
    """Google OAuth user information"""
    sub: str  # Google user ID
    email: EmailStr
    name: str
    picture: Optional[str] = None
    email_verified: Optional[bool] = None


class GoogleAuthRequest(BaseModel):
    """Request body for Google OAuth authentication (if needed)"""
    code: str
    redirect_uri: str


# ==================== Response Schemas ====================

class UserResponse(BaseModel):
    """User information response"""
    id: str
    email: str
    display_name: Optional[str] = None
    avatar_url: Optional[str] = None
    is_verified: bool = False
    created_at: datetime
    
    class Config:
        from_attributes = True  # For Pydantic v2 (was orm_mode in v1)
        json_schema_extra = {
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "email": "user@example.com",
                "display_name": "John Doe",
                "avatar_url": "https://example.com/avatar.jpg",
                "is_verified": True,
                "created_at": "2024-01-01T00:00:00"
            }
        }


class TokenResponse(BaseModel):
    """JWT token response with user data"""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

    class Config:
        json_schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "user": {
                    "id": "123e4567-e89b-12d3-a456-426614174000",
                    "email": "user@example.com",
                    "display_name": "John Doe",
                    "avatar_url": None,
                    "is_verified": False,
                    "created_at": "2024-01-01T00:00:00"
                }
            }
        }


class MessageResponse(BaseModel):
    """Simple message response"""
    message: str

    class Config:
        json_schema_extra = {
            "example": {
                "message": "Operation successful"
            }
        }