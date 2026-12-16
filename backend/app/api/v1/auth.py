from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse, HTMLResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, Field, validator
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
import httpx
from loguru import logger

from app.core.database import get_db
from app.core.security import get_current_user, store_token, revoke_token, security
from app.core.password import hash_password, verify_password, is_strong_password
from app.models.user import User
from app.config import settings

router = APIRouter()

# ==================== Request/Response Schemas ====================

class RegisterRequest(BaseModel):
    """Email/password registration request"""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=72)
    display_name: str | None = None
    
    @validator('password')
    def validate_password(cls, v):
        """Validate password strength"""
        if len(v) > 72:
            raise ValueError('Password cannot be longer than 72 characters')
        
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        
        # Check password complexity
        has_upper = any(c.isupper() for c in v)
        has_lower = any(c.islower() for c in v)
        has_digit = any(c.isdigit() for c in v)
        
        if not (has_upper and has_lower and has_digit):
            raise ValueError('Password must contain uppercase, lowercase, and digit characters')
        
        return v


class LoginRequest(BaseModel):
    """Email/password login request"""
    email: EmailStr
    password: str


class GoogleLoginRequest(BaseModel):
    """Google OAuth credential (JWT from Google)"""
    credential: str


class TokenResponse(BaseModel):
    """JWT token response with user data"""
    access_token: str
    token_type: str = "bearer"
    user: dict


class UserResponse(BaseModel):
    """User information response"""
    id: str
    email: str
    display_name: str | None
    avatar_url: str | None
    created_at: str


# ==================== Email/Password Auth Endpoints ====================

