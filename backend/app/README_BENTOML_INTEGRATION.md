# BentoML Integration

This document describes the BentoML integration for model serving in the AI Model Serving System.

## Overview

The BentoML integration provides automated model serving capabilities with support for TensorFlow, PyTorch, and Scikit-learn frameworks. The system automatically generates service code, builds Bentos, deploys services, and manages their lifecycle.

## Components

### 1. BentoML Template Generator (`app/services/bentoml_templates.py`)

Generates framework-specific service code and configuration files:

- **`generate_service_code()`**: Creates BentoML service Python code based on model framework
- **`generate_bentofile()`**: Generates bentofile.yaml with dependencies
- **`generate_input_schema_validator()`**: Creates Pydantic models for input validation

Supported frameworks:
- TensorFlow/Keras
- PyTorch
- Scikit-learn

### 2. BentoML Service Manager (`app/services/bentoml_manager.py`)

Manages the complete lifecycle of BentoML services:

- **`build_and_deploy_service()`**: Downloads model artifact, generates service code, builds Bento, and deploys
- **`health_check()`**: Verifies service is running and healthy
- **`shutdown_service()`**: Gracefully stops BentoML service

Service metadata stored in database:
- `service_port`: Port where service is running
- `service_pid`: Process ID of the service
- `service_status`: Current status (running, stopped, failed)
- `service_url`: Base URL for accessing the service

### 3. Inference Proxy Endpoints (`app/routers/inference.py`)

REST API endpoints for routing inference requests:

- **`POST /api/v1/models/{model_name}/predict`**: Inference using default model version
- **`POST /api/v1/models/{model_name}/predict/batch`**: Batch inference (up to 100 samples)
- **`POST /api/v1/models/{model_name}/versions/{version}/predict`**: Inference using specific version

Features:
- Automatic timeout handling (5s for models <500MB, 30s for larger models)
- Request/response logging to database
- Error handling and detailed error messages
- Latency tracking

## Database Schema Updates

New columns added to `model_versions` table:
```sql
service_port INTEGER
service_pid INTEGER
service_status VARCHAR(20)
service_url TEXT
```

Migration file: `backend/alembic/versions/002_add_service_metadata.py`

## Usage Example

### 1. Deploy a Model Service

```python
from app.services.bentoml_manager import BentoMLServiceManager

manager = BentoMLServiceManager(db)
service_metadata = manager.build_and_deploy_service(
    model_id="uuid-here",
    version_id="uuid-here"
)
# Returns: {"port": 5000, "pid": 12345, "status": "running", "url": "http://localhost:5000"}
```

### 2. Make Inference Request

```bash
curl -X POST http://localhost:8000/api/v1/models/my-model/predict \
  -H "Authorization: Bearer <jwt-token>" \
  -H "Content-Type: application/json" \
  -d '{"text": "sample input"}'
```

### 3. Batch Inference

```bash
curl -X POST http://localhost:8000/api/v1/models/my-model/predict/batch \
  -H "Authorization: Bearer <jwt-token>" \
  -H "Content-Type: application/json" \
  -d '{"inputs": [{"text": "input1"}, {"text": "input2"}]}'
```

### 4. Health Check

```python
health_status = manager.health_check(version_id="uuid-here")
# Returns: {"healthy": True, "status": "running", "url": "http://localhost:5000", "port": 5000}
```

### 5. Shutdown Service

```python
success = manager.shutdown_service(version_id="uuid-here")
```

## Service Templates

### TensorFlow Template
- Loads model using `bentoml.tensorflow.get()`
- Preprocesses input to numpy arrays
- Returns predictions as JSON

### PyTorch Template
- Loads model using `bentoml.pytorch.get()`
- Handles GPU/CPU device selection
- Converts tensors to numpy for serialization

### Scikit-learn Template
- Loads model using `bentoml.sklearn.get()`
- Handles feature array conversion
- Returns predictions as JSON

## Error Handling

The system handles various error scenarios:

- **Model not found**: 404 error
- **Service not running**: 503 error
- **Request timeout**: 504 error
- **Invalid input**: 400 error
- **Service failure**: 500 error

All errors are logged to the `api_logs` table with:
- Timestamp
- Error message
- Status code
- Latency
- User ID

## Performance Considerations

- Services run as separate processes for isolation
- Port allocation is automatic (starting from 5000)
- Health checks with 30-second timeout
- Configurable inference timeouts based on model size
- Batch processing for improved throughput

## Next Steps

To integrate with model upload workflow:
1. Call `build_and_deploy_service()` after model registration
2. Update model version status to active
3. Set as default version if needed
4. Monitor service health periodically

## Requirements Satisfied

- ✅ 1.4: Auto-generated REST endpoints for model inference
- ✅ 2.1: Automatic BentoML service generation and deployment
- ✅ 2.2: Batch inference support (up to 100 samples)
- ✅ 2.3: Timeout handling (5s for models <500MB)
- ✅ 2.4: Input/output schema generation
- ✅ 2.5: Request/response logging for monitoring
- ✅ 8.3: Service lifecycle management (start/stop)
