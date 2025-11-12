# OAuth 2.0 and Security Implementation Guide

This document provides an overview of the OAuth 2.0 authentication and security hardening features implemented in the AI Model Serving System.

## Overview

The system now supports:

1. **OAuth 2.0 Authentication** - Integration with Google, GitHub, and Okta
2. **Security Headers** - Protection against common web vulnerabilities
3. **Secrets Management** - AWS Secrets Manager integration
4. **HTTPS Enforcement** - Automatic redirect and HSTS headers

## OAuth 2.0 Authentication

### Supported Providers

- **Google** - Using OpenID Connect
- **GitHub** - Using OAuth 2.0
- **Okta** - Using OpenID Connect

### Configuration

Set the following environment variables:

```bash
# Enable OAuth
OAUTH_ENABLED=true

# Choose provider: google, github, or okta
OAUTH_PROVIDER=google

# Provider credentials
OAUTH_CLIENT_ID=your-client-id
OAUTH_CLIENT_SECRET=your-client-secret

# Callback URL (must match provider configuration)
OAUTH_REDIRECT_URI=https://yourdomain.com/api/auth/callback
```

### Setting Up OAuth Providers

#### Google OAuth

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable Google+ API
4. Go to "Credentials" → "Create Credentials" → "OAuth 2.0 Client ID"
5. Configure consent screen
6. Add authorized redirect URI: `https://yourdomain.com/api/auth/callback`
7. Copy Client ID and Client Secret

#### GitHub OAuth

1. Go to GitHub Settings → Developer settings → OAuth Apps
2. Click "New OAuth App"
3. Set Authorization callback URL: `https://yourdomain.com/api/auth/callback`
4. Copy Client ID and Client Secret

#### Okta OAuth

1. Log in to Okta Admin Console
2. Go to Applications → Create App Integration
3. Choose "OIDC - OpenID Connect"
4. Choose "Web Application"
5. Add Sign-in redirect URI: `https://yourdomain.com/api/auth/callback`
6. Copy Client ID and Client Secret

### OAuth Flow

1. User clicks "Login with [Provider]" button
2. Frontend redirects to `/api/auth/oauth/login`
3. Backend redirects to OAuth provider's authorization page
4. User authenticates with provider
5. Provider redirects back to `/api/auth/callback` with authorization code
6. Backend exchanges code for access token
7. Backend retrieves user info from provider
8. Backend creates/updates user in database
9. Backend generates JWT token
10. Frontend receives JWT token and stores it

### API Endpoints

```
GET /api/auth/oauth/login
  - Initiates OAuth flow
  - Redirects to provider's authorization page

GET /api/auth/callback
  - OAuth callback endpoint
  - Exchanges code for token
  - Returns JWT token
```

### Frontend Integration

```javascript
// Initiate OAuth login
const handleOAuthLogin = () => {
  window.location.href = 'https://api.yourdomain.com/api/auth/oauth/login';
};

// Handle callback (extract token from URL)
useEffect(() => {
  const params = new URLSearchParams(window.location.search);
  const token = params.get('token');
  
  if (token) {
    localStorage.setItem('token', token);
    // Redirect to dashboard
    navigate('/dashboard');
  }
}, []);
```

### User Management

