from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from app.models.api_log import APILog
from app.models.model import Model
from app.models.user import User
from datetime import datetime
from typing import Optional, List, Dict, Any
import uuid


class LogRepository:
    def __init__(self, db: Session):
        self.db = db
    
    def query_logs(
        self,
        model_id: Optional[uuid.UUID] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        status_code: Optional[int] = None,
        min_status_code: Optional[int] = None,
        max_status_code: Optional[int] = None,
        page: int = 1,
        page_size: int = 50,
        sort_order: str = "desc"
    ) -> Dict[str, Any]:
        """
        Query logs with various filters and pagination
        
        Args:
            model_id: Filter by model ID
            start_time: Filter logs after this time
            end_time: Filter logs before this time
            status_code: Filter by exact status code
            min_status_code: Filter by minimum status code (inclusive)
            max_status_code: Filter by maximum status code (inclusive)
            page: Page number (1-indexed)
            page_size: Number of results per page
            sort_order: Sort order for timestamp ("asc" or "desc")
        
        Returns:
            Dictionary with logs, pagination info, and metadata
        """
        
        # Build query
        query = self.db.query(APILog)
        
        # Apply filters
        filters = []
        
        if model_id:
            filters.append(APILog.model_id == model_id)
        
        if start_time:
            filters.append(APILog.timestamp >= start_time)
        
        if end_time:
            filters.append(APILog.timestamp <= end_time)
        
        if status_code is not None:
            filters.append(APILog.status_code == status_code)
        elif min_status_code is not None or max_status_code is not None:
            # Use range if specific status code not provided
            if min_status_code is not None:
                filters.append(APILog.status_code >= min_status_code)
            if max_status_code is not None:
                filters.append(APILog.status_code <= max_status_code)
        
        if filters:
            query = query.filter(and_(*filters))
        
        # Apply sorting
        if sort_order.lower() == "asc":
            query = query.order_by(APILog.timestamp.asc())
        else:
            query = query.order_by(APILog.timestamp.desc())
        
        # Get total count before pagination
        total_count = query.count()
        
        # Apply pagination
        offset = (page - 1) * page_size
        logs = query.offset(offset).limit(page_size).all()
        
        # Calculate pagination metadata
        total_pages = (total_count + page_size - 1) // page_size
        has_next = page < total_pages
        has_prev = page > 1
        
        # Format logs for response
        formatted_logs = [
            {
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
            for log in logs
        ]
        
        return {
            "logs": formatted_logs,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total_count": total_count,
                "total_pages": total_pages,
                "has_next": has_next,
                "has_prev": has_prev
            },
            "filters": {
                "model_id": str(model_id) if model_id else None,
                "start_time": start_time.isoformat() if start_time else None,
                "end_time": end_time.isoformat() if end_time else None,
                "status_code": status_code,
                "min_status_code": min_status_code,
                "max_status_code": max_status_code,
                "sort_order": sort_order
            }
        }
    
    def get_log_by_id(self, log_id: int) -> Optional[APILog]:
        """Get a specific log entry by ID"""
        return self.db.query(APILog).filter(APILog.id == log_id).first()
    
    def get_error_logs(
        self,
        model_id: Optional[uuid.UUID] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        page: int = 1,
        page_size: int = 50
    ) -> Dict[str, Any]:
        """
        Get logs with errors (status code >= 400)
        
        This is a convenience method that filters for error status codes
        """
        return self.query_logs(
            model_id=model_id,
            start_time=start_time,
            end_time=end_time,
            min_status_code=400,
            page=page,
            page_size=page_size,
            sort_order="desc"
        )
