from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import HTTPException
from starlette.middleware.sessions import SessionMiddleware
from app.routers import auth, models, inference, metrics, logs, users
from app.middleware.auth_middleware import AuthMiddleware
from app.middleware.logging_middleware import LoggingMiddleware
from app.middleware.rate_limit_middleware import RateLimitMiddleware
from app.middleware.security_headers_middleware import SecurityHeadersMiddleware
from app.middleware.https_redirect_middleware import HTTPSRedirectMiddleware
from app.tracing import setup_tracing
from app.logging_config import setup_logging
from app.config import settings
from datetime import datetime
import secrets

# Initialize structured logging
setup_logging()

app = FastAPI(title="AI Model Serving System")

# Add session middleware for OAuth state management
# Generate a secure secret key for sessions
session_secret = settings.jwt_secret if settings.jwt_secret else secrets.token_urlsafe(32)
app.add_middleware(SessionMiddleware, secret_key=session_secret)

# Initialize OpenTelemetry tracing
setup_tracing(app)

# Add exception handler for rate limit errors
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Custom exception handler for consistent error formatting."""
    error_response = {
        "error": {
            "code": "RATE_LIMIT_EXCEEDED" if exc.status_code == 429 else "ERROR",
            "message": exc.detail,
            "details": {},
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
    }
    
    headers = {}
    if exc.status_code == 429 and exc.headers:
        headers = exc.headers
    
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response,
        headers=headers
    )

# Add middlewares (order matters - CORS should be first, Auth should be last)
app.add_middleware(AuthMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(LoggingMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(HTTPSRedirectMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # Added Vite default port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(models.router)
app.include_router(inference.router)
app.include_router(metrics.router)
app.include_router(logs.router)

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
