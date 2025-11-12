import os
import shutil
from pathlib import Path
from typing import BinaryIO
from .base import StorageBackend


class LocalStorageBackend(StorageBackend):
    """Local filesystem storage backend."""
    
    def __init__(self, base_path: str):
        """
        Initialize local storage backend.
        
        Args:
            base_path: Base directory path for storing files
        """
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
    
    def upload(self, file: BinaryIO, destination: str) -> str:
        """
        Upload a file to local filesystem.
        
        Args:
            file: File-like object to upload
            destination: Relative destination path
            
        Returns:
            str: The full storage path where the file was uploaded
        """
        full_path = self.base_path / destination
        full_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(full_path, "wb") as f:
            shutil.copyfileobj(file, f)
        
        return str(full_path)
    
    def download(self, source: str, destination: str) -> str:
        """
        Download a file from local filesystem.
        
        Args:
            source: Source path (can be absolute or relative to base_path)
            destination: Local destination path
            
        Returns:
            str: The local path where the file was downloaded
        """
        source_path = Path(source)
        if not source_path.is_absolute():
            source_path = self.base_path / source
        
        dest_path = Path(destination)
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        
        shutil.copy2(source_path, dest_path)
        return str(dest_path)
    
    def delete(self, path: str) -> bool:
        """
        Delete a file from local filesystem.
        
        Args:
            path: Path to the file (can be absolute or relative to base_path)
            
        Returns:
            bool: True if deletion was successful, False otherwise
        """
        file_path = Path(path)
        if not file_path.is_absolute():
            file_path = self.base_path / path
        
        try:
            if file_path.exists():
                if file_path.is_file():
                    file_path.unlink()
                elif file_path.is_dir():
                    shutil.rmtree(file_path)
                return True
            return False
        except Exception:
            return False
