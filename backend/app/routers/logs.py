from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.repositories.log_repository import LogRepository
from app.dependencies.auth import get_current_user
from app.models.user import User
from datetime import datetime
from typing import Optional
import uuid


router = APIRouter(prefix="/api/logs", tags=["logs"])


@router.get("")
async def get_logs(
    model_id: Optional[uuid.UUID] = Query(None, description="Filter by model ID"),
    start_time: Optional[datetime] = Query(None, description="Filter logs after this time (ISO format)"),
    end_time: Optional[datetime] = Query(None, description="Filter logs before this time (ISO format)"),
    status_code: Optional[int] = Query(None, description="Filter by exact status code"),
    min_status_code: Optional[int] = Query(None, description="Filter by minimum status code"),
    max_status_code: Optional[int] = Query(None, description="Filter by maximum status code"),
    limit: Optional[int] = Query(None, ge=1, le=1000, description="Maximum number of results (alias for page_size)"),
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(50, ge=1, le=1000, description="Number of results per page"),
    sort_order: str = Query("desc", regex="^(asc|desc)$", description="Sort order for timestamp"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Query API logs with filters and pagination
    
    Filters:
    - model_id: Filter by specific model
    - start_time: Filter logs after this timestamp
    - end_time: Filter logs before this timestamp
    - status_code: Filter by exact HTTP status code
    - min_status_code: Filter by minimum status code (e.g., 400 for errors)
    - max_status_code: Filter by maximum status code
    
    Pagination:
    - page: Page number (default: 1)
    - page_size: Results per page (default: 50, max: 100)
    
    Sorting:
    - sort_order: "asc" or "desc" (default: "desc" for most recent first)
    
    Returns:
    - logs: Array of log entries with all fields
    - pagination: Metadata about pagination (page, total_count, etc.)
    - filters: Applied filters for reference
    """
    # Use limit if provided, otherwise use page_size
    effective_page_size = limit if limit is not None else page_size
    
    log_repo = LogRepository(db)
    result = log_repo.query_logs(
        model_id=model_id,
        start_time=start_time,
        end_time=end_time,
        status_code=status_code,
        min_status_code=min_status_code,
        max_status_code=max_status_code,
        page=page,
        page_size=effective_page_size,
        sort_order=sort_order
    )
    return result


@router.get("/errors")
async def get_error_logs(
    model_id: Optional[uuid.UUID] = Query(None, description="Filter by model ID"),
    start_time: Optional[datetime] = Query(None, description="Filter logs after this time (ISO format)"),
    end_time: Optional[datetime] = Query(None, description="Filter logs before this time (ISO format)"),
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(50, ge=1, le=100, description="Number of results per page"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get error logs (status code >= 400)
    
    This is a convenience endpoint that filters for error status codes.
    
    Returns:
    - logs: Array of error log entries
    - pagination: Metadata about pagination
    - filters: Applied filters
    """
    log_repo = LogRepository(db)
    result = log_repo.get_error_logs(
        model_id=model_id,
        start_time=start_time,
        end_time=end_time,
        page=page,
        page_size=page_size
    )
    return result


@router.get("/{log_id}")
async def get_log_by_id(
    log_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get a specific log entry by ID
    
    Returns:
    - Full log entry with all fields
    """
    log_repo = LogRepository(db)
    log = log_repo.get_log_by_id(log_id)
    
    if not log:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Log entry not found")
    
    return {
        "id": log.id,
        "model_id": str(log.model_id) if log.model_id else None,
        "version_id": str(log.version_id) if log.version_id else None,
        "user_id": str(log.user_id) if log.user_id else None,
        "endpoint": log.endpoint,
        "method": log.method,
        "status_code": log.status_code,
        "latency_ms": log.latency_ms,
        "request_size_bytes": log.request_size_bytes,
        "response_size_bytes": log.response_size_bytes,
        "error_message": log.error_message,
        "timestamp": log.timestamp.isoformat()
    }
