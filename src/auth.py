"""
Authentication Module
JWT token generation, validation, and user authentication
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import jwt
from passlib.context import CryptContext
from fastapi import HTTPException, Security, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

import sys

# Check if being imported from a package context
if '.' in __name__:
    from .config import settings
    from .logger import get_logger, log_security_event
else:
    from config import settings
    from logger import get_logger, log_security_event

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# HTTP Bearer for JWT
security = HTTPBearer()


class AuthHandler:
    """Authentication handler for JWT tokens"""

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password"""
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        return pwd_context.verify(plain_password, hashed_password)

    @staticmethod
    def create_access_token(
        data: Dict[str, Any], expires_delta: Optional[timedelta] = None
    ) -> str:
        """
        Create a JWT access token
        
        Args:
            data: Dictionary containing token payload
            expires_delta: Optional expiration time delta
            
        Returns:
            Encoded JWT token string
        """
        to_encode = data.copy()

        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(
                minutes=settings.jwt.access_token_expire_minutes
            )

        to_encode.update(
            {
                "exp": expire,
                "iat": datetime.utcnow(),
                "type": "access",
            }
        )

        encoded_jwt = jwt.encode(
            to_encode, settings.jwt.secret_key, algorithm=settings.jwt.algorithm
        )

        get_logger().info(
            "Access token created",
            user=data.get("sub"),
            expires_at=expire.isoformat(),
        )

        return encoded_jwt

    @staticmethod
    def decode_token(token: str) -> Dict[str, Any]:
        """
        Decode and validate a JWT token
        
        Args:
            token: JWT token string
            
        Returns:
            Decoded token payload
            
        Raises:
            HTTPException: If token is invalid or expired
        """
        try:
            payload = jwt.decode(
                token, settings.jwt.secret_key, algorithms=[settings.jwt.algorithm]
            )
            return payload
        except jwt.ExpiredSignatureError:
            log_security_event("token_expired", "JWT token has expired")
            raise HTTPException(status_code=401, detail="Token has expired")
        except jwt.InvalidTokenError as e:
            log_security_event("invalid_token", f"Invalid JWT token: {str(e)}")
            raise HTTPException(status_code=401, detail="Invalid token")

    @staticmethod
    def authenticate_user(username: str, password: str) -> Optional[Dict[str, Any]]:
        """
        Authenticate a user with username and password
        
        Args:
            username: Username
            password: Plain text password
            
        Returns:
            User data if authentication successful, None otherwise
        """
        # Simple authentication against admin credentials
        # In production, this should query a database
        if username == settings.admin.username:
            hashed_password = pwd_context.hash(settings.admin.password)
            if pwd_context.verify(password, hashed_password):
                get_logger().info("User authenticated successfully", username=username)
                return {
                    "username": username,
                    "role": "admin",
                    "permissions": ["read", "write", "admin"],
                }

        log_security_event("authentication_failed", f"Failed login attempt for user: {username}")
        return None


def verify_token(
    credentials: HTTPAuthorizationCredentials = Security(security),
) -> Dict[str, Any]:
    """
    Dependency to verify JWT token from Authorization header
    
    Args:
        credentials: HTTP Authorization credentials
        
    Returns:
        Decoded token payload
        
    Raises:
        HTTPException: If token is invalid
    """
    token = credentials.credentials
    payload = AuthHandler.decode_token(token)

    if not payload.get("sub"):
        log_security_event("invalid_token_payload", "Token missing 'sub' field")
        raise HTTPException(status_code=401, detail="Invalid token payload")

    return payload


def verify_api_key(api_key: Optional[str] = None) -> bool:
    """
    Verify API key if API key authentication is enabled
    
    Args:
        api_key: API key string
        
    Returns:
        True if valid or not required, False otherwise
    """
    if not settings.security.authorized_api_keys:
        # No API keys configured, allow all
        return True

    if not api_key:
        log_security_event("missing_api_key", "API key required but not provided")
        return False

    if api_key in settings.security.authorized_api_keys:
        return True

    log_security_event("invalid_api_key", "Invalid API key provided")
    return False


def get_current_user(token_payload: Dict[str, Any] = Depends(verify_token)) -> Dict[str, Any]:
    """
    Get current authenticated user from token
    
    Args:
        token_payload: Decoded JWT token payload
        
    Returns:
        User information dictionary
    """
    return {
        "username": token_payload.get("sub"),
        "role": token_payload.get("role", "user"),
        "permissions": token_payload.get("permissions", ["read"]),
    }


# Optional: Admin-only dependency
def require_admin(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """
    Dependency to require admin role
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        User information if admin
        
    Raises:
        HTTPException: If user is not admin
    """
    if current_user.get("role") != "admin":
        log_security_event(
            "unauthorized_access",
            f"User {current_user.get('username')} attempted admin action",
        )
        raise HTTPException(status_code=403, detail="Admin access required")

    return current_user