from sqlalchemy import Column, String, Text, BigInteger, Boolean, DateTime, ForeignKey, UniqueConstraint, Integer
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from app.database import Base


class ModelVersion(Base):
    __tablename__ = "model_versions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_id = Column(UUID(as_uuid=True), ForeignKey("models.id", ondelete="CASCADE"), nullable=False)
    version = Column(String(50), nullable=False)
    storage_path = Column(Text, nullable=False)
    size_bytes = Column(BigInteger, nullable=False)
    input_schema = Column(JSONB, nullable=False)
    output_schema = Column(JSONB)
    metrics = Column(JSONB)
    is_active = Column(Boolean, default=False, nullable=False)
    is_default = Column(Boolean, default=False, nullable=False)
    
    # BentoML service metadata
    service_port = Column(Integer)
    service_pid = Column(Integer)
    service_status = Column(String(20))  # running, stopped, failed
    service_url = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    model = relationship("Model", back_populates="versions")
    
    __table_args__ = (
        UniqueConstraint('model_id', 'version', name='uq_model_version'),
    )
