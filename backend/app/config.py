from pydantic_settings import BaseSettings
from typing import Literal


class Settings(BaseSettings):
    database_url: str = "postgresql://user:password@localhost:5432/mlserving"
    redis_url: str = "redis://localhost:6379"
    jwt_secret: str = "your-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24
    storage_type: Literal["local", "s3"] = "local"
    local_storage_path: str = "/data/models"
    s3_bucket_name: str = ""
    s3_region: str = "us-east-1"
    max_model_size_gb: int = 5
    
    # OpenTelemetry settings
    otel_enabled: bool = True
    otel_service_name: str = "ml-platform-backend"
    otel_exporter_otlp_endpoint: str = "http://tempo:4317"
    
    # Logging settings
    log_level: str = "INFO"
    log_format: Literal["json", "text"] = "json"
    
    # OAuth 2.0 settings
    oauth_enabled: bool = False
    oauth_provider: Literal["google", "github", "okta"] = "google"
    oauth_client_id: str = ""
    oauth_client_secret: str = ""
    oauth_redirect_uri: str = "http://localhost:8000/api/auth/callback"
    oauth_google_server_metadata_url: str = "https://accounts.google.com/.well-known/openid-configuration"
    oauth_github_authorize_url: str = "https://github.com/login/oauth/authorize"
    oauth_github_access_token_url: str = "https://github.com/login/oauth/access_token"
    oauth_github_api_base_url: str = "https://api.github.com/"
    
    # Security settings
    https_only: bool = False
    
    class Config:
        env_file = ".env"


settings = Settings()
