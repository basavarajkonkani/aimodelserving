"""OpenTelemetry tracing configuration for the ML Platform backend."""

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource, SERVICE_NAME
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator
from app.config import settings
import logging

logger = logging.getLogger(__name__)


def setup_tracing(app):
    """Configure OpenTelemetry tracing for the FastAPI application."""
    if not settings.otel_enabled:
        logger.info("OpenTelemetry tracing is disabled")
        return None
    
    try:
        # Create resource with service name
        resource = Resource(attributes={
            SERVICE_NAME: settings.otel_service_name
        })
        
        # Create tracer provider
        provider = TracerProvider(resource=resource)
        
        # Configure OTLP exporter to Tempo
        otlp_exporter = OTLPSpanExporter(
            endpoint=settings.otel_exporter_otlp_endpoint,
            insecure=True  # Use insecure for internal cluster communication
        )
        
        # Add span processor
        provider.add_span_processor(BatchSpanProcessor(otlp_exporter))
        
        # Set global tracer provider
        trace.set_tracer_provider(provider)
        
        # Instrument FastAPI automatically
        FastAPIInstrumentor.instrument_app(app)
        
        # Instrument SQLAlchemy
        SQLAlchemyInstrumentor().instrument()
        
        # Instrument Redis
        RedisInstrumentor().instrument()
        
        logger.info(f"OpenTelemetry tracing initialized with endpoint: {settings.otel_exporter_otlp_endpoint}")
        
        return trace.get_tracer(__name__)
    
    except Exception as e:
        logger.error(f"Failed to initialize OpenTelemetry tracing: {e}")
        return None


def get_tracer():
    """Get the global tracer instance."""
    return trace.get_tracer(__name__)


def get_trace_context():
    """Get current trace context for logging correlation."""
    span = trace.get_current_span()
    if span and span.get_span_context().is_valid:
        ctx = span.get_span_context()
        return {
            "trace_id": format(ctx.trace_id, "032x"),
            "span_id": format(ctx.span_id, "016x")
        }
    return {"trace_id": None, "span_id": None}


def inject_trace_context(headers: dict) -> dict:
    """Inject trace context into HTTP headers for propagation."""
    propagator = TraceContextTextMapPropagator()
    propagator.inject(headers)
    return headers
