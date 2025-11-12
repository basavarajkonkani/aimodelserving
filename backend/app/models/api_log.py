from sqlalchemy import Column, String, Integer, BigInteger, Text, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
from app.database import Base


class APILog(Base):
    __tablename__ = "api_logs"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    model_id = Column(UUID(as_uuid=True), ForeignKey("models.id"))
    version_id = Column(UUID(as_uuid=True), ForeignKey("model_versions.id"))
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    endpoint = Column(String(255), nullable=False)
    method = Column(String(10), nullable=False)
    status_code = Column(Integer, nullable=False)
    latency_ms = Column(Integer, nullable=False)
    request_size_bytes = Column(Integer)
    response_size_bytes = Column(Integer)
    error_message = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
