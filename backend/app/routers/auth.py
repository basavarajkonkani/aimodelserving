from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.repositories.user_repository import UserRepository
from app.utils.password import verify_password
from app.utils.jwt import create_access_token, decode_access_token
from app.schemas.auth import LoginRequest, TokenResponse, UserResponse
from app.models.user import User, UserRole
from app.dependencies.auth import get_current_user
from app.services.oauth_service import get_oauth_client, get_oauth_user_info
from app.config import settings
from typing import Optional
import uuid
import secrets

router = APIRouter(prefix="/api/auth", tags=["authentication"])


@router.post("/login", response_model=TokenResponse)
async def login(
    credentials: LoginRequest,
    db: Session = Depends(get_db)
):
    """
    Authenticate user and generate JWT token.
    
    Validates credentials and returns a JWT token with 24-hour expiration.
    """
    user_repo = UserRepository(db)
    user = user_repo.get_by_username(credentials.username)
    
    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    access_token = create_access_token(
        user_id=user.id,
        username=user.username,
        role=user.role
    )
    
    return TokenResponse(access_token=access_token)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    token: str,
    db: Session = Depends(get_db)
):
    """
    Refresh an existing JWT token.
    
    Validates the current token and issues a new one with extended expiration.
    """
    payload = decode_access_token(token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    user_id = uuid.UUID(payload["sub"])
    user_repo = UserRepository(db)
    user = user_repo.get_by_id(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    new_token = create_access_token(
        user_id=user.id,
        username=user.username,
        role=user.role
    )
    
    return TokenResponse(access_token=new_token)


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get current authenticated user information.
    
    Returns user details based on the JWT token.
    """
    return current_user


@router.get("/oauth/login")
async def oauth_login(request: Request):
    """
    Initiate OAuth 2.0 authorization code flow.
    
    Redirects the user to the OAuth provider's authorization page.
    Requires OAuth to be enabled in configuration.
    """
    if not settings.oauth_enabled:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="OAuth authentication is not enabled"
        )
    
    oauth_client = get_oauth_client()
    redirect_uri = settings.oauth_redirect_uri
    
    # Generate and store state for CSRF protection
    state = secrets.token_urlsafe(32)
    request.session['oauth_state'] = state
    
    return await oauth_client.authorize_redirect(request, redirect_uri, state=state)


@router.get("/callback")
async def oauth_callback(
    request: Request,
    db: Session = Depends(get_db)
):
    """
    OAuth 2.0 callback endpoint.
    
    Exchanges authorization code for access token and creates/updates user.
    Returns JWT token for API authentication.
    """
    if not settings.oauth_enabled:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="OAuth authentication is not enabled"
        )
    
    oauth_client = get_oauth_client()
    
    try:
        # Verify state parameter for CSRF protection
        state = request.query_params.get('state')
        stored_state = request.session.get('oauth_state')
        
        if not state or state != stored_state:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid state parameter - possible CSRF attack"
            )
        
        # Exchange authorization code for access token
        token = await oauth_client.authorize_access_token(request)
        
        # Get user information from OAuth provider
        user_info = await get_oauth_user_info(token)
        
        # Extract user details
        email = user_info.get('email')
        name = user_info.get('name', email.split('@')[0] if email else 'Unknown')
        oauth_sub = user_info.get('sub')
        
        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email not provided by OAuth provider"
            )
        
        # Find or create user
        user_repo = UserRepository(db)
        user = user_repo.get_by_email(email)
        
        if not user:
            # Create new user with OAuth authentication
            # Default role is viewer for OAuth users
            username = email.split('@')[0]
            
            # Ensure username is unique
            counter = 1
            original_username = username
            while user_repo.get_by_username(username):
                username = f"{original_username}{counter}"
                counter += 1
            
            user = user_repo.create(
                username=username,
                email=email,
                password_hash="",  # No password for OAuth users
                role=UserRole.viewer
            )
        
        # Generate JWT token
        access_token = create_access_token(
            user_id=user.id,
            username=user.username,
            role=user.role
        )
        
        # Clear session state
        request.session.pop('oauth_state', None)
        
        # Redirect to frontend with token
        # In production, this should redirect to the frontend URL with the token
        frontend_url = settings.oauth_redirect_uri.replace('/api/auth/callback', '')
        return RedirectResponse(
            url=f"{frontend_url}?token={access_token}",
            status_code=status.HTTP_302_FOUND
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"OAuth authentication failed: {str(e)}"
        )
