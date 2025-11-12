"""
Configuration for load tests.
Customize these values based on your testing requirements.
"""

# Test credentials
TEST_USERNAME = "admin"
TEST_PASSWORD = "admin123"

# Performance targets (from Requirement 2.5)
TARGET_THROUGHPUT_RPS = 50  # Minimum requests per second
TARGET_P95_LATENCY_MS = 5000  # Maximum p95 latency for models < 500MB

# Load test parameters
LOAD_TEST_CONFIGS = {
    "smoke": {
        "users": 10,
        "spawn_rate": 2,
        "run_time": "30s",
        "description": "Quick smoke test to verify basic functionality"
    },
    "throughput": {
        "users": 50,
        "spawn_rate": 10,
        "run_time": "120s",
        "description": "Test if system meets 50 req/s throughput target"
    },
    "latency": {
        "users": 30,
        "spawn_rate": 5,
        "run_time": "300s",
        "description": "Measure p95 latency for different model sizes"
    },
    "concurrent": {
        "users": 20,
        "spawn_rate": 5,
        "run_time": "180s",
        "description": "Test concurrent model management operations"
    },
    "stress": {
        "users": 100,
        "spawn_rate": 10,
        "run_time": "300s",
        "description": "Push system to limits to find breaking point"
    }
}

# Sample inference data for different model types
INFERENCE_SAMPLES = {
    "text_classification": {
        "inputs": {
            "text": "This is a sample text for classification"
        }
    },
    "sentiment_analysis": {
        "inputs": {
            "text": "I love this product! It's amazing and works perfectly."
        }
    },
    "image_classification": {
        "inputs": {
            "image_url": "https://example.com/sample_image.jpg",
            "image_data": None  # Base64 encoded image data
        }
    },
    "regression": {
        "inputs": {
            "features": [1.0, 2.5, 3.7, 4.2, 5.1, 6.8, 7.3, 8.9, 9.4, 10.0]
        }
    },
    "time_series": {
        "inputs": {
            "sequence": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
        }
    }
}

# Batch inference configuration
BATCH_SIZE_MIN = 10
BATCH_SIZE_MAX = 100  # From Requirement 2.3

# Model size categories (in MB)
MODEL_SIZE_CATEGORIES = {
    "small": {"max": 100, "expected_latency_ms": 1000},
    "medium": {"max": 500, "expected_latency_ms": 3000},
    "large": {"max": float('inf'), "expected_latency_ms": 10000}
}

# Rate limiting expectations (from Requirement 7)
RATE_LIMITS = {
    "unauthenticated": {
        "requests": 10,
        "window": "1m"  # per minute
    },
    "authenticated": {
        "requests": 1000,
        "window": "1h"  # per hour
    },
    "admin": {
        "requests": float('inf'),  # No limit
        "window": None
    }
}

# Monitoring and metrics
METRICS_REFRESH_INTERVAL_SEC = 10  # From Requirement 4.4
LOG_RETENTION_DAYS = 30

# Deployment configuration
DEPLOYMENT_TIMEOUT_SEC = 30  # From Requirement 6.3
MODEL_LOADING_TIMEOUT_SEC = 30

# Error thresholds
MAX_ACCEPTABLE_ERROR_RATE = 0.01  # 1%
MAX_ACCEPTABLE_TIMEOUT_RATE = 0.05  # 5%