@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(request: RegisterRequest, db: Session = Depends(get_db)):
    """Register with email and password"""
    try:
        logger.info(f"📝 Registration attempt for email: {request.email}")
        
        # ✅ Check if user already exists
        existing_user = db.query(User).filter(User.email == request.email).first()
        if existing_user:
            logger.warning(f"⚠️ Email already registered: {request.email}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # ✅ Double-check password length (defense in depth)
        if len(request.password) > 72:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password cannot be longer than 72 characters"
            )
        
        # ✅ Validate password strength using utility function
        is_valid, error_msg = is_strong_password(request.password)
        if not is_valid:
            logger.warning(f"⚠️ Weak password for {request.email}: {error_msg}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )
        
        # ✅ Hash password with bcrypt
        try:
            password_hash = hash_password(request.password)
        except ValueError as e:
            logger.error(f"❌ Password hashing failed: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        
        # ✅ Create user
        new_user = User(
            email=request.email,
            password_hash=password_hash,
            display_name=request.display_name or request.email.split('@')[0],
            is_verified=False,
            google_id=None
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        logger.info(f"✅ User registered successfully: {new_user.email} (ID: {new_user.id})")
        
        # ✅ Generate and store token
        access_token = store_token(db, str(new_user.id), expires_in_days=30)
        logger.info(f"🔑 Token generated for {new_user.email}: {access_token[:20]}...")
        
        return TokenResponse(
            access_token=access_token,
            user={
                "id": str(new_user.id),
                "email": new_user.email,
                "display_name": new_user.display_name,
                "avatar_url": new_user.avatar_url,
                "created_at": new_user.created_at.isoformat()
            }
        )
        
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        logger.error(f"❌ Registration failed for {request.email}: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Registration failed: {str(e)}"
        )


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest, db: Session = Depends(get_db)):
    """Login with email and password"""
    try:
        logger.info(f"🔐 Login attempt for email: {request.email}")
        
        # ✅ Find user by email
        user = db.query(User).filter(User.email == request.email).first()
        
        if not user:
            logger.warning(f"⚠️ User not found: {request.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        # ✅ Check if user has password (not Google-only account)
        if not user.password_hash:
            logger.warning(f"⚠️ Password login attempted for Google-only account: {request.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="This account uses Google login. Please sign in with Google."
            )
        
        # ✅ Truncate password if needed (for backward compatibility)
        password_to_verify = request.password[:72] if len(request.password) > 72 else request.password
        
        if len(request.password) > 72:
            logger.warning(f"⚠️ Password truncated for login: {request.email}")
        
        # ✅ Verify password
        try:
            is_valid = verify_password(password_to_verify, user.password_hash)
        except Exception as e:
            logger.error(f"❌ Password verification error for {request.email}: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Password verification failed"
            )
        
        if not is_valid:
            logger.warning(f"⚠️ Invalid password for {request.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        logger.info(f"✅ Login successful for {user.email}")
        
        # ✅ Generate and store token
        access_token = store_token(db, str(user.id), expires_in_days=30)
        logger.info(f"🔑 Token generated for {user.email}: {access_token[:20]}...")
        
        return TokenResponse(
            access_token=access_token,
            user={
                "id": str(user.id),
                "email": user.email,
                "display_name": user.display_name,
                "avatar_url": user.avatar_url,
                "created_at": user.created_at.isoformat()
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Login failed for {request.email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login failed: {str(e)}"
        )


# ==================== Google OAuth Endpoints ====================

@router.get("/google/login")
async def google_login():
    """
    Initiate Google OAuth flow
    Redirects user to Google consent page
    """
    logger.info("🔐 Initiating Google OAuth login")
    
    # Build Google OAuth authorization URL
    google_auth_url = (
        f"https://accounts.google.com/o/oauth2/v2/auth?"
        f"client_id={settings.GOOGLE_CLIENT_ID}&"
        f"redirect_uri={settings.GOOGLE_REDIRECT_URI}&"
        f"response_type=code&"
        f"scope=openid%20email%20profile&"
        f"access_type=offline&"
        f"prompt=consent"
    )
    
    logger.info(f"🔗 Redirecting to Google OAuth: {google_auth_url[:100]}...")
    
    return RedirectResponse(url=google_auth_url)


@router.get("/google/callback")
async def google_callback(
    code: str,
    db: Session = Depends(get_db)
):
    """
    Handle OAuth callback from Google
    Exchange authorization code for access token and create/login user
    
    ✅ Uses HTML redirect for maximum browser compatibility
    """
    logger.info(f"📥 Google OAuth callback received with code: {code[:20]}...")
    
    try:
        # ✅ Exchange authorization code for access token
        token_url = "https://oauth2.googleapis.com/token"
        token_data = {
            "code": code,
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "grant_type": "authorization_code",
        }

        async with httpx.AsyncClient() as client:
            logger.info("🔄 Exchanging code for access token...")
            token_response = await client.post(token_url, data=token_data)
            
            if token_response.status_code != 200:
                logger.error(f"❌ Token exchange failed: {token_response.text}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Failed to exchange authorization code"
                )
            
            tokens = token_response.json()
            
            # ✅ Get user info from Google
            userinfo_url = "https://www.googleapis.com/oauth2/v2/userinfo"
            headers = {"Authorization": f"Bearer {tokens['access_token']}"}
            userinfo_response = await client.get(userinfo_url, headers=headers)
            userinfo_response.raise_for_status()
            user_data = userinfo_response.json()

        logger.info(f"👤 User info from Google: {user_data.get('email')}")

        google_user_id = user_data["id"]
        email = user_data["email"]
        display_name = user_data.get("name", email.split('@')[0])
        avatar_url = user_data.get("picture")

        # ✅ Find or create user in database
        user = db.query(User).filter(User.google_id == google_user_id).first()
        
        if not user:
            # Check if email already exists (account created via email/password)
            user = db.query(User).filter(User.email == email).first()
            
            if user:
                # Link Google account to existing email account
                logger.info(f"🔗 Linking Google account to existing user: {email}")
                user.google_id = google_user_id
                user.avatar_url = avatar_url or user.avatar_url
                user.is_verified = True
                db.commit()
            else:
                # Create new user
                logger.info(f"➕ Creating new user from OAuth: {email}")
                user = User(
                    google_id=google_user_id,
                    email=email,
                    display_name=display_name,
                    avatar_url=avatar_url,
                    is_verified=True,
                    password_hash=None  # OAuth users don't need password
                )
                db.add(user)
                db.commit()
                db.refresh(user)
        else:
            # Update existing Google user info
            logger.info(f"🔄 Updating existing Google user: {email}")
            user.display_name = display_name or user.display_name
            user.avatar_url = avatar_url or user.avatar_url
            db.commit()

        # ✅ Generate and store internal token
        access_token = store_token(db, str(user.id), expires_in_days=30)
        frontend_url = f"{settings.FRONTEND_URL}/?token={access_token}"
        
        logger.info(f"✅ OAuth complete, redirecting to: {frontend_url}")

        # ✅ Return HTML page with JavaScript redirect (works on ALL browsers)
        html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="refresh" content="0; url={frontend_url}">
    <title>Login Successful - Redirecting...</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 100vh;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }}
        .container {{
            text-align: center;
            padding: 2rem;
            max-width: 400px;
        }}
        .icon {{
            font-size: 64px;
            margin-bottom: 1.5rem;
            animation: bounce 1s ease-in-out infinite;
        }}
        h1 {{
            font-size: 28px;
            font-weight: 600;
            margin-bottom: 0.5rem;
        }}
        p {{
            font-size: 16px;
            opacity: 0.9;
            margin-bottom: 2rem;
        }}
        .spinner {{
            border: 4px solid rgba(255, 255, 255, 0.3);
            border-radius: 50%;
            border-top-color: white;
            width: 50px;
            height: 50px;
            animation: spin 1s linear infinite;
            margin: 0 auto;
        }}
        @keyframes spin {{
            0% {{ transform: rotate(0deg); }}
            100% {{ transform: rotate(360deg); }}
        }}
        @keyframes bounce {{
            0%, 100% {{ transform: translateY(0); }}
            50% {{ transform: translateY(-10px); }}
        }}
        .footer {{
            margin-top: 2rem;
            font-size: 14px;
            opacity: 0.8;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="icon">✅</div>
        <h1>Login Successful!</h1>
        <p>Redirecting to NotebookLM...</p>
        <div class="spinner"></div>
        <div class="footer">
            <p>If you're not redirected automatically, <a href="{frontend_url}" style="color: white; text-decoration: underline;">click here</a>.</p>
        </div>
    </div>
    <script>
        // Immediate redirect with window.location.replace (no back button)
        console.log('✅ Google OAuth successful, redirecting to frontend with token...');
        window.location.replace("{frontend_url}");
    </script>
</body>
</html>
"""
        
        return HTMLResponse(content=html_content, status_code=200)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ OAuth callback error: {str(e)}")
        error_url = f"{settings.FRONTEND_URL}/login?error=oauth_failed"
        
        # Return error HTML page
        error_html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="refresh" content="3; url={error_url}">
    <title>Login Failed</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 100vh;
            background: #f5f5f5;
            color: #333;
        }}
        .container {{
            text-align: center;
            padding: 2rem;
            background: white;
            border-radius: 12px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            max-width: 400px;
        }}
        .icon {{
            font-size: 64px;
            margin-bottom: 1rem;
        }}
        h1 {{
            font-size: 24px;
            color: #e53e3e;
            margin-bottom: 0.5rem;
        }}
        p {{
            color: #666;
            margin-bottom: 1.5rem;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="icon">❌</div>
        <h1>Login Failed</h1>
        <p>There was an error during authentication.</p>
        <p>Redirecting back to login page...</p>
    </div>
    <script>
        setTimeout(function() {{
            window.location.replace("{error_url}");
        }}, 3000);
    </script>
</body>
</html>
"""
        
        return HTMLResponse(content=error_html, status_code=200)


@router.post("/google", response_model=TokenResponse)
async def google_login_jwt(request: GoogleLoginRequest, db: Session = Depends(get_db)):
    """
    Alternative Google OAuth login using JWT credential from frontend
    (Used if frontend uses Google Sign-In button library)
    """
    try:
        logger.info(f"🔵 Attempting Google login with JWT credential: {request.credential[:50]}...")
        
        # ✅ Verify Google token
        idinfo = id_token.verify_oauth2_token(
            request.credential,
            google_requests.Request(),
            settings.GOOGLE_CLIENT_ID
        )
        
        logger.info(f"✅ Token verified for user: {idinfo.get('email')}")
        
        if idinfo['iss'] not in ['accounts.google.com', 'https://accounts.google.com']:
            raise ValueError('Wrong issuer.')
        
        google_id = idinfo['sub']
        email = idinfo['email']
        display_name = idinfo.get('name')
        avatar_url = idinfo.get('picture')
        
        # ✅ Find or create user
        user = db.query(User).filter(User.google_id == google_id).first()
        
        if not user:
            # Check if email exists (user registered with password)
            user = db.query(User).filter(User.email == email).first()
            if user:
                # Link Google account to existing user
                logger.info(f"🔗 Linking Google account to existing user: {email}")
                user.google_id = google_id
                user.avatar_url = avatar_url or user.avatar_url
                user.is_verified = True
                db.commit()
            else:
                # Create new user
                logger.info(f"➕ Creating new user: {email}")
                user = User(
                    google_id=google_id,
                    email=email,
                    display_name=display_name,
                    avatar_url=avatar_url,
                    is_verified=True
                )
                db.add(user)
                db.commit()
                db.refresh(user)
        else:
            logger.info(f"👤 Existing Google user found: {email}")
        
        # ✅ Generate and store token
        access_token = store_token(db, str(user.id), expires_in_days=30)
        logger.info(f"✅ Google login successful for {email}, token: {access_token[:20]}...")
        
        return TokenResponse(
            access_token=access_token,
            user={
                "id": str(user.id),
                "email": user.email,
                "google_id": user.google_id,
                "display_name": user.display_name,
                "avatar_url": user.avatar_url,
                "created_at": user.created_at.isoformat()
            }
        )
        
    except ValueError as e:
        logger.error(f"❌ Token validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail=f"Invalid token: {str(e)}"
        )
    except Exception as e:
        logger.error(f"❌ Google login failed: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail=f"Login failed: {str(e)}"
        )


# ==================== User Info & Logout ====================

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """Get current authenticated user information"""
    logger.info(f"👤 Fetching user info for: {current_user.email}")
    return UserResponse(
        id=str(current_user.id),
        email=current_user.email,
        display_name=current_user.display_name,
        avatar_url=current_user.avatar_url,
        created_at=current_user.created_at.isoformat()
    )


@router.post("/logout")
async def logout(
    credentials = Depends(security),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Logout (revoke token)"""
    logger.info(f"🚪 Logging out user: {current_user.email}")
    revoke_token(db, credentials.credentials)
    logger.info(f"✅ Token revoked for {current_user.email}")
    return {"success": True, "message": "Logged out successfully"}