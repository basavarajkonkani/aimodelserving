from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_
from app.models.model import Model
from app.models.model_version import ModelVersion


class ModelRepository:
    """Repository for Model CRUD operations."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create(
        self,
        name: str,
        framework: str,
        description: Optional[str],
        created_by: UUID
    ) -> Model:
        """Create a new model."""
        model = Model(
            name=name,
            framework=framework,
            description=description,
            created_by=created_by
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return model
    
    def get_by_id(self, model_id: UUID) -> Optional[Model]:
        """Get a model by ID with all versions."""
        return self.db.query(Model).options(
            joinedload(Model.versions)
        ).filter(Model.id == model_id).first()
    
    def get_by_name(self, name: str) -> Optional[Model]:
        """Get a model by name."""
        return self.db.query(Model).filter(Model.name == name).first()
    
    def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        search: Optional[str] = None,
        framework: Optional[str] = None
    ) -> List[Model]:
        """Get all models with optional filtering and pagination."""
        query = self.db.query(Model).options(joinedload(Model.versions))
        
        if search:
            query = query.filter(
                or_(
                    Model.name.ilike(f"%{search}%"),
                    Model.description.ilike(f"%{search}%")
                )
            )
        
        if framework:
            query = query.filter(Model.framework == framework)
        
        return query.offset(skip).limit(limit).all()
    
    def count(
        self,
        search: Optional[str] = None,
        framework: Optional[str] = None
    ) -> int:
        """Count models with optional filtering."""
        query = self.db.query(Model)
        
        if search:
            query = query.filter(
                or_(
                    Model.name.ilike(f"%{search}%"),
                    Model.description.ilike(f"%{search}%")
                )
            )
        
        if framework:
            query = query.filter(Model.framework == framework)
        
        return query.count()
    
    def update(
        self,
        model_id: UUID,
        name: Optional[str] = None,
        framework: Optional[str] = None,
        description: Optional[str] = None
    ) -> Optional[Model]:
        """Update a model."""
        model = self.get_by_id(model_id)
        if not model:
            return None
        
        if name is not None:
            model.name = name
        if framework is not None:
            model.framework = framework
        if description is not None:
            model.description = description
        
        self.db.commit()
        self.db.refresh(model)
        return model
    
    def delete(self, model_id: UUID) -> bool:
        """Delete a model and all its versions (cascade)."""
        model = self.get_by_id(model_id)
        if not model:
            return False
        
        self.db.delete(model)
        self.db.commit()
        return True
