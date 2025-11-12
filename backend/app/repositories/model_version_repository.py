from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy.orm import Session
from app.models.model_version import ModelVersion


class ModelVersionRepository:
    """Repository for ModelVersion CRUD operations."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create(
        self,
        model_id: UUID,
        version: str,
        storage_path: str,
        size_bytes: int,
        input_schema: Dict[str, Any],
        output_schema: Optional[Dict[str, Any]] = None,
        metrics: Optional[Dict[str, Any]] = None,
        is_active: bool = False,
        is_default: bool = False
    ) -> ModelVersion:
        """Create a new model version."""
        model_version = ModelVersion(
            model_id=model_id,
            version=version,
            storage_path=storage_path,
            size_bytes=size_bytes,
            input_schema=input_schema,
            output_schema=output_schema,
            metrics=metrics,
            is_active=is_active,
            is_default=is_default
        )
        self.db.add(model_version)
        self.db.commit()
        self.db.refresh(model_version)
        return model_version
    
    def get_by_id(self, version_id: UUID) -> Optional[ModelVersion]:
        """Get a model version by ID."""
        return self.db.query(ModelVersion).filter(
            ModelVersion.id == version_id
        ).first()
    
    def get_by_model_and_version(
        self,
        model_id: UUID,
        version: str
    ) -> Optional[ModelVersion]:
        """Get a specific version of a model."""
        return self.db.query(ModelVersion).filter(
            ModelVersion.model_id == model_id,
            ModelVersion.version == version
        ).first()
    
    def get_all_by_model(self, model_id: UUID) -> List[ModelVersion]:
        """Get all versions of a model."""
        return self.db.query(ModelVersion).filter(
            ModelVersion.model_id == model_id
        ).order_by(ModelVersion.created_at.desc()).all()
    
    def get_default_version(self, model_id: UUID) -> Optional[ModelVersion]:
        """Get the default version of a model."""
        return self.db.query(ModelVersion).filter(
            ModelVersion.model_id == model_id,
            ModelVersion.is_default == True
        ).first()
    
    def get_active_versions(self, model_id: UUID) -> List[ModelVersion]:
        """Get all active versions of a model."""
        return self.db.query(ModelVersion).filter(
            ModelVersion.model_id == model_id,
            ModelVersion.is_active == True
        ).all()
    
    def update(
        self,
        version_id: UUID,
        is_active: Optional[bool] = None,
        is_default: Optional[bool] = None,
        metrics: Optional[Dict[str, Any]] = None
    ) -> Optional[ModelVersion]:
        """Update a model version."""
        version = self.get_by_id(version_id)
        if not version:
            return None
        
        if is_active is not None:
            version.is_active = is_active
        if is_default is not None:
            # If setting as default, unset other defaults for this model
            if is_default:
                self.db.query(ModelVersion).filter(
                    ModelVersion.model_id == version.model_id,
                    ModelVersion.is_default == True
                ).update({"is_default": False})
            version.is_default = is_default
        if metrics is not None:
            version.metrics = metrics
        
        self.db.commit()
        self.db.refresh(version)
        return version
    
    def set_default_version(
        self,
        model_id: UUID,
        version: str
    ) -> Optional[ModelVersion]:
        """Set a specific version as the default."""
        # Unset all defaults for this model
        self.db.query(ModelVersion).filter(
            ModelVersion.model_id == model_id,
            ModelVersion.is_default == True
        ).update({"is_default": False})
        
        # Set the new default
        model_version = self.get_by_model_and_version(model_id, version)
        if model_version:
            model_version.is_default = True
            self.db.commit()
            self.db.refresh(model_version)
        
        return model_version
    
    def delete(self, version_id: UUID) -> bool:
        """Delete a model version."""
        version = self.get_by_id(version_id)
        if not version:
            return False
        
        self.db.delete(version)
        self.db.commit()
        return True
