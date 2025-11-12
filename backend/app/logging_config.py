"""Structured logging configuration with trace correlation."""

import logging
import sys
from pythonjsonlogger import jsonlogger
from app.config import settings
from app.tracing import get_trace_context


class TraceContextFilter(logging.Filter):
    """Add trace context to log records."""
    
    def filter(self, record):
        """Add trace_id and span_id to log record."""
        trace_context = get_trace_context()
        record.trace_id = trace_context.get("trace_id")
        record.span_id = trace_context.get("span_id")
        return True


class CustomJsonFormatter(jsonlogger.JsonFormatter):
    """Custom JSON formatter with additional fields."""
    
    def add_fields(self, log_record, record, message_dict):
        """Add custom fields to log record."""
        super(CustomJsonFormatter, self).add_fields(log_record, record, message_dict)
        
        # Add standard fields
        log_record['timestamp'] = self.formatTime(record, self.datefmt)
        log_record['level'] = record.levelname
        log_record['service'] = settings.otel_service_name
        log_record['logger'] = record.name
        
        # Add trace context
        log_record['trace_id'] = getattr(record, 'trace_id', None)
        log_record['span_id'] = getattr(record, 'span_id', None)
        
        # Add optional fields if present
        if hasattr(record, 'user_id'):
            log_record['user_id'] = record.user_id
        if hasattr(record, 'model_id'):
            log_record['model_id'] = record.model_id
        if hasattr(record, 'endpoint'):
            log_record['endpoint'] = record.endpoint
        if hasattr(record, 'method'):
            log_record['method'] = record.method
        if hasattr(record, 'status_code'):
            log_record['status_code'] = record.status_code
        if hasattr(record, 'latency_ms'):
            log_record['latency_ms'] = record.latency_ms


def setup_logging():
    """Configure structured logging for the application."""
    
    # Get root logger
    root_logger = logging.getLogger()
    
    # Set log level from config
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
    root_logger.setLevel(log_level)
    
    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Create console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    
    # Add trace context filter
    trace_filter = TraceContextFilter()
    console_handler.addFilter(trace_filter)
    
    # Configure formatter based on settings
    if settings.log_format == "json":
        formatter = CustomJsonFormatter(
            '%(timestamp)s %(level)s %(service)s %(logger)s %(message)s'
        )
    else:
        # Text format for local development
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - [trace_id=%(trace_id)s span_id=%(span_id)s] - %(message)s'
        )
    
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # Set log levels for noisy libraries
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    
    logging.info(f"Logging configured with level={settings.log_level} format={settings.log_format}")


def get_logger_with_context(name: str, **context):
    """
    Get a logger with additional context fields.
    
    Args:
        name: Logger name
        **context: Additional context fields (user_id, model_id, etc.)
        
    Returns:
        Logger instance with context
    """
    logger = logging.getLogger(name)
    
    # Create a custom LoggerAdapter that adds context
    class ContextAdapter(logging.LoggerAdapter):
        def process(self, msg, kwargs):
            # Add context to extra
            if 'extra' not in kwargs:
                kwargs['extra'] = {}
            kwargs['extra'].update(self.extra)
            return msg, kwargs
    
    return ContextAdapter(logger, context)
