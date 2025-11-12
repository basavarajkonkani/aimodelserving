from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from app.models.api_log import APILog
from app.models.model import Model
from app.models.model_version import ModelVersion
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
import uuid


class MetricsRepository:
    def __init__(self, db: Session):
        self.db = db
    
    def get_model_metrics(
        self,
        model_id: uuid.UUID,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Get aggregated metrics for a specific model"""
        
        # Default to last 24 hours if no time range specified
        if not end_time:
            end_time = datetime.utcnow()
        if not start_time:
            start_time = end_time - timedelta(hours=24)
        
        # Build query filters
        filters = [
            APILog.model_id == model_id,
            APILog.timestamp >= start_time,
            APILog.timestamp <= end_time
        ]
        
        # Get total request count
        total_requests = self.db.query(func.count(APILog.id)).filter(
            and_(*filters)
        ).scalar() or 0
        
        # Get average latency
        avg_latency = self.db.query(func.avg(APILog.latency_ms)).filter(
            and_(*filters)
        ).scalar() or 0
        
        # Get error count (status >= 400)
        error_count = self.db.query(func.count(APILog.id)).filter(
            and_(*filters),
            APILog.status_code >= 400
        ).scalar() or 0
        
        # Calculate error rate
        error_rate = (error_count / total_requests * 100) if total_requests > 0 else 0
        
        # Get requests per minute
        time_diff_minutes = (end_time - start_time).total_seconds() / 60
        requests_per_minute = total_requests / time_diff_minutes if time_diff_minutes > 0 else 0
        
        # Get p95 latency
        p95_offset = int(total_requests * 0.05)
        p95_latency_result = self.db.query(APILog.latency_ms).filter(
            and_(*filters)
        ).order_by(APILog.latency_ms.desc()).offset(p95_offset).limit(1).first()
        p95_latency = p95_latency_result[0] if p95_latency_result else 0
        
        # Get latency over time (hourly buckets)
        latency_over_time = self.db.query(
            func.date_trunc('hour', APILog.timestamp).label('hour'),
            func.avg(APILog.latency_ms).label('avg_latency'),
            func.count(APILog.id).label('request_count')
        ).filter(
            and_(*filters)
        ).group_by('hour').order_by('hour').all()
        
        return {
            "model_id": str(model_id),
            "time_range": {
                "start": start_time.isoformat(),
                "end": end_time.isoformat()
            },
            "total_requests": total_requests,
            "average_latency_ms": round(float(avg_latency), 2),
            "p95_latency_ms": p95_latency,
            "error_count": error_count,
            "error_rate_percent": round(error_rate, 2),
            "requests_per_minute": round(requests_per_minute, 2),
            "latency_over_time": [
                {
                    "timestamp": row.hour.isoformat(),
                    "avg_latency_ms": round(float(row.avg_latency), 2),
                    "request_count": row.request_count
                }
                for row in latency_over_time
            ]
        }
    
    def get_system_metrics(
        self,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Get system-wide aggregated metrics"""
        
        # Default to last 24 hours if no time range specified
        if not end_time:
            end_time = datetime.utcnow()
        if not start_time:
            start_time = end_time - timedelta(hours=24)
        
        # Build query filters
        filters = [
            APILog.timestamp >= start_time,
            APILog.timestamp <= end_time
        ]
        
        # Get total request count
        total_requests = self.db.query(func.count(APILog.id)).filter(
            and_(*filters)
        ).scalar() or 0
        
        # Get average latency
        avg_latency = self.db.query(func.avg(APILog.latency_ms)).filter(
            and_(*filters)
        ).scalar() or 0
        
        # Get error count
        error_count = self.db.query(func.count(APILog.id)).filter(
            and_(*filters),
            APILog.status_code >= 400
        ).scalar() or 0
        
        # Calculate error rate
        error_rate = (error_count / total_requests * 100) if total_requests > 0 else 0
        
        # Get requests per minute
        time_diff_minutes = (end_time - start_time).total_seconds() / 60
        requests_per_minute = total_requests / time_diff_minutes if time_diff_minutes > 0 else 0
        
        # Get active models count
        active_models_count = self.db.query(func.count(ModelVersion.id)).filter(
            ModelVersion.is_active == True
        ).scalar() or 0
        
        # Get total models count
        total_models_count = self.db.query(func.count(Model.id)).scalar() or 0
        
        # Get request count per model
        requests_per_model = self.db.query(
            APILog.model_id,
            Model.name,
            func.count(APILog.id).label('request_count'),
            func.avg(APILog.latency_ms).label('avg_latency')
        ).join(
            Model, APILog.model_id == Model.id, isouter=True
        ).filter(
            and_(*filters)
        ).group_by(APILog.model_id, Model.name).all()
        
        # Get endpoint statistics
        endpoint_stats = self.db.query(
            APILog.endpoint,
            func.count(APILog.id).label('request_count'),
            func.avg(APILog.latency_ms).label('avg_latency')
        ).filter(
            and_(*filters)
        ).group_by(APILog.endpoint).order_by(func.count(APILog.id).desc()).limit(10).all()
        
        return {
            "time_range": {
                "start": start_time.isoformat(),
                "end": end_time.isoformat()
            },
            "total_requests": total_requests,
            "average_latency_ms": round(float(avg_latency), 2),
            "error_count": error_count,
            "error_rate_percent": round(error_rate, 2),
            "requests_per_minute": round(requests_per_minute, 2),
            "active_models": active_models_count,
            "total_models": total_models_count,
            "requests_per_model": [
                {
                    "model_id": str(row.model_id) if row.model_id else None,
                    "model_name": row.name,
                    "request_count": row.request_count,
                    "avg_latency_ms": round(float(row.avg_latency), 2) if row.avg_latency else 0
                }
                for row in requests_per_model
            ],
            "top_endpoints": [
                {
                    "endpoint": row.endpoint,
                    "request_count": row.request_count,
                    "avg_latency_ms": round(float(row.avg_latency), 2)
                }
                for row in endpoint_stats
            ]
        }
