from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Optional
import redis
import time
from app.config import settings
from app.models.user import UserRole


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Redis-backed rate limiting middleware.
    
    Rate limits:
    - Unauthenticated: 10 requests/minute per IP
    - Authenticated: 1000 requests/hour per user
    - Admin: Exempt from rate limiting
    """
    
    def __init__(self, app):
        super().__init__(app)
        self.redis_client = redis.from_url(settings.redis_url, decode_responses=True)
        
        # Rate limit configurations
        self.unauthenticated_limit = 10
        self.unauthenticated_window = 60  # 1 minute in seconds
        
        self.authenticated_limit = 1000
        self.authenticated_window = 3600  # 1 hour in seconds
    
    async def dispatch(self, request: Request, call_next):
        # Check if user is authenticated and get role
        user_id = getattr(request.state, "user_id", None)
        user_role = getattr(request.state, "role", None)
        
        # Exempt admin users from rate limiting
        if user_role == UserRole.admin.value:
            response = await call_next(request)
            return response
        
        # Determine rate limit key and limits
        if user_id:
            # Authenticated user - rate limit by user ID
            rate_limit_key = f"rate_limit:user:{user_id}"
            limit = self.authenticated_limit
            window = self.authenticated_window
        else:
            # Unauthenticated - rate limit by IP address
            client_ip = self._get_client_ip(request)
            rate_limit_key = f"rate_limit:ip:{client_ip}"
            limit = self.unauthenticated_limit
            window = self.unauthenticated_window
        
        # Check rate limit
        is_allowed, retry_after = self._check_rate_limit(rate_limit_key, limit, window)
        
        if not is_allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Please retry after {retry_after} seconds.",
                headers={"Retry-After": str(retry_after)}
            )
        
        response = await call_next(request)
        return response
    
    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP address from request."""
        # Check for X-Forwarded-For header (proxy/load balancer)
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            # Take the first IP in the chain
            return forwarded_for.split(",")[0].strip()
        
        # Check for X-Real-IP header
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        # Fall back to direct client IP
        return request.client.host if request.client else "unknown"
    
    def _check_rate_limit(self, key: str, limit: int, window: int) -> tuple[bool, int]:
        """
        Check if request is within rate limit using sliding window algorithm.
        
        Returns:
            tuple: (is_allowed, retry_after_seconds)
        """
        try:
            current_time = int(time.time())
            window_start = current_time - window
            
            # Use Redis sorted set for sliding window
            # Score is timestamp, member is unique request ID
            pipe = self.redis_client.pipeline()
            
            # Remove old entries outside the window
            pipe.zremrangebyscore(key, 0, window_start)
            
            # Count requests in current window
            pipe.zcard(key)
            
            # Add current request
            pipe.zadd(key, {f"{current_time}:{id(self)}": current_time})
            
            # Set expiration on the key
            pipe.expire(key, window)
            
            results = pipe.execute()
            request_count = results[1]  # Count before adding current request
            
            if request_count >= limit:
                # Get the oldest request timestamp in the window
                oldest = self.redis_client.zrange(key, 0, 0, withscores=True)
                if oldest:
                    oldest_timestamp = int(oldest[0][1])
                    retry_after = oldest_timestamp + window - current_time
                    return False, max(1, retry_after)
                return False, window
            
            return True, 0
            
        except redis.RedisError as e:
            # If Redis is unavailable, allow the request (fail open)
            # Log the error in production
            print(f"Redis error in rate limiting: {e}")
            return True, 0
