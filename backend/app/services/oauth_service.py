"""
OAuth 2.0 service for handling authentication with external providers.

Supports Google, GitHub, and Okta OAuth providers with authorization code flow.
"""
from authlib.integrations.starlette_client import OAuth
from fastapi import HTTPException, status
from app.config import settings
from typing import Dict, Optional
import httpx


# Initialize OAuth client
oauth = OAuth()

# Register OAuth providers based on configuration
if settings.oauth_enabled:
    if settings.oauth_provider == "google":
        oauth.register(
            name='google',
            client_id=settings.oauth_client_id,
            client_secret=settings.oauth_client_secret,
            server_metadata_url=settings.oauth_google_server_metadata_url,
            client_kwargs={
                'scope': 'openid email profile',
                'prompt': 'select_account'
            }
        )
    elif settings.oauth_provider == "github":
        oauth.register(
            name='github',
            client_id=settings.oauth_client_id,
            client_secret=settings.oauth_client_secret,
            authorize_url=settings.oauth_github_authorize_url,
            access_token_url=settings.oauth_github_access_token_url,
            api_base_url=settings.oauth_github_api_base_url,
            client_kwargs={'scope': 'user:email'}
        )
    elif settings.oauth_provider == "okta":
        # Okta requires domain-specific configuration
        # The server_metadata_url should be set in environment variables
        oauth.register(
            name='okta',
            client_id=settings.oauth_client_id,
            client_secret=settings.oauth_client_secret,
            server_metadata_url=f"{settings.oauth_redirect_uri.split('/api')[0]}/.well-known/openid-configuration",
            client_kwargs={'scope': 'openid email profile'}
        )


async def get_oauth_user_info(token: Dict) -> Dict:
    """
    Extract user information from OAuth token.
    
    Args:
        token: OAuth token response containing access_token and optionally userinfo
        
    Returns:
        Dictionary with user information (email, name, etc.)
        
    Raises:
        HTTPException: If user info cannot be retrieved
    """
    try:
        if settings.oauth_provider == "google":
            # Google returns userinfo in the token response
            if 'userinfo' in token:
                return token['userinfo']
            else:
                # Fallback: fetch from userinfo endpoint
                async with httpx.AsyncClient() as client:
                    response = await client.get(
                        'https://www.googleapis.com/oauth2/v3/userinfo',
                        headers={'Authorization': f"Bearer {token['access_token']}"}
                    )
                    response.raise_for_status()
                    return response.json()
                    
        elif settings.oauth_provider == "github":
            # GitHub requires separate API calls for user info
            async with httpx.AsyncClient() as client:
                # Get user profile
                user_response = await client.get(
                    'https://api.github.com/user',
                    headers={
                        'Authorization': f"Bearer {token['access_token']}",
                        'Accept': 'application/json'
                    }
                )
                user_response.raise_for_status()
                user_data = user_response.json()
                
                # Get user email (may be private)
                email_response = await client.get(
                    'https://api.github.com/user/emails',
                    headers={
                        'Authorization': f"Bearer {token['access_token']}",
                        'Accept': 'application/json'
                    }
                )
                email_response.raise_for_status()
                emails = email_response.json()
                
                # Find primary email
                primary_email = next(
                    (e['email'] for e in emails if e['primary']),
                    emails[0]['email'] if emails else user_data.get('email')
                )
                
                return {
                    'email': primary_email,
                    'name': user_data.get('name') or user_data.get('login'),
                    'sub': str(user_data['id']),
                    'picture': user_data.get('avatar_url')
                }
                
        elif settings.oauth_provider == "okta":
            # Okta returns userinfo in the token response
            if 'userinfo' in token:
                return token['userinfo']
            else:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve user info from Okta"
                )
                
    except httpx.HTTPError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve user information: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"OAuth user info error: {str(e)}"
        )


def get_oauth_client():
    """
    Get the configured OAuth client.
    
    Returns:
        OAuth client instance for the configured provider
        
    Raises:
        HTTPException: If OAuth is not enabled
    """
    if not settings.oauth_enabled:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="OAuth authentication is not enabled"
        )
    
    provider = settings.oauth_provider
    if provider not in ['google', 'github', 'okta']:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unsupported OAuth provider: {provider}"
        )
    
    return getattr(oauth, provider)
