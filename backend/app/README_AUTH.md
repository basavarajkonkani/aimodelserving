# Authentication and Authorization System

This document describes the authentication and authorization implementation for the AI Model Serving System.

## Components

### 1. Password Utilities (`app/utils/password.py`)
- `hash_password(password: str)` - Hash passwords using bcrypt
- `verify_password(plain_password: str, hashed_password: str)` - Verify password against hash

### 2. JWT Utilities (`app/utils/jwt.py`)
- `create_access_token(user_id, username, role)` - Generate JWT tokens with 24-hour expiration
- `decode_access_token(token)` - Decode and validate JWT tokens

### 3. User Repository (`app/repositories/user_repository.py`)
CRUD operations for user management:
- `create(username, email, password, role)` - Create new user with hashed password
- `get_by_id(user_id)` - Get user by ID
- `get_by_username(username)` - Get user by username
- `get_by_email(email)` - Get user by email
- `get_all(skip, limit)` - Get all users with pagination
- `update(user_id, ...)` - Update user information
- `delete(user_id)` - Delete user

### 4. Authentication Endpoints (`app/routers/auth.py`)

#### POST /api/auth/login
Authenticate user and generate JWT token.

**Request:**
```json
{
  "username": "john_doe",
  "password": "secure_password"
}
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 86400
}
```

#### POST /api/auth/refresh
Refresh an existing JWT token.

**Request:**
```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 86400
}
```

#### GET /api/auth/me
Get current authenticated user information.

**Headers:**
```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**Response:**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "username": "john_doe",
  "email": "john@example.com",
  "role": "developer"
}
```

### 5. Authentication Dependencies (`app/dependencies/auth.py`)

Use these dependencies in your route handlers to enforce authentication and authorization:

#### `get_current_user`
Extracts and validates JWT token, returns authenticated user.

```python
@router.get("/protected")
async def protected_route(current_user: User = Depends(get_current_user)):
    return {"message": f"Hello {current_user.username}"}
```

#### `require_role(*allowed_roles)`
Factory function for role-based access control.

```python
@router.post("/models")
async def create_model(
    user: User = Depends(require_role(UserRole.admin, UserRole.developer))
):
    # Only admin and developer can access
    pass
```

#### Convenience Dependencies

- `require_admin` - Requires Admin role
- `require_developer_or_admin` - Requires Developer or Admin role
- `require_authenticated` - Requires any authenticated user

```python
@router.delete("/models/{model_id}")
async def delete_model(
    model_id: str,
    user: User = Depends(require_admin)
):
    # Only admins can delete models
    pass
```

### 6. Authentication Middleware (`app/middleware/auth_middleware.py`)

Automatically extracts JWT tokens from Authorization headers and adds user information to request state for logging and monitoring. Does not enforce authentication - that's handled by route dependencies.

## User Roles

The system supports three user roles with different permission levels:

1. **Admin** - Full access to all operations including user management
2. **Developer** - Can deploy, manage, and test models
3. **Viewer** - Read-only access to model metadata and metrics

## Security Features

- **Password Hashing**: Bcrypt with automatic salt generation
- **JWT Tokens**: 24-hour expiration with user ID, username, and role claims
- **Role-Based Access Control**: Enforced at route level via dependencies
- **Token Validation**: Automatic validation of JWT signature and expiration
- **Secure Headers**: Bearer token authentication scheme

## Usage Example

```python
from fastapi import APIRouter, Depends
from app.dependencies.auth import require_developer_or_admin, get_current_user
from app.models.user import User

router = APIRouter()

@router.post("/api/models")
async def upload_model(
    user: User = Depends(require_developer_or_admin)
):
    # Only developers and admins can upload models
    return {"message": f"Model uploaded by {user.username}"}

@router.get("/api/models")
async def list_models(
    user: User = Depends(get_current_user)
):
    # Any authenticated user can list models
    return {"models": []}
```

## Testing

To test the authentication system:

1. Start the FastAPI server
2. Create a test user (via database or admin endpoint)
3. Login to get JWT token
4. Use token in Authorization header for protected endpoints

```bash
# Login
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "testuser", "password": "testpass"}'

# Use token
curl http://localhost:8000/api/auth/me \
  -H "Authorization: Bearer <your-token>"
```
