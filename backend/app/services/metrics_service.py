from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from typing import Optional
import uuid


# Define Prometheus metrics
request_count = Counter(
    'api_requests_total',
    'Total number of API requests',
    ['method', 'endpoint', 'status_code', 'model_id']
)

request_latency = Histogram(
    'api_request_latency_seconds',
    'Request latency in seconds',
    ['method', 'endpoint', 'model_id'],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)
)

error_count = Counter(
    'api_errors_total',
    'Total number of API errors',
    ['method', 'endpoint', 'model_id', 'error_type']
)

active_models = Gauge(
    'active_models_total',
    'Number of currently active models'
)


class MetricsService:
    """Service for collecting and managing Prometheus metrics"""
    
    @staticmethod
    def record_request(
        method: str,
        endpoint: str,
        status_code: int,
        latency_seconds: float,
        model_id: Optional[uuid.UUID] = None
    ):
        """Record a request in Prometheus metrics"""
        model_id_str = str(model_id) if model_id else "none"
        
        # Increment request counter
        request_count.labels(
            method=method,
            endpoint=endpoint,
            status_code=str(status_code),
            model_id=model_id_str
        ).inc()
        
        # Record latency
        request_latency.labels(
            method=method,
            endpoint=endpoint,
            model_id=model_id_str
        ).observe(latency_seconds)
        
        # Record errors (status codes >= 400)
        if status_code >= 400:
            error_type = "client_error" if status_code < 500 else "server_error"
            error_count.labels(
                method=method,
                endpoint=endpoint,
                model_id=model_id_str,
                error_type=error_type
            ).inc()
    
    @staticmethod
    def update_active_models(count: int):
        """Update the count of active models"""
        active_models.set(count)
    
    @staticmethod
    def get_metrics():
        """Get current metrics in Prometheus format"""
        return generate_latest()
    
    @staticmethod
    def get_content_type():
        """Get the content type for Prometheus metrics"""
        return CONTENT_TYPE_LATEST


metrics_service = MetricsService()