OAuth users are automatically created with:
- **Username**: Derived from email (e.g., `john.doe` from `john.doe@example.com`)
- **Email**: From OAuth provider
- **Role**: `viewer` (default for OAuth users)
- **Password**: Empty (OAuth users don't have passwords)

Admins can upgrade OAuth user roles through the user management interface.

## Security Headers

The system automatically adds the following security headers to all responses:

### X-Content-Type-Options

```
X-Content-Type-Options: nosniff
```

Prevents browsers from MIME-sniffing responses, reducing XSS attacks.

### X-Frame-Options

```
X-Frame-Options: DENY
```

Prevents the page from being displayed in frames/iframes, protecting against clickjacking.

### X-XSS-Protection

```
X-XSS-Protection: 1; mode=block
```

Enables browser XSS protection (for older browsers).

### Strict-Transport-Security (HSTS)

```
Strict-Transport-Security: max-age=31536000; includeSubDomains; preload
```

Forces browsers to use HTTPS for all future requests (when HTTPS_ONLY=true).

### Content-Security-Policy

```
Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline'; ...
```

Restricts which resources can be loaded, preventing XSS and data injection attacks.

### Referrer-Policy

```
Referrer-Policy: strict-origin-when-cross-origin
```

Controls how much referrer information is sent with requests.

### Permissions-Policy

```
Permissions-Policy: geolocation=(), microphone=(), camera=(), ...
```

Restricts which browser features can be used.

## Secrets Management

### Development

Secrets are loaded from environment variables or `.env` file:

```bash
DATABASE_URL=postgresql://user:pass@localhost/db
JWT_SECRET=your-secret-key
OAUTH_CLIENT_SECRET=your-oauth-secret
```

### Production (AWS Secrets Manager)

Secrets are automatically loaded from AWS Secrets Manager when `AWS_REGION` is set:

```python
from app.utils.secrets_manager import get_secrets_manager

secrets_mgr = get_secrets_manager()

# Get database credentials
db_secret = secrets_mgr.get_secret('prod/mlplatform/database')

# Get JWT secret
jwt_secret = secrets_mgr.get_secret('prod/mlplatform/jwt')
```

### Secret Rotation

```python
from app.utils.secrets_manager import get_secrets_manager

secrets_mgr = get_secrets_manager()

# Rotate database password
new_credentials = {
    'username': 'mlplatform_user',
    'password': 'new_secure_password',
    'host': 'db.example.com',
    'port': '5432',
    'database': 'mlserving'
}

secrets_mgr.rotate_secret('prod/mlplatform/database', new_credentials)
```

## HTTPS Enforcement

### Application-Level

When `HTTPS_ONLY=true`, the application:

1. Redirects all HTTP requests to HTTPS (301 redirect)
2. Adds HSTS header to responses
3. Trusts `X-Forwarded-Proto` header from load balancers

### Ingress-Level

The Kubernetes Ingress is configured with:

```yaml
annotations:
  nginx.ingress.kubernetes.io/ssl-redirect: "true"
  nginx.ingress.kubernetes.io/force-ssl-redirect: "true"
  cert-manager.io/cluster-issuer: letsencrypt-prod
```

### Certificate Management

Certificates are automatically managed by cert-manager:

- Automatic issuance from Let's Encrypt
- Automatic renewal before expiration
- Support for multiple domains

## Security Checklist

### Authentication & Authorization

- [x] OAuth 2.0 integration with major providers
- [x] JWT token-based authentication
- [x] Role-based access control (RBAC)
- [x] CSRF protection for OAuth flow
- [x] Secure session management

### Data Protection

- [x] HTTPS enforcement
- [x] HSTS headers with preload
- [x] Secrets stored in AWS Secrets Manager
- [x] No hardcoded credentials in code
- [x] Environment-specific secrets

### Web Security

- [x] Security headers (CSP, X-Frame-Options, etc.)
- [x] XSS protection
- [x] Clickjacking protection
- [x] MIME-sniffing protection
- [x] Referrer policy

### Infrastructure

- [x] TLS/SSL certificates with cert-manager
- [x] Automatic certificate renewal
- [x] Rate limiting at ingress level
- [x] CORS configuration

## Testing

### Testing OAuth Flow

1. Start the application with OAuth enabled:

```bash
export OAUTH_ENABLED=true
export OAUTH_PROVIDER=google
export OAUTH_CLIENT_ID=your-client-id
export OAUTH_CLIENT_SECRET=your-client-secret
export OAUTH_REDIRECT_URI=http://localhost:8000/api/auth/callback

uvicorn app.main:app --reload
```

2. Navigate to `http://localhost:8000/api/auth/oauth/login`
3. Complete OAuth flow with provider
4. Verify JWT token is returned

### Testing Security Headers

```bash
curl -I https://api.yourdomain.com/health

# Should see headers:
# X-Content-Type-Options: nosniff
# X-Frame-Options: DENY
# Strict-Transport-Security: max-age=31536000; includeSubDomains; preload
# Content-Security-Policy: ...
```

### Testing HTTPS Redirect

```bash
# HTTP request should redirect to HTTPS
curl -I http://api.yourdomain.com/health

# Should return 301 redirect to https://
```

### Testing Secrets Manager

```python
# Test AWS Secrets Manager integration
from app.utils.secrets_manager import get_secrets_manager

secrets_mgr = get_secrets_manager()
db_secret = secrets_mgr.get_secret('prod/mlplatform/database')
print(db_secret)
```

## Troubleshooting

### OAuth Login Fails

**Error**: "Invalid state parameter"

**Solution**: Ensure session middleware is configured and cookies are enabled.

**Error**: "Email not provided by OAuth provider"

**Solution**: Check OAuth scope includes email permission.

### Security Headers Not Applied

**Error**: Headers missing in response

**Solution**: Verify SecurityHeadersMiddleware is added to application:

```python
app.add_middleware(SecurityHeadersMiddleware)
```

### HTTPS Redirect Loop

**Error**: Too many redirects

**Solution**: Ensure `X-Forwarded-Proto` header is set by load balancer/ingress.

### Secrets Manager Access Denied

**Error**: "AccessDeniedException"

**Solution**: Verify IAM role has `secretsmanager:GetSecretValue` permission.

## References

- [OAuth 2.0 RFC](https://tools.ietf.org/html/rfc6749)
- [OpenID Connect Specification](https://openid.net/specs/openid-connect-core-1_0.html)
- [OWASP Security Headers](https://owasp.org/www-project-secure-headers/)
- [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/)
- [cert-manager Documentation](https://cert-manager.io/docs/)
