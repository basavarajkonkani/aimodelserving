# Model Registry and Storage Backend

This module implements the model registry and storage backend for the AI Model Serving System.

## Components Implemented

### 1. Storage Abstraction Layer (`app/storage/`)

**Files:**
- `base.py` - Abstract base class defining the storage interface
- `local.py` - Local filesystem storage implementation
- `s3.py` - AWS S3 storage implementation
- `factory.py` - Factory function to get the appropriate storage backend based on configuration

**Features:**
- Pluggable storage backends (local filesystem or AWS S3)
- Consistent interface for upload, download, and delete operations
- Configuration-based backend selection

**Usage:**
```python
from app.storage import get_storage_backend

storage = get_storage_backend()
storage_path = storage.upload(file, "models/model_id/version/model.pkl")
```

### 2. Database Models and Repositories

**Models:**
- `Model` - Represents a machine learning model with metadata
- `ModelVersion` - Represents a specific version of a model

**Repositories:**
- `ModelRepository` (`app/repositories/model_repository.py`) - CRUD operations for models
- `ModelVersionRepository` (`app/repositories/model_version_repository.py`) - CRUD operations for model versions

**Features:**
- Full CRUD operations for models and versions
- Pagination and filtering support
- Search functionality
- Version management (default version, active/inactive)
- Cascade deletion (deleting a model deletes all its versions)

### 3. API Endpoints (`app/routers/models.py`)

**Endpoints:**

#### POST /api/models
Upload and register a new model with its first version.
- **Auth:** Requires Admin or Developer role
- **Request:** Multipart form data with file and metadata
- **Validation:** 
  - File format matches framework
  - File size ≤ 5GB
  - Unique model name
- **Response:** Created model with version details

#### GET /api/models
List all models with optional filtering and pagination.
- **Auth:** Requires authentication
- **Query params:** skip, limit, search, framework
- **Response:** Paginated list of models

#### GET /api/models/{model_id}
Get detailed information about a specific model.
- **Auth:** Requires authentication
- **Response:** Model details with all versions

#### PUT /api/models/{model_id}
Update model metadata.
- **Auth:** Requires Admin or Developer role
- **Request:** JSON with optional name, framework, description
- **Response:** Updated model details

#### DELETE /api/models/{model_id}
Delete a model and all its versions.
- **Auth:** Requires Admin or Developer role
- **Response:** 204 No Content

## Configuration

The following settings in `app/config.py` control the storage backend:

```python
storage_type: "local" | "s3"  # Storage backend type
local_storage_path: str       # Path for local storage (default: /data/models)
s3_bucket_name: str          # S3 bucket name (required for S3 storage)
s3_region: str               # AWS region (default: us-east-1)
max_model_size_gb: int       # Maximum model file size in GB (default: 5)
```

## Supported Frameworks

- **TensorFlow/Keras:** `.h5`, `.keras`, `.pb`
- **PyTorch:** `.pt`, `.pth`, `.pkl`
- **Scikit-learn:** `.pkl`, `.joblib`

## Error Handling

The API returns appropriate HTTP status codes:
- `201` - Model created successfully
- `400` - Invalid request (bad format, duplicate name, etc.)
- `401` - Unauthorized (missing or invalid JWT token)
- `403` - Forbidden (insufficient permissions)
- `404` - Model not found
- `413` - File too large (exceeds 5GB limit)
- `500` - Internal server error

## Example Usage

### Upload a Model

```bash
curl -X POST http://localhost:8000/api/models \
  -H "Authorization: Bearer <jwt_token>" \
  -F "file=@model.pkl" \
  -F "name=sentiment_classifier" \
  -F "framework=scikit-learn" \
  -F "version=1.0.0" \
  -F 'input_schema={"type":"object","properties":{"text":{"type":"string"}}}' \
  -F "description=Sentiment analysis model" \
  -F 'metrics={"accuracy":0.95}'
```

### List Models

```bash
curl -X GET "http://localhost:8000/api/models?search=sentiment&framework=scikit-learn" \
  -H "Authorization: Bearer <jwt_token>"
```

### Get Model Details

```bash
curl -X GET http://localhost:8000/api/models/{model_id} \
  -H "Authorization: Bearer <jwt_token>"
```

### Update Model

```bash
curl -X PUT http://localhost:8000/api/models/{model_id} \
  -H "Authorization: Bearer <jwt_token>" \
  -H "Content-Type: application/json" \
  -d '{"description":"Updated description"}'
```

### Delete Model

```bash
curl -X DELETE http://localhost:8000/api/models/{model_id} \
  -H "Authorization: Bearer <jwt_token>"
```

## Requirements Satisfied

This implementation satisfies the following requirements from the specification:

- **1.1** - Model artifact validation and storage in Storage_Backend
- **1.2** - Version identifier and metadata storage (framework, input schema, size, metrics)
- **1.3** - Model details retrieval with all versions
- **1.5** - File size validation (max 5GB)
- **5.4** - Role-based access control (Admin and Developer can modify)
- **5.5** - Permission checks enforced at API level
- **6.5** - S3 storage backend support with IAM authentication
- **8.1** - Multiple version storage and management
