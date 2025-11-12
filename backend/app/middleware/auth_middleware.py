from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Optional
from app.utils.jwt import decode_access_token
import uuid


class AuthMiddleware(BaseHTTPMiddleware):
    """
    Middleware to extract and validate JWT tokens from Authorization header.
    
    This middleware runs on every request and adds user information to the request state
    if a valid token is present. It does not enforce authentication - that's handled by
    the route dependencies.
    """
    
    async def dispatch(self, request: Request, call_next):
        # Extract token from Authorization header
        auth_header = request.headers.get("Authorization")
        
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            payload = decode_access_token(token)
            
            if payload:
                # Add user info to request state for logging/monitoring
                request.state.user_id = payload.get("sub")
                request.state.username = payload.get("username")
                request.state.role = payload.get("role")
            else:
                # Token is invalid but we don't reject here - let route dependencies handle it
                request.state.user_id = None
        else:
            request.state.user_id = None
        
        response = await call_next(request)
        return response
