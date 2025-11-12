from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from typing import Optional, Dict, Any
from uuid import UUID
import json
import os

from app.database import get_db
from app.dependencies.auth import get_current_user, require_developer_or_admin
from app.models.user import User, UserRole
from app.repositories.model_repository import ModelRepository
from app.repositories.model_version_repository import ModelVersionRepository
from app.schemas.model import (
    ModelSchema,
    ModelCreateRequest,
    ModelUpdateRequest,
    ModelListResponse,
    ModelVersionSchema,
    ModelVersionCreateRequest,
    ModelVersionActivateRequest
)
from app.storage import get_storage_backend
from app.config import settings
from app.services.bentoml_manager import BentoMLServiceManager

router = APIRouter(prefix="/api/models", tags=["models"])

# Supported file extensions by framework
FRAMEWORK_EXTENSIONS = {
    "tensorflow": [".h5", ".keras", ".pb"],
    "pytorch": [".pt", ".pth", ".pkl"],
    "scikit-learn": [".pkl", ".joblib"]
}


def validate_model_file(filename: str, framework: str) -> bool:
    """Validate that the file extension matches the framework."""
    ext = os.path.splitext(filename)[1].lower()
    return ext in FRAMEWORK_EXTENSIONS.get(framework, [])


@router.post("", response_model=ModelSchema, status_code=status.HTTP_201_CREATED)
async def create_model(
    file: UploadFile = File(...),
    name: str = Form(...),
    framework: str = Form(...),
    version: str = Form(...),
    input_schema: str = Form(...),
    description: Optional[str] = Form(None),
    output_schema: Optional[str] = Form(None),
    metrics: Optional[str] = Form(None),
    current_user: User = Depends(require_developer_or_admin),
    db: Session = Depends(get_db)
):
    """
    Upload and register a new model with its first version.
    
    Requires Admin or Developer role.
    """
    # Validate framework
    if framework not in ["tensorflow", "pytorch", "scikit-learn"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Framework must be one of: tensorflow, pytorch, scikit-learn"
        )
    
    # Validate file extension
    if not validate_model_file(file.filename, framework):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file format for {framework}. Expected: {', '.join(FRAMEWORK_EXTENSIONS[framework])}"
        )
    
    # Parse JSON fields
    try:
        input_schema_dict = json.loads(input_schema)
        output_schema_dict = json.loads(output_schema) if output_schema else None
        metrics_dict = json.loads(metrics) if metrics else None
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid JSON format: {str(e)}"
        )
    
    # Check file size (max 5GB)
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset to beginning
    
    max_size_bytes = settings.max_model_size_gb * 1024 * 1024 * 1024
    if file_size > max_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Model file exceeds maximum size of {settings.max_model_size_gb}GB"
        )
    
    # Check if model name already exists
    model_repo = ModelRepository(db)
    existing_model = model_repo.get_by_name(name)
    if existing_model:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Model with name '{name}' already exists"
        )
    
    # Create model record
    model = model_repo.create(
        name=name,
        framework=framework,
        description=description,
        created_by=current_user.id
    )
    
    # Upload file to storage
    storage = get_storage_backend()
    destination_path = f"models/{model.id}/{version}/{file.filename}"
    
    try:
        storage_path = storage.upload(file.file, destination_path)
    except Exception as e:
        # Rollback model creation if upload fails
        model_repo.delete(model.id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload model file: {str(e)}"
        )
    
    # Create model version record
    version_repo = ModelVersionRepository(db)
    try:
        version_repo.create(
            model_id=model.id,
            version=version,
            storage_path=storage_path,
            size_bytes=file_size,
            input_schema=input_schema_dict,
            output_schema=output_schema_dict,
            metrics=metrics_dict,
            is_active=False,
            is_default=True  # First version is default
        )
    except Exception as e:
        # Cleanup on failure
        storage.delete(destination_path)
        model_repo.delete(model.id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create model version: {str(e)}"
        )
    
    # Refresh model to include the version
    db.refresh(model)
    return model



