import boto3
from botocore.exceptions import ClientError
from typing import BinaryIO
from .base import StorageBackend


class S3StorageBackend(StorageBackend):
    """AWS S3 storage backend."""
    
    def __init__(self, bucket_name: str, region: str = "us-east-1"):
        """
        Initialize S3 storage backend.
        
        Args:
            bucket_name: Name of the S3 bucket
            region: AWS region
        """
        self.bucket_name = bucket_name
        self.region = region
        self.s3_client = boto3.client("s3", region_name=region)
    
    def upload(self, file: BinaryIO, destination: str) -> str:
        """
        Upload a file to S3.
        
        Args:
            file: File-like object to upload
            destination: Destination key in S3
            
        Returns:
            str: The S3 URI where the file was uploaded
        """
        try:
            self.s3_client.upload_fileobj(file, self.bucket_name, destination)
            return f"s3://{self.bucket_name}/{destination}"
        except ClientError as e:
            raise Exception(f"Failed to upload to S3: {str(e)}")
    
    def download(self, source: str, destination: str) -> str:
        """
        Download a file from S3.
        
        Args:
            source: Source key in S3 (can be s3:// URI or just the key)
            destination: Local destination path
            
        Returns:
            str: The local path where the file was downloaded
        """
        # Extract key from S3 URI if provided
        if source.startswith("s3://"):
            source = source.replace(f"s3://{self.bucket_name}/", "")
        
        try:
            self.s3_client.download_file(self.bucket_name, source, destination)
            return destination
        except ClientError as e:
            raise Exception(f"Failed to download from S3: {str(e)}")
    
    def delete(self, path: str) -> bool:
        """
        Delete a file from S3.
        
        Args:
            path: Path to the file in S3 (can be s3:// URI or just the key)
            
        Returns:
            bool: True if deletion was successful, False otherwise
        """
        # Extract key from S3 URI if provided
        if path.startswith("s3://"):
            path = path.replace(f"s3://{self.bucket_name}/", "")
        
        try:
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=path)
            return True
        except ClientError:
            return False
