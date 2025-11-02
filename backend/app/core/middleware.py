"""Rate limiting middleware."""
import time
from typing import Dict, Tuple
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings
from app.core.redis import redis_client


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware using Redis.
    Implements token bucket algorithm for rate limiting.
    """
    
    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for health checks
        if request.url.path in ["/health", "/api/health"]:
            return await call_next(request)
        
        # Get user tier from request state (set by auth middleware)
        user_tier = getattr(request.state, "user_tier", "free")
        
        # Get rate limit for tier
        if user_tier == "admin":
            rate_limit = settings.RATE_LIMIT_ADMIN
        elif user_tier in ["premium", "pro"]:
            rate_limit = settings.RATE_LIMIT_PREMIUM
        else:
            rate_limit = settings.RATE_LIMIT_FREE
        
        # Get identifier (user ID or IP)
        identifier = getattr(request.state, "user_id", None)
        if not identifier:
            # Use IP address for unauthenticated requests
            identifier = request.client.host
        
        # Check rate limit
        is_allowed, remaining = await self._check_rate_limit(
            identifier,
            rate_limit
        )
        
        if not is_allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please try again later.",
                headers={
                    "X-RateLimit-Limit": str(rate_limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(time.time()) + 60)
                }
            )
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(rate_limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(int(time.time()) + 60)
        
        return response
    
    async def _check_rate_limit(
        self,
        identifier: str,
        rate_limit: int
    ) -> Tuple[bool, int]:
        """
        Check if request is within rate limit.
        
        Args:
            identifier: User ID or IP address
            rate_limit: Maximum requests per minute
            
        Returns:
            Tuple of (is_allowed, remaining_requests)
        """
        if not redis_client.redis:
            # If Redis is not available, allow request
            return True, rate_limit
        
        current_minute = int(time.time() / 60)
        key = f"rate_limit:{identifier}:{current_minute}"
        
        try:
            # Increment counter
            current = await redis_client.redis.incr(key)
            
            # Set expiry on first request
            if current == 1:
                await redis_client.redis.expire(key, 60)
            
            # Check if over limit
            if current > rate_limit:
                return False, 0
            
            return True, rate_limit - current
        except Exception:
            # On error, allow request
            return True, rate_limit
