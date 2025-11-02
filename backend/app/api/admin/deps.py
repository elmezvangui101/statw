"""Admin API dependencies for authentication and authorization."""
from typing import Dict, Any, Optional
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.config import settings

security = HTTPBearer(auto_error=False)


async def get_current_admin_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Dict[str, Any]:
    """
    Get current authenticated admin user.
    
    In production, this would validate JWT tokens against a user database
    and check for admin permissions.
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # For demo purposes, accept a mock admin token
    # In production, validate the JWT token here
    if credentials.credentials == "admin-token" or credentials.credentials == settings.SECRET_KEY:
        return {
            "user_id": "admin-001",
            "username": "admin",
            "roles": ["admin"],
            "permissions": ["read", "write", "admin"],
            "authenticated": True
        }
    
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )