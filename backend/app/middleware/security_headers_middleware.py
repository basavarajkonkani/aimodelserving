"""
Security Headers Middleware

Adds security headers to all HTTP responses to protect against common web vulnerabilities.
"""
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request, Response
from app.config import settings


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware that adds security headers to all responses.
    
    Headers added:
    - X-Content-Type-Options: Prevents MIME type sniffing
    - X-Frame-Options: Prevents clickjacking attacks
    - X-XSS-Protection: Enables browser XSS protection
    - Strict-Transport-Security: Enforces HTTPS connections
    - Content-Security-Policy: Restricts resource loading
    """
    
    async def dispatch(self, request: Request, call_next):
        """
        Process the request and add security headers to the response.
        
        Args:
            request: The incoming HTTP request
            call_next: The next middleware or route handler
            
        Returns:
            Response with security headers added
        """
        response = await call_next(request)
        
        # Prevent MIME type sniffing
        # This header prevents browsers from interpreting files as a different MIME type
        response.headers['X-Content-Type-Options'] = 'nosniff'
        
        # Prevent clickjacking attacks
        # DENY prevents the page from being displayed in a frame/iframe
        response.headers['X-Frame-Options'] = 'DENY'
        
        # Enable XSS protection in older browsers
        # Modern browsers have this enabled by default, but this ensures compatibility
        response.headers['X-XSS-Protection'] = '1; mode=block'
        
        # Enforce HTTPS connections (only if HTTPS is enabled)
        # max-age=31536000 means the browser should remember this for 1 year (365 days)
        # includeSubDomains applies the policy to all subdomains
        # preload allows the domain to be included in browser HSTS preload lists
        if settings.https_only:
            response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains; preload'
        
        # Content Security Policy
        # Restricts which resources can be loaded to prevent XSS and data injection attacks
        # default-src 'self': Only allow resources from the same origin
        # script-src 'self' 'unsafe-inline': Allow scripts from same origin and inline scripts
        # style-src 'self' 'unsafe-inline': Allow styles from same origin and inline styles
        # img-src 'self' data: https:: Allow images from same origin, data URIs, and HTTPS
        # font-src 'self': Allow fonts from same origin
        # connect-src 'self': Allow AJAX/WebSocket connections to same origin
        csp_policy = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self'; "
            "connect-src 'self'"
        )
        response.headers['Content-Security-Policy'] = csp_policy
        
        # Referrer Policy
        # Controls how much referrer information is sent with requests
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        # Permissions Policy (formerly Feature Policy)
        # Restricts which browser features can be used
        response.headers['Permissions-Policy'] = (
            'geolocation=(), '
            'microphone=(), '
            'camera=(), '
            'payment=(), '
            'usb=(), '
            'magnetometer=(), '
            'gyroscope=(), '
            'accelerometer=()'
        )
        
        return response
