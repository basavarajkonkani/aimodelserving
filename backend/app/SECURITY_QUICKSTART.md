# Security Features Quick Start Guide

Quick reference for the OAuth 2.0 and security features implemented in the AI Model Serving System.

## Quick Setup

### 1. Enable OAuth (Optional)

```bash
# .env file
OAUTH_ENABLED=true
OAUTH_PROVIDER=google  # or github, okta
OAUTH_CLIENT_ID=your-client-id
OAUTH_CLIENT_SECRET=your-client-secret
OAUTH_REDIRECT_URI=http://localhost:8000/api/auth/callback
```

### 2. Enable HTTPS Enforcement (Production)

```bash
# .env file
HTTPS_ONLY=true
```

### 3. Configure Secrets (Production)

```bash
# Use AWS Secrets Manager
export AWS_REGION=us-east-1

# Or use environment variables
export DATABASE_URL=postgresql://user:pass@host/db
export JWT_SECRET=your-secret-key
```

## Features Overview

| Feature | Status | Configuration |
|---------|--------|---------------|
| OAuth 2.0 (Google) | ✅ | `OAUTH_PROVIDER=google` |
| OAuth 2.0 (GitHub) | ✅ | `OAUTH_PROVIDER=github` |
| OAuth 2.0 (Okta) | ✅ | `OAUTH_PROVIDER=okta` |
| Security Headers | ✅ | Always enabled |
| HTTPS Redirect | ✅ | `HTTPS_ONLY=true` |
| HSTS Headers | ✅ | `HTTPS_ONLY=true` |
| AWS Secrets Manager | ✅ | Set `AWS_REGION` |
| Kubernetes Secrets | ✅ | Via Helm values |

## API Endpoints

### OAuth Authentication

```bash
# Initiate OAuth login
GET /api/auth/oauth/login

# OAuth callback (automatic)
GET /api/auth/callback?code=xxx&state=xxx
```

### Traditional Authentication

```bash
# Login with username/password
POST /api/auth/login
{
  "username": "admin",
  "password": "password"
}

# Get current user
GET /api/auth/me
Authorization: Bearer <token>
```

## Testing

### Test OAuth Flow

```bash
# Start server
uvicorn app.main:app --reload

# Open browser
open http://localhost:8000/api/auth/oauth/login
```

### Test Security Headers

```bash
curl -I http://localhost:8000/health

# Expected headers:
# X-Content-Type-Options: nosniff
# X-Frame-Options: DENY
# Content-Security-Policy: ...
```

### Test HTTPS Redirect

```bash
# Enable HTTPS enforcement
export HTTPS_ONLY=true

# Test redirect
curl -I http://localhost:8000/health
# Should return 301 redirect
```

## Middleware Stack

The application uses the following middleware (in order):

1. **SessionMiddleware** - OAuth state management
2. **CORSMiddleware** - Cross-origin requests
3. **HTTPSRedirectMiddleware** - HTTP to HTTPS redirect
4. **SecurityHeadersMiddleware** - Security headers
5. **LoggingMiddleware** - Request logging
6. **RateLimitMiddleware** - Rate limiting
7. **AuthMiddleware** - JWT validation

## Security Headers Applied

```
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
Strict-Transport-Security: max-age=31536000; includeSubDomains; preload
Content-Security-Policy: default-src 'self'; ...
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: geolocation=(), microphone=(), ...
```

## Kubernetes Deployment

### Enable OAuth

```yaml
# values.yaml
backend:
  env:
    OAUTH_ENABLED: "true"
    OAUTH_PROVIDER: "google"
    OAUTH_CLIENT_ID: "your-client-id"
    OAUTH_REDIRECT_URI: "https://api.yourdomain.com/api/auth/callback"

secrets:
  oauthClientSecret: "your-client-secret"
```

### Enable HTTPS

```yaml
# values.yaml
backend:
  env:
    HTTPS_ONLY: "true"

ingress:
  enabled: true
  className: nginx
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-prod
  tls:
    - secretName: ml-platform-tls
      hosts:
        - api.yourdomain.com
```

## Common Issues

### OAuth: "Invalid state parameter"

**Cause**: Session cookie not set or expired

**Fix**: Ensure cookies are enabled and session middleware is configured

### Security Headers: Not appearing

**Cause**: Middleware not added or wrong order

**Fix**: Verify `SecurityHeadersMiddleware` is in middleware stack

### HTTPS: Redirect loop

**Cause**: Load balancer not setting X-Forwarded-Proto

**Fix**: Configure load balancer to set header or disable HTTPS_ONLY

### Secrets: Access denied

**Cause**: Missing IAM permissions

**Fix**: Add `secretsmanager:GetSecretValue` permission to IAM role

## Documentation

- [OAuth & Security Guide](./README_OAUTH_SECURITY.md) - Comprehensive guide
- [Secrets Management](./README_SECRETS_MANAGEMENT.md) - Secrets setup
- [HTTPS Setup](./README_HTTPS_SETUP.md) - TLS/SSL configuration

## Support

For issues or questions:
1. Check the documentation files
2. Review application logs
3. Verify environment variables
4. Test with curl/Postman