@router.get("", response_model=ModelListResponse)
async def list_models(
    skip: int = 0,
    limit: int = 100,
    search: Optional[str] = None,
    framework: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List all models with optional filtering and pagination.
    
    Query parameters:
    - skip: Number of records to skip (default: 0)
    - limit: Maximum number of records to return (default: 100)
    - search: Search term for model name or description
    - framework: Filter by framework (tensorflow, pytorch, scikit-learn)
    """
    model_repo = ModelRepository(db)
    
    models = model_repo.get_all(
        skip=skip,
        limit=limit,
        search=search,
        framework=framework
    )
    
    total = model_repo.count(search=search, framework=framework)
    
    return ModelListResponse(
        models=models,
        total=total,
        skip=skip,
        limit=limit
    )


@router.get("/{model_id}", response_model=ModelSchema)
async def get_model(
    model_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get detailed information about a specific model including all versions.
    """
    model_repo = ModelRepository(db)
    model = model_repo.get_by_id(model_id)
    
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model with ID '{model_id}' not found"
        )
    
    return model


@router.put("/{model_id}", response_model=ModelSchema)
async def update_model(
    model_id: UUID,
    update_data: ModelUpdateRequest,
    current_user: User = Depends(require_developer_or_admin),
    db: Session = Depends(get_db)
):
    """
    Update model metadata.
    
    Requires Admin or Developer role.
    """
    model_repo = ModelRepository(db)
    
    # Check if model exists
    existing_model = model_repo.get_by_id(model_id)
    if not existing_model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model with ID '{model_id}' not found"
        )
    
    # Check if new name conflicts with existing model
    if update_data.name and update_data.name != existing_model.name:
        name_conflict = model_repo.get_by_name(update_data.name)
        if name_conflict:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Model with name '{update_data.name}' already exists"
            )
    
    # Update model
    updated_model = model_repo.update(
        model_id=model_id,
        name=update_data.name,
        framework=update_data.framework,
        description=update_data.description
    )
    
    return updated_model


@router.delete("/{model_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_model(
    model_id: UUID,
    current_user: User = Depends(require_developer_or_admin),
    db: Session = Depends(get_db)
):
    """
    Delete a model and all its versions.
    
    Requires Admin or Developer role.
    """
    model_repo = ModelRepository(db)
    version_repo = ModelVersionRepository(db)
    storage = get_storage_backend()
    
    # Check if model exists
    model = model_repo.get_by_id(model_id)
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model with ID '{model_id}' not found"
        )
    
    # Delete all version files from storage
    versions = version_repo.get_all_by_model(model_id)
    for version in versions:
        try:
            storage.delete(version.storage_path)
        except Exception:
            # Continue even if storage deletion fails
            pass
    
    # Delete model (cascade will delete versions from DB)
    success = model_repo.delete(model_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete model"
        )
    
    return None



@router.post("/{model_id}/versions", response_model=ModelVersionSchema, status_code=status.HTTP_201_CREATED)
async def create_model_version(
    model_id: UUID,
    file: UploadFile = File(...),
    version: str = Form(...),
    input_schema: str = Form(...),
    output_schema: Optional[str] = Form(None),
    metrics: Optional[str] = Form(None),
    current_user: User = Depends(require_developer_or_admin),
    db: Session = Depends(get_db)
):
    """
    Upload a new version of an existing model.
    
    Requires Admin or Developer role.
    """
    model_repo = ModelRepository(db)
    version_repo = ModelVersionRepository(db)
    
    # Check if model exists
    model = model_repo.get_by_id(model_id)
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model with ID '{model_id}' not found"
        )
    
    # Validate file extension matches framework
    if not validate_model_file(file.filename, model.framework):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file format for {model.framework}. Expected: {', '.join(FRAMEWORK_EXTENSIONS[model.framework])}"
        )
    
    # Check if version already exists
    existing_version = version_repo.get_by_model_and_version(model_id, version)
    if existing_version:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Version '{version}' already exists for this model"
        )
    
    # Parse JSON fields
    try:
        input_schema_dict = json.loads(input_schema)
        output_schema_dict = json.loads(output_schema) if output_schema else None
        metrics_dict = json.loads(metrics) if metrics else None
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid JSON format: {str(e)}"
        )
    
    # Check file size (max 5GB)
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset to beginning
    
    max_size_bytes = settings.max_model_size_gb * 1024 * 1024 * 1024
    if file_size > max_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Model file exceeds maximum size of {settings.max_model_size_gb}GB"
        )
    
    # Upload file to storage
    storage = get_storage_backend()
    destination_path = f"models/{model_id}/{version}/{file.filename}"
    
    try:
        storage_path = storage.upload(file.file, destination_path)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload model file: {str(e)}"
        )
    
    # Create model version record
    try:
        # Check if this is the first version - if so, make it default
        existing_versions = version_repo.get_all_by_model(model_id)
        is_first_version = len(existing_versions) == 0
        
        new_version = version_repo.create(
            model_id=model_id,
            version=version,
            storage_path=storage_path,
            size_bytes=file_size,
            input_schema=input_schema_dict,
            output_schema=output_schema_dict,
            metrics=metrics_dict,
            is_active=False,
            is_default=is_first_version
        )
        
        return new_version
    except Exception as e:
        # Cleanup on failure
        storage.delete(destination_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create model version: {str(e)}"
        )


