"""Password hashing and verification utilities"""
from passlib.context import CryptContext
from loguru import logger

# ✅ Configure CryptContext with bcrypt
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12  # Default rounds for security
)

def hash_password(password: str) -> str:
    """
    Hash password using bcrypt.
    
    Args:
        password: Plain text password
        
    Returns:
        Hashed password string
        
    Raises:
        ValueError: If password is too long or hashing fails
    """
    try:
        # ✅ Validate password length (bcrypt limit: 72 bytes)
        password_bytes = password.encode('utf-8')
        if len(password_bytes) > 72:
            raise ValueError(
                f"Password is too long ({len(password_bytes)} bytes). "
                f"Maximum is 72 bytes (bcrypt limitation)"
            )
        
        # ✅ Hash password
        hashed = pwd_context.hash(password)
        logger.debug(f"✅ Password hashed successfully (length: {len(hashed)})")
        return hashed
        
    except ValueError:
        # Re-raise validation errors
        raise
    except Exception as e:
        logger.error(f"❌ Password hashing failed: {str(e)}")
        raise ValueError(f"Failed to hash password: {str(e)}")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash.
    
    Args:
        plain_password: Plain text password to verify
        hashed_password: Hashed password from database
        
    Returns:
        True if password matches, False otherwise
    """
    try:
        # ✅ Truncate password if needed (for backward compatibility)
        password_bytes = plain_password.encode('utf-8')
        if len(password_bytes) > 72:
            logger.warning(
                f"⚠️ Password truncated from {len(password_bytes)} to 72 bytes for verification"
            )
            # Decode back to string after truncating bytes
            plain_password = password_bytes[:72].decode('utf-8', errors='ignore')
        
        # ✅ Verify password
        is_valid = pwd_context.verify(plain_password, hashed_password)
        logger.debug(f"🔐 Password verification result: {is_valid}")
        return is_valid
        
    except Exception as e:
        logger.error(f"❌ Password verification error: {str(e)}")
        return False


def is_strong_password(password: str) -> tuple[bool, str]:
    """
    Check if password meets strength requirements.
    
    Args:
        password: Password to check
        
    Returns:
        Tuple of (is_valid, error_message)
        - (True, "") if password is strong
        - (False, "error message") if password is weak
    """
    # ✅ Check minimum length
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    
    # ✅ Check maximum length (bcrypt limit)
    password_bytes = password.encode('utf-8')
    if len(password_bytes) > 72:
        return False, f"Password is too long ({len(password_bytes)} bytes). Maximum is 72 bytes"
    
    # ✅ Check for uppercase letter
    if not any(c.isupper() for c in password):
        return False, "Password must contain at least one uppercase letter"
    
    # ✅ Check for lowercase letter
    if not any(c.islower() for c in password):
        return False, "Password must contain at least one lowercase letter"
    
    # ✅ Check for digit
    if not any(c.isdigit() for c in password):
        return False, "Password must contain at least one digit"
    
    # ✅ All checks passed
    return True, ""


def needs_update(hashed_password: str) -> bool:
    """
    Check if a hashed password needs to be updated.
    
    This is useful when you change bcrypt rounds or other settings.
    
    Args:
        hashed_password: Hashed password from database
        
    Returns:
        True if password needs rehashing, False otherwise
    """
    try:
        return pwd_context.needs_update(hashed_password)
    except Exception as e:
        logger.error(f"❌ Error checking if password needs update: {str(e)}")
        return False