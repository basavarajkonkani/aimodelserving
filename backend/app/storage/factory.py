from app.config import settings
from .base import StorageBackend
from .local import LocalStorageBackend
from .s3 import S3StorageBackend


def get_storage_backend() -> StorageBackend:
    """
    Factory function to get the appropriate storage backend based on configuration.
    
    Returns:
        StorageBackend: Configured storage backend instance
    """
    if settings.storage_type == "s3":
        if not settings.s3_bucket_name:
            raise ValueError("S3 bucket name must be configured when using S3 storage")
        return S3StorageBackend(
            bucket_name=settings.s3_bucket_name,
            region=settings.s3_region
        )
    else:  # default to local
        return LocalStorageBackend(base_path=settings.local_storage_path)
