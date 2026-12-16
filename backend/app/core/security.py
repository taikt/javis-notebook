import secrets
from datetime import datetime, timedelta
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from loguru import logger

from app.core.database import get_db
from app.models.user import User
from app.models.token import Token

security = HTTPBearer()

# ❌ REMOVED in-memory storage
# _active_tokens: dict[str, str] = {}

def generate_token() -> str:
    """Generate a secure random token"""
    return secrets.token_urlsafe(32)

def store_token(db: Session, user_id: str, expires_in_days: int = 30) -> str:
    """Store token in database"""
    token = generate_token()
    expires_at = datetime.utcnow() + timedelta(days=expires_in_days)
    
    # Create a new token in the DB
    db_token = Token(
        user_id=user_id,
        token=token,
        expires_at=expires_at
    )
    db.add(db_token)
    db.commit()
    
    logger.debug(f"Stored token for user {user_id} (expires: {expires_at})")
    return token

def verify_token(db: Session, token: str) -> Optional[str]:
    """Verify token and return user_id"""
    db_token = db.query(Token).filter(Token.token == token).first()
    
    if not db_token:
        return None
    
    # Check expiry
    if db_token.expires_at and db_token.expires_at < datetime.utcnow():
        logger.debug(f"Token expired for user {db_token.user_id}")
        db.delete(db_token)
        db.commit()
        return None
    
    return str(db_token.user_id)

def revoke_token(db: Session, token: str) -> bool:
    """Revoke (delete) a token"""
    db_token = db.query(Token).filter(Token.token == token).first()
    if db_token:
        db.delete(db_token)
        db.commit()
        logger.debug(f"Revoked token for user {db_token.user_id}")
        return True
    return False

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """Get current authenticated user from Bearer token"""
    token = credentials.credentials
    
    logger.debug(f"Authenticating with token: {token[:20]}...")
    
    # ✅ Verify token from DB
    user_id = verify_token(db, token)
    
    if not user_id:
        logger.warning("Token not found or expired")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Get user
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        logger.warning(f"User not found for token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    logger.debug(f"Authenticated user: {user.email}")
    return user