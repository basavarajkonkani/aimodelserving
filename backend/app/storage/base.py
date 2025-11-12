from abc import ABC, abstractmethod
from typing import BinaryIO


class StorageBackend(ABC):
    """Abstract base class for storage backends."""
    
    @abstractmethod
    def upload(self, file: BinaryIO, destination: str) -> str:
        """
        Upload a file to the storage backend.
        
        Args:
            file: File-like object to upload
            destination: Destination path in the storage backend
            
        Returns:
            str: The storage path where the file was uploaded
        """
        pass
    
    @abstractmethod
    def download(self, source: str, destination: str) -> str:
        """
        Download a file from the storage backend.
        
        Args:
            source: Source path in the storage backend
            destination: Local destination path
            
        Returns:
            str: The local path where the file was downloaded
        """
        pass
    
    @abstractmethod
    def delete(self, path: str) -> bool:
        """
        Delete a file from the storage backend.
        
        Args:
            path: Path to the file in the storage backend
            
        Returns:
            bool: True if deletion was successful, False otherwise
        """
        pass
