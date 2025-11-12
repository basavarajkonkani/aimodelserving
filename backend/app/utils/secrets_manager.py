"""
Secrets Manager Integration

Provides integration with AWS Secrets Manager for retrieving sensitive configuration
in production environments. Falls back to environment variables for local development.
"""
import json
import os
from typing import Dict, Optional, Any
from functools import lru_cache
import logging

logger = logging.getLogger(__name__)


class SecretsManager:
    """
    Manages retrieval of secrets from AWS Secrets Manager or environment variables.
    
    In production, secrets are retrieved from AWS Secrets Manager.
    In development, secrets are read from environment variables.
    """
    
    def __init__(self, use_aws: bool = None):
        """
        Initialize the secrets manager.
        
        Args:
            use_aws: Whether to use AWS Secrets Manager. If None, auto-detect based on environment.
        """
        if use_aws is None:
            # Auto-detect: use AWS if running in production (AWS_REGION is set)
            self.use_aws = bool(os.getenv('AWS_REGION'))
        else:
            self.use_aws = use_aws
        
        self._boto3_client = None
        
        if self.use_aws:
            try:
                import boto3
                from botocore.exceptions import ClientError
                self._boto3 = boto3
                self._ClientError = ClientError
                logger.info("AWS Secrets Manager integration enabled")
            except ImportError:
                logger.warning("boto3 not installed, falling back to environment variables")
                self.use_aws = False
    
    @property
    def client(self):
        """Lazy initialization of boto3 client."""
        if self._boto3_client is None and self.use_aws:
            region = os.getenv('AWS_REGION', 'us-east-1')
            self._boto3_client = self._boto3.client('secretsmanager', region_name=region)
        return self._boto3_client
    
    @lru_cache(maxsize=32)
    def get_secret(self, secret_name: str) -> Dict[str, Any]:
        """
        Retrieve a secret from AWS Secrets Manager or environment variables.
        
        Args:
            secret_name: Name of the secret to retrieve
            
        Returns:
            Dictionary containing the secret values
            
        Raises:
            Exception: If secret cannot be retrieved
        """
        if self.use_aws:
            return self._get_secret_from_aws(secret_name)
        else:
            return self._get_secret_from_env(secret_name)
    
    def _get_secret_from_aws(self, secret_name: str) -> Dict[str, Any]:
        """
        Retrieve secret from AWS Secrets Manager.
        
        Args:
            secret_name: Name of the secret in AWS Secrets Manager
            
        Returns:
            Dictionary containing the secret values
            
        Raises:
            Exception: If secret cannot be retrieved
        """
        try:
            response = self.client.get_secret_value(SecretId=secret_name)
            
            # Parse the secret string as JSON
            if 'SecretString' in response:
                secret_data = json.loads(response['SecretString'])
                logger.info(f"Successfully retrieved secret: {secret_name}")
                return secret_data
            else:
                # Binary secrets are not supported in this implementation
                raise Exception(f"Binary secrets are not supported: {secret_name}")
                
        except self._ClientError as e:
            error_code = e.response['Error']['Code']
            
            if error_code == 'ResourceNotFoundException':
                raise Exception(f"Secret not found: {secret_name}")
            elif error_code == 'InvalidRequestException':
                raise Exception(f"Invalid request for secret: {secret_name}")
            elif error_code == 'InvalidParameterException':
                raise Exception(f"Invalid parameter for secret: {secret_name}")
            elif error_code == 'DecryptionFailure':
                raise Exception(f"Failed to decrypt secret: {secret_name}")
            elif error_code == 'InternalServiceError':
                raise Exception(f"AWS Secrets Manager internal error for: {secret_name}")
            else:
                raise Exception(f"Failed to retrieve secret {secret_name}: {str(e)}")
                
        except Exception as e:
            raise Exception(f"Unexpected error retrieving secret {secret_name}: {str(e)}")
    
    def _get_secret_from_env(self, secret_name: str) -> Dict[str, Any]:
        """
        Retrieve secret from environment variables.
        
        For development/testing, secrets are read from environment variables.
        The secret_name is used as a prefix for related environment variables.
        
        Args:
            secret_name: Prefix for environment variables
            
        Returns:
            Dictionary containing the secret values from environment
        """
        # Map common secret names to environment variables
        secret_mappings = {
            'database': {
                'username': os.getenv('DB_USERNAME', 'user'),
                'password': os.getenv('DB_PASSWORD', 'password'),
                'host': os.getenv('DB_HOST', 'localhost'),
                'port': os.getenv('DB_PORT', '5432'),
                'database': os.getenv('DB_NAME', 'mlserving')
            },
            'jwt': {
                'secret': os.getenv('JWT_SECRET', 'your-secret-key-change-in-production'),
                'algorithm': os.getenv('JWT_ALGORITHM', 'HS256')
            },
            'oauth': {
                'client_id': os.getenv('OAUTH_CLIENT_ID', ''),
                'client_secret': os.getenv('OAUTH_CLIENT_SECRET', '')
            },
            'aws': {
                'access_key_id': os.getenv('AWS_ACCESS_KEY_ID', ''),
                'secret_access_key': os.getenv('AWS_SECRET_ACCESS_KEY', ''),
                's3_bucket': os.getenv('S3_BUCKET_NAME', '')
            }
        }
        
        # Return the mapped values or empty dict if not found
        return secret_mappings.get(secret_name, {})
    
    def get_database_url(self) -> str:
        """
        Get database connection URL.
        
        Returns:
            PostgreSQL connection URL
        """
        # First try direct environment variable
        db_url = os.getenv('DATABASE_URL')
        if db_url:
            return db_url
        
        # Otherwise, construct from secrets
        db_secret = self.get_secret('database')
        return (
            f"postgresql://{db_secret['username']}:{db_secret['password']}"
            f"@{db_secret['host']}:{db_secret['port']}/{db_secret['database']}"
        )
    
    def rotate_secret(self, secret_name: str, new_value: Dict[str, Any]) -> bool:
        """
        Rotate a secret in AWS Secrets Manager.
        
        Args:
            secret_name: Name of the secret to rotate
            new_value: New secret value as dictionary
            
        Returns:
            True if rotation was successful
            
        Raises:
            Exception: If rotation fails or AWS is not enabled
        """
        if not self.use_aws:
            raise Exception("Secret rotation is only supported with AWS Secrets Manager")
        
        try:
            self.client.update_secret(
                SecretId=secret_name,
                SecretString=json.dumps(new_value)
            )
            
            # Clear cache for this secret
            self.get_secret.cache_clear()
            
            logger.info(f"Successfully rotated secret: {secret_name}")
            return True
            
        except self._ClientError as e:
            raise Exception(f"Failed to rotate secret {secret_name}: {str(e)}")


# Global secrets manager instance
_secrets_manager: Optional[SecretsManager] = None


def get_secrets_manager() -> SecretsManager:
    """
    Get the global secrets manager instance.
    
    Returns:
        SecretsManager instance
    """
    global _secrets_manager
    if _secrets_manager is None:
        _secrets_manager = SecretsManager()
    return _secrets_manager


def get_secret(secret_name: str) -> Dict[str, Any]:
    """
    Convenience function to get a secret.
    
    Args:
        secret_name: Name of the secret to retrieve
        
    Returns:
        Dictionary containing the secret values
    """
    return get_secrets_manager().get_secret(secret_name)
