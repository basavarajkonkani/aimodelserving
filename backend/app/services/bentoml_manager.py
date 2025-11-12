"""
BentoML service lifecycle management.
Handles building, deploying, and managing BentoML services.
"""
import os
import subprocess
import tempfile
import shutil
import time
import signal
import requests
from pathlib import Path
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.models.model_version import ModelVersion
from app.models.model import Model
from app.services.bentoml_templates import BentoMLTemplateGenerator
from app.storage.factory import get_storage_backend
from app.config import settings
from app.tracing import get_tracer
import logging

logger = logging.getLogger(__name__)
tracer = get_tracer()


class BentoMLServiceManager:
    """Manages BentoML service lifecycle operations."""
    
    def __init__(self, db: Session):
        self.db = db
        self.storage = get_storage_backend()
        self.base_port = 5000  # Starting port for BentoML services
        self.service_dir = Path("/tmp/bentoml_services")
        self.service_dir.mkdir(exist_ok=True)
    
    def build_and_deploy_service(
        self,
        model_id: str,
        version_id: str
    ) -> Dict[str, Any]:
        """
        Build Bento from model artifact and deploy as service.
        
        Args:
            model_id: UUID of the model
            version_id: UUID of the model version
            
        Returns:
            Dictionary with service metadata (port, pid, status, url)
        """
        # Get model and version from database
        model_version = self.db.query(ModelVersion).filter(
            ModelVersion.id == version_id
        ).first()
        
        if not model_version:
            raise ValueError(f"Model version {version_id} not found")
        
        model = self.db.query(Model).filter(Model.id == model_id).first()
        if not model:
            raise ValueError(f"Model {model_id} not found")
        
        try:
            with tracer.start_as_current_span("bentoml.build_and_deploy") as span:
                span.set_attribute("model.name", model.name)
                span.set_attribute("model.version", model_version.version)
                span.set_attribute("model.framework", model.framework)
                
                # Step 1: Download model artifact from storage
                with tracer.start_as_current_span("bentoml.download_artifact") as download_span:
                    logger.info(f"Downloading model artifact for {model.name}:{model_version.version}")
                    download_span.set_attribute("storage.path", model_version.storage_path)
                    local_model_path = self._download_model_artifact(model_version)
                    download_span.set_attribute("local.path", local_model_path)
                
                # Step 2: Generate BentoML service code
                with tracer.start_as_current_span("bentoml.generate_service") as gen_span:
                    logger.info(f"Generating BentoML service code for {model.name}")
                    service_path = self._generate_service_files(
                        model, model_version, local_model_path
                    )
                    gen_span.set_attribute("service.path", str(service_path))
                
                # Step 3: Build Bento
                with tracer.start_as_current_span("bentoml.build_bento") as build_span:
                    logger.info(f"Building Bento for {model.name}:{model_version.version}")
                    bento_tag = self._build_bento(service_path, model.name, model_version.version)
                    build_span.set_attribute("bento.tag", bento_tag)
                
                # Step 4: Deploy service
                with tracer.start_as_current_span("bentoml.deploy_service") as deploy_span:
                    logger.info(f"Deploying BentoML service for {model.name}")
                    service_metadata = self._deploy_service(bento_tag, model.name, model_version.version)
                    deploy_span.set_attribute("service.port", service_metadata["port"])
                    deploy_span.set_attribute("service.url", service_metadata["url"])
                
                # Step 5: Update database with service metadata
                model_version.service_port = service_metadata["port"]
                model_version.service_pid = service_metadata["pid"]
                model_version.service_status = service_metadata["status"]
                model_version.service_url = service_metadata["url"]
                self.db.commit()
                
                logger.info(f"Service deployed successfully: {service_metadata['url']}")
                span.set_attribute("deployment.status", "success")
                return service_metadata
            
        except Exception as e:
            logger.error(f"Failed to build and deploy service: {str(e)}")
            # Update status to failed
            model_version.service_status = "failed"
            self.db.commit()
            raise
    
    def _download_model_artifact(self, model_version: ModelVersion) -> str:
        """Download model artifact from storage to local temp directory."""
        temp_dir = tempfile.mkdtemp(dir=self.service_dir)
        local_path = os.path.join(temp_dir, "model_artifact")
        
        # Download from storage backend
        self.storage.download(model_version.storage_path, local_path)
        
        return local_path
    
    def _generate_service_files(
        self,
        model: Model,
        model_version: ModelVersion,
        model_artifact_path: str
    ) -> str:
        """Generate BentoML service files (service.py and bentofile.yaml)."""
        # Create service directory
        service_dir = self.service_dir / f"{model.name}_{model_version.version}"
        service_dir.mkdir(exist_ok=True)
        
        # Generate service code
        service_code = BentoMLTemplateGenerator.generate_service_code(
            model_name=model.name,
            framework=model.framework,
            version=model_version.version,
            input_schema=model_version.input_schema,
            output_schema=model_version.output_schema
        )
        
        # Write service.py
        service_file = service_dir / "service.py"
        service_file.write_text(service_code)
        
        # Generate bentofile.yaml
        # Check if GPU should be enabled (can be configured per model or globally)
        enable_gpu = getattr(settings, 'BENTOML_ENABLE_GPU', False)
        bentofile_content = BentoMLTemplateGenerator.generate_bentofile(
            model_name=model.name,
            framework=model.framework,
            version=model_version.version,
            enable_gpu=enable_gpu
        )
        
        # Write bentofile.yaml
        bentofile = service_dir / "bentofile.yaml"
        bentofile.write_text(bentofile_content)
        
        # Copy model artifact to service directory
        shutil.copy(model_artifact_path, service_dir / "model_artifact")
        
        return str(service_dir)
    
    def _build_bento(self, service_path: str, model_name: str, version: str) -> str:
        """
        Build Bento using bentoml build command.
        
        Returns:
            Bento tag (name:version)
        """
        try:
            # Run bentoml build
            result = subprocess.run(
                ["bentoml", "build", service_path],
                capture_output=True,
                text=True,
                check=True
            )
            
            # Extract bento tag from output
            # BentoML outputs something like "Successfully built Bento(tag="model_name:hash")"
            output = result.stdout
            if "Successfully built" in output:
                # Parse the tag from output
                bento_tag = f"{model_name}:{version}"
                return bento_tag
            else:
                raise RuntimeError(f"Failed to parse bento tag from output: {output}")
                
        except subprocess.CalledProcessError as e:
            logger.error(f"Bento build failed: {e.stderr}")
            raise RuntimeError(f"Bento build failed: {e.stderr}")
    
    def _deploy_service(
        self,
        bento_tag: str,
        model_name: str,
        version: str
    ) -> Dict[str, Any]:
        """
        Deploy BentoML service as a subprocess.
        
        Returns:
            Service metadata dictionary
        """
        # Find available port
        port = self._find_available_port()
        
        # Start BentoML server as subprocess
        try:
            process = subprocess.Popen(
                [
                    "bentoml", "serve", bento_tag,
                    "--port", str(port),
                    "--host", "0.0.0.0"
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Wait for service to start and verify health
            service_url = f"http://localhost:{port}"
            if self._wait_for_service_health(service_url):
                return {
                    "port": port,
                    "pid": process.pid,
                    "status": "running",
                    "url": service_url
                }
            else:
                # Service failed to start
                process.kill()
                raise RuntimeError("Service failed health check")
                
        except Exception as e:
            logger.error(f"Failed to deploy service: {str(e)}")
            raise
    
    def _find_available_port(self) -> int:
        """Find an available port for the service."""
        import socket
        
        # Try ports starting from base_port
        for port in range(self.base_port, self.base_port + 1000):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                try:
                    s.bind(("", port))
                    return port
                except OSError:
                    continue
        
        raise RuntimeError("No available ports found")
    
    def _wait_for_service_health(
        self,
        service_url: str,
        timeout: int = 30,
        interval: int = 2
    ) -> bool:
        """
        Wait for service to become healthy.
        
        Args:
            service_url: Base URL of the service
            timeout: Maximum time to wait in seconds
            interval: Time between health checks in seconds
            
        Returns:
            True if service is healthy, False otherwise
        """
        start_time = time.time()
        health_url = f"{service_url}/healthz"
        
        while time.time() - start_time < timeout:
            try:
                response = requests.get(health_url, timeout=5)
                if response.status_code == 200:
                    logger.info(f"Service is healthy at {service_url}")
                    return True
            except requests.exceptions.RequestException:
                pass
            
            time.sleep(interval)
        
        logger.error(f"Service health check timed out for {service_url}")
        return False
    
    def health_check(self, version_id: str) -> Dict[str, Any]:
        """
        Check if service is running and healthy.
        
        Args:
            version_id: UUID of the model version
            
        Returns:
            Health status dictionary
        """
        model_version = self.db.query(ModelVersion).filter(
            ModelVersion.id == version_id
        ).first()
        
        if not model_version:
            raise ValueError(f"Model version {version_id} not found")
        
        if not model_version.service_url:
            return {
                "healthy": False,
                "status": "not_deployed",
                "message": "Service not deployed"
            }
        
        try:
            health_url = f"{model_version.service_url}/healthz"
            response = requests.get(health_url, timeout=5)
            
            if response.status_code == 200:
                return {
                    "healthy": True,
                    "status": "running",
                    "url": model_version.service_url,
                    "port": model_version.service_port
                }
            else:
                return {
                    "healthy": False,
                    "status": "unhealthy",
                    "message": f"Health check returned status {response.status_code}"
                }
        except requests.exceptions.RequestException as e:
            return {
                "healthy": False,
                "status": "unreachable",
                "message": str(e)
            }
    
    def shutdown_service(self, version_id: str) -> bool:
        """
        Shutdown BentoML service for model deactivation.
        
        Args:
            version_id: UUID of the model version
            
        Returns:
            True if shutdown successful, False otherwise
        """
        model_version = self.db.query(ModelVersion).filter(
            ModelVersion.id == version_id
        ).first()
        
        if not model_version:
            raise ValueError(f"Model version {version_id} not found")
        
        if not model_version.service_pid:
            logger.warning(f"No service PID found for version {version_id}")
            return False
        
        try:
            # Send SIGTERM to gracefully shutdown the process
            os.kill(model_version.service_pid, signal.SIGTERM)
            
            # Wait for process to terminate
            time.sleep(2)
            
            # Check if process is still running
            try:
                os.kill(model_version.service_pid, 0)
                # Process still running, force kill
                os.kill(model_version.service_pid, signal.SIGKILL)
            except OSError:
                # Process already terminated
                pass
            
            # Update database
            model_version.service_status = "stopped"
            model_version.service_pid = None
            self.db.commit()
            
            logger.info(f"Service shutdown successfully for version {version_id}")
            return True
            
        except OSError as e:
            logger.error(f"Failed to shutdown service: {str(e)}")
            model_version.service_status = "failed"
            self.db.commit()
            return False