@router.put("/{model_id}/versions/{version}/activate", response_model=ModelVersionSchema)
async def activate_model_version(
    model_id: UUID,
    version: str,
    request_data: ModelVersionActivateRequest,
    current_user: User = Depends(require_developer_or_admin),
    db: Session = Depends(get_db)
):
    """
    Activate a model version and optionally set it as default.
    This will start the BentoML service for this version.
    
    Requires Admin or Developer role.
    """
    model_repo = ModelRepository(db)
    version_repo = ModelVersionRepository(db)
    
    # Check if model exists
    model = model_repo.get_by_id(model_id)
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model with ID '{model_id}' not found"
        )
    
    # Check if version exists
    model_version = version_repo.get_by_model_and_version(model_id, version)
    if not model_version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version '{version}' not found for this model"
        )
    
    # Check if already active
    if model_version.is_active:
        # If already active, just update default status if requested
        if request_data.set_as_default and not model_version.is_default:
            model_version = version_repo.update(
                version_id=model_version.id,
                is_default=True
            )
        return model_version
    
    # Deploy BentoML service
    try:
        service_manager = BentoMLServiceManager(db)
        service_metadata = service_manager.build_and_deploy_service(
            model_id=str(model_id),
            version_id=str(model_version.id)
        )
        
        # Update version status
        model_version = version_repo.update(
            version_id=model_version.id,
            is_active=True,
            is_default=request_data.set_as_default
        )
        
        return model_version
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to activate model version: {str(e)}"
        )


@router.put("/{model_id}/versions/{version}/deactivate", response_model=ModelVersionSchema)
async def deactivate_model_version(
    model_id: UUID,
    version: str,
    current_user: User = Depends(require_developer_or_admin),
    db: Session = Depends(get_db)
):
    """
    Deactivate a model version.
    This will stop the BentoML service for this version.
    
    Requires Admin or Developer role.
    """
    model_repo = ModelRepository(db)
    version_repo = ModelVersionRepository(db)
    
    # Check if model exists
    model = model_repo.get_by_id(model_id)
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model with ID '{model_id}' not found"
        )
    
    # Check if version exists
    model_version = version_repo.get_by_model_and_version(model_id, version)
    if not model_version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version '{version}' not found for this model"
        )
    
    # Check if already inactive
    if not model_version.is_active:
        return model_version
    
    # Check if this is the default version
    if model_version.is_default:
        # Check if there are other versions that could be default
        other_versions = [v for v in version_repo.get_all_by_model(model_id) if v.id != model_version.id]
        if other_versions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot deactivate the default version. Please set another version as default first."
            )
    
    # Shutdown BentoML service
    try:
        service_manager = BentoMLServiceManager(db)
        success = service_manager.shutdown_service(str(model_version.id))
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to shutdown service"
            )
        
        # Update version status
        model_version = version_repo.update(
            version_id=model_version.id,
            is_active=False
        )
        
        return model_version
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to deactivate model version: {str(e)}"
        )


@router.put("/{model_id}/versions/{version}/set-default", response_model=ModelVersionSchema)
async def set_default_version(
    model_id: UUID,
    version: str,
    current_user: User = Depends(require_developer_or_admin),
    db: Session = Depends(get_db)
):
    """
    Set a specific version as the default version for inference.
    The version must be active to be set as default.
    
    Requires Admin or Developer role.
    """
    model_repo = ModelRepository(db)
    version_repo = ModelVersionRepository(db)
    
    # Check if model exists
    model = model_repo.get_by_id(model_id)
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model with ID '{model_id}' not found"
        )
    
    # Check if version exists
    model_version = version_repo.get_by_model_and_version(model_id, version)
    if not model_version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version '{version}' not found for this model"
        )
    
    # Check if version is active
    if not model_version.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot set inactive version as default. Please activate the version first."
        )
    
    # Set as default
    model_version = version_repo.set_default_version(model_id, version)
    
    return model_version
