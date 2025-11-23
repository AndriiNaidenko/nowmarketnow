"""
Authentication module with JWT tokens
"""
import os
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional
import secrets
import bcrypt
import jwt
from fastapi import HTTPException, Header
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET')
if not JWT_SECRET:
    raise ValueError("JWT_SECRET must be set in environment variables!")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_DAYS = 30


def hash_password(password: str) -> str:
    """Hash password using bcrypt"""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')


def verify_password(password: str, password_hash: str) -> bool:
    """Verify password against hash"""
    try:
        return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
    except Exception as e:
        logger.error(f"Password verification error: {e}")
        return False


def create_access_token(user_id: str, email: str) -> str:
    """Create JWT access token"""
    expiration = datetime.now(timezone.utc) + timedelta(days=JWT_EXPIRATION_DAYS)
    
    payload = {
        "user_id": user_id,
        "email": email,
        "exp": expiration.timestamp(),
        "iat": datetime.now(timezone.utc).timestamp()
    }
    
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return token


def verify_access_token(token: str) -> Optional[dict]:
    """Verify JWT token and return payload"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        logger.warning("Token expired")
        return None
    except jwt.InvalidTokenError as e:
        logger.warning(f"Invalid token: {e}")
        return None


def get_current_user(authorization: Optional[str] = Header(None)) -> Optional[dict]:
    """Extract user from Authorization header"""
    if not authorization:
        return None
    
    # Extract token from "Bearer <token>"
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    
    token = parts[1]
    return verify_access_token(token)


def generate_reset_token() -> str:
    """Generate secure password reset token"""
    return secrets.token_urlsafe(32)


async def check_user_premium(db, user_id: str) -> bool:
    """Check if user has active premium"""
    try:
        user = await db.users.find_one({"id": user_id})
        
        if not user:
            return False
        
        is_premium = user.get("is_premium", False)
        premium_until_str = user.get("premium_until")
        
        # Check if premium expired
        if is_premium and premium_until_str:
            premium_until = datetime.fromisoformat(premium_until_str)
            now = datetime.now(timezone.utc)
            
            if now > premium_until:
                # Expired - deactivate
                await db.users.update_one(
                    {"id": user_id},
                    {"$set": {"is_premium": False}}
                )
                return False
        
        return is_premium
        
    except Exception as e:
        logger.error(f"Error checking premium status: {e}")
        return False
