import time
import traceback
import logging
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.api_log import APILog
from app.services.metrics_service import metrics_service
from app.logging_config import get_logger_with_context
from typing import Optional
import uuid

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next):
        # Start timing
        start_time = time.time()
        
        # Get request size
        request_size = None
        if request.headers.get("content-length"):
            try:
                request_size = int(request.headers.get("content-length"))
            except ValueError:
                pass
        
        # Extract user ID from request state (set by auth middleware)
        user_id = getattr(request.state, "user_id", None)
        
        # Initialize variables for logging
        status_code = 500
        error_message = None
        response_size = None
        
        try:
            # Process the request
            response = await call_next(request)
            status_code = response.status_code
            
            # Get response size if available
            if hasattr(response, "headers") and response.headers.get("content-length"):
                try:
                    response_size = int(response.headers.get("content-length"))
                except ValueError:
                    pass
            
        except Exception as e:
            # Log the error
            error_message = str(e)
            stack_trace = traceback.format_exc()
            error_message = f"{error_message}\n{stack_trace}"
            
            # Re-raise the exception to let FastAPI handle it
            raise
        
        finally:
            # Calculate latency
            latency_ms = int((time.time() - start_time) * 1000)
            latency_seconds = (time.time() - start_time)
            
            # Extract model_id and version_id from path if present
            model_id = None
            version_id = None
            path_parts = request.url.path.split("/")
            
            # Try to extract model_id from common patterns
            if "/models/" in request.url.path:
                try:
                    idx = path_parts.index("models")
                    if len(path_parts) > idx + 1:
                        potential_id = path_parts[idx + 1]
                        # Validate UUID format
                        try:
                            model_id = uuid.UUID(potential_id)
                        except ValueError:
                            pass
                    
                    # Check for version in path
                    if "versions" in path_parts:
                        version_idx = path_parts.index("versions")
                        if len(path_parts) > version_idx + 1:
                            potential_version_id = path_parts[version_idx + 1]
                            try:
                                version_id = uuid.UUID(potential_version_id)
                            except ValueError:
                                pass
                except (ValueError, IndexError):
                    pass
            
            # Structured logging with context
            log_context = {
                "user_id": str(user_id) if user_id else None,
                "model_id": str(model_id) if model_id else None,
                "endpoint": request.url.path,
                "method": request.method,
                "status_code": status_code,
                "latency_ms": latency_ms
            }
            
            context_logger = get_logger_with_context(__name__, **log_context)
            
            if error_message:
                context_logger.error(f"Request failed: {error_message}")
            elif status_code >= 400:
                context_logger.warning(f"Request completed with error status")
            else:
                context_logger.info(f"Request completed successfully")
            
            # Record Prometheus metrics
            try:
                metrics_service.record_request(
                    method=request.method,
                    endpoint=request.url.path,
                    status_code=status_code,
                    latency_seconds=latency_seconds,
                    model_id=model_id
                )
            except Exception as metrics_error:
                logger.error(f"Failed to record metrics: {metrics_error}")
            
            # Log to database asynchronously (in a separate thread to avoid blocking)
            try:
                self._log_to_database(
                    model_id=model_id,
                    version_id=version_id,
                    user_id=user_id,
                    endpoint=request.url.path,
                    method=request.method,
                    status_code=status_code,
                    latency_ms=latency_ms,
                    request_size_bytes=request_size,
                    response_size_bytes=response_size,
                    error_message=error_message
                )
            except Exception as log_error:
                # Don't let logging errors break the request
                print(f"Failed to log request: {log_error}")
        
        return response
    
    def _log_to_database(
        self,
        model_id: Optional[uuid.UUID],
        version_id: Optional[uuid.UUID],
        user_id: Optional[uuid.UUID],
        endpoint: str,
        method: str,
        status_code: int,
        latency_ms: int,
        request_size_bytes: Optional[int],
        response_size_bytes: Optional[int],
        error_message: Optional[str]
    ):
        """Log request details to the database"""
        db: Session = SessionLocal()
        try:
            log_entry = APILog(
                model_id=model_id,
                version_id=version_id,
                user_id=user_id,
                endpoint=endpoint,
                method=method,
                status_code=status_code,
                latency_ms=latency_ms,
                request_size_bytes=request_size_bytes,
                response_size_bytes=response_size_bytes,
                error_message=error_message
            )
            db.add(log_entry)
            db.commit()
        except Exception as e:
            db.rollback()
            print(f"Database logging error: {e}")
        finally:
            db.close()
