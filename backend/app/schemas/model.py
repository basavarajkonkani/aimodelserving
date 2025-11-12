from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from uuid import UUID
from datetime import datetime


class ModelVersionSchema(BaseModel):
    """Schema for model version response."""
    id: UUID
    model_id: UUID
    version: str
    storage_path: str
    size_bytes: int
    input_schema: Dict[str, Any]
    output_schema: Optional[Dict[str, Any]] = None
    metrics: Optional[Dict[str, Any]] = None
    is_active: bool
    is_default: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class ModelSchema(BaseModel):
    """Schema for model response."""
    id: UUID
    name: str
    framework: str
    description: Optional[str] = None
    created_by: UUID
    created_at: datetime
    updated_at: datetime
    versions: List[ModelVersionSchema] = []
    
    class Config:
        from_attributes = True


class ModelCreateRequest(BaseModel):
    """Schema for model creation request."""
    name: str = Field(..., min_length=1, max_length=255)
    framework: str = Field(..., pattern="^(tensorflow|pytorch|scikit-learn)$")
    description: Optional[str] = None
    version: str = Field(..., min_length=1, max_length=50)
    input_schema: Dict[str, Any]
    output_schema: Optional[Dict[str, Any]] = None
    metrics: Optional[Dict[str, Any]] = None


class ModelUpdateRequest(BaseModel):
    """Schema for model update request."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    framework: Optional[str] = Field(None, pattern="^(tensorflow|pytorch|scikit-learn)$")
    description: Optional[str] = None


class ModelListResponse(BaseModel):
    """Schema for paginated model list response."""
    models: List[ModelSchema]
    total: int
    skip: int
    limit: int


class ModelVersionCreateRequest(BaseModel):
    """Schema for creating a new model version."""
    version: str = Field(..., min_length=1, max_length=50)
    input_schema: Dict[str, Any]
    output_schema: Optional[Dict[str, Any]] = None
    metrics: Optional[Dict[str, Any]] = None


class ModelVersionActivateRequest(BaseModel):
    """Schema for activating/deactivating a model version."""
    set_as_default: Optional[bool] = False
