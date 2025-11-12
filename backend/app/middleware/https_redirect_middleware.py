"""
HTTPS Redirect Middleware

Enforces HTTPS connections by redirecting HTTP requests to HTTPS.
"""
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request
from fastapi.responses import RedirectResponse
from app.config import settings


class HTTPSRedirectMiddleware(BaseHTTPMiddleware):
    """
    Middleware that redirects HTTP requests to HTTPS.
    
    Only active when settings.https_only is True.
    Useful for production environments to enforce secure connections.
    """
    
    async def dispatch(self, request: Request, call_next):
        """
        Process the request and redirect to HTTPS if necessary.
        
        Args:
            request: The incoming HTTP request
            call_next: The next middleware or route handler
            
        Returns:
            Redirect response to HTTPS or normal response
        """
        # Only enforce HTTPS if configured
        if not settings.https_only:
            return await call_next(request)
        
        # Check if request is already HTTPS
        # Check both the scheme and X-Forwarded-Proto header (for proxies/load balancers)
        scheme = request.url.scheme
        forwarded_proto = request.headers.get('X-Forwarded-Proto', '').lower()
        
        # If behind a proxy, trust the X-Forwarded-Proto header
        if forwarded_proto:
            is_https = forwarded_proto == 'https'
        else:
            is_https = scheme == 'https'
        
        # If not HTTPS, redirect to HTTPS
        if not is_https:
            # Build HTTPS URL
            https_url = str(request.url).replace('http://', 'https://', 1)
            
            # Return permanent redirect (301)
            return RedirectResponse(
                url=https_url,
                status_code=301
            )
        
        # Request is already HTTPS, continue processing
        return await call_next(request)
