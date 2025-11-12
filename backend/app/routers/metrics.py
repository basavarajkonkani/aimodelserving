from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session
from app.database import get_db
from app.repositories.metrics_repository import MetricsRepository
from app.services.metrics_service import metrics_service
from app.dependencies.auth import get_current_user
from app.models.user import User
from datetime import datetime
from typing import Optional
import uuid


router = APIRouter(prefix="/api/metrics", tags=["metrics"])


@router.get("/prometheus")
async def get_prometheus_metrics():
    """
    Get metrics in Prometheus format for scraping
    """
    metrics = metrics_service.get_metrics()
    return Response(
        content=metrics,
        media_type=metrics_service.get_content_type()
    )


@router.get("/models/{model_id}")
async def get_model_metrics(
    model_id: uuid.UUID,
    start_time: Optional[datetime] = Query(None, description="Start time for metrics (ISO format)"),
    end_time: Optional[datetime] = Query(None, description="End time for metrics (ISO format)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get aggregated metrics for a specific model
    
    Returns:
    - Total request count
    - Average latency
    - P95 latency
    - Error count and rate
    - Requests per minute
    - Latency over time (hourly buckets)
    """
    metrics_repo = MetricsRepository(db)
    metrics = metrics_repo.get_model_metrics(
        model_id=model_id,
        start_time=start_time,
        end_time=end_time
    )
    return metrics


@router.get("/system")
async def get_system_metrics(
    start_time: Optional[datetime] = Query(None, description="Start time for metrics (ISO format)"),
    end_time: Optional[datetime] = Query(None, description="End time for metrics (ISO format)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get system-wide aggregated metrics
    
    Returns:
    - Total request count
    - Average latency
    - Error count and rate
    - Requests per minute
    - Active models count
    - Total models count
    - Request count per model
    - Top endpoints by request count
    """
    metrics_repo = MetricsRepository(db)
    metrics = metrics_repo.get_system_metrics(
        start_time=start_time,
        end_time=end_time
    )
    return metrics
