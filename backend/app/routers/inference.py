"""
Inference proxy endpoints for routing requests to BentoML services.
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from typing import Dict, Any, List
import requests
import time
import logging
from app.database import get_db
from app.models.model import Model
from app.models.model_version import ModelVersion
from app.models.api_log import APILog
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.tracing import get_tracer, inject_trace_context

router = APIRouter(prefix="/api/v1/models", tags=["inference"])
logger = logging.getLogger(__name__)
tracer = get_tracer()


@router.post("/{model_name}/predict")
async def predict(
    model_name: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Route inference request to BentoML service for the default model version.
    
    Args:
        model_name: Name of the model
        request: FastAPI request object containing input data
        db: Database session
        current_user: Authenticated user
        
    Returns:
        Prediction results from the model
    """
    start_time = time.time()
    
    try:
        # Get model by name
        with tracer.start_as_current_span("database.query_model") as span:
            span.set_attribute("model.name", model_name)
            model = db.query(Model).filter(Model.name == model_name).first()
            if not model:
                raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
        
        # Get default active version
        with tracer.start_as_current_span("database.query_model_version") as span:
            span.set_attribute("model.id", str(model.id))
            model_version = db.query(ModelVersion).filter(
                ModelVersion.model_id == model.id,
                ModelVersion.is_default == True,
                ModelVersion.is_active == True
            ).first()
            
            if not model_version:
                raise HTTPException(
                    status_code=404,
                    detail=f"No active default version found for model '{model_name}'"
                )
            
            span.set_attribute("model.version", model_version.version)
        
        # Check if service is running
        if not model_version.service_url or model_version.service_status != "running":
            raise HTTPException(
                status_code=503,
                detail=f"Model service is not running. Status: {model_version.service_status}"
            )
        
        # Parse request body
        input_data = await request.json()
        
        # Forward request to BentoML service
        service_url = f"{model_version.service_url}/predict"
        
        # Determine timeout based on model size (5 seconds for models under 500MB)
        timeout = 5 if model_version.size_bytes < 500 * 1024 * 1024 else 30
        
        try:
            with tracer.start_as_current_span("bentoml.inference") as span:
                span.set_attribute("model.name", model_name)
                span.set_attribute("model.version", model_version.version)
                span.set_attribute("model.size_bytes", model_version.size_bytes)
                span.set_attribute("service.url", service_url)
                
                # Inject trace context into headers for propagation
                headers = {"Content-Type": "application/json"}
                inject_trace_context(headers)
                
                response = requests.post(
                    service_url,
                    json=input_data,
                    headers=headers,
                    timeout=timeout
                )
                response.raise_for_status()
                
                span.set_attribute("http.status_code", response.status_code)
            
            result = response.json()
            latency_ms = int((time.time() - start_time) * 1000)
            
            # Log successful request
            _log_api_request(
                db=db,
                model_id=model.id,
                version_id=model_version.id,
                user_id=current_user.id,
                endpoint=f"/api/v1/models/{model_name}/predict",
                method="POST",
                status_code=200,
                latency_ms=latency_ms,
                request_size=len(str(input_data)),
                response_size=len(str(result))
            )
            
            # Add metadata to response
            result["model_version"] = model_version.version
            result["latency_ms"] = latency_ms
            
            return result
            
        except requests.exceptions.Timeout:
            latency_ms = int((time.time() - start_time) * 1000)
            error_msg = f"Request timeout after {timeout} seconds"
            
            _log_api_request(
                db=db,
                model_id=model.id,
                version_id=model_version.id,
                user_id=current_user.id,
                endpoint=f"/api/v1/models/{model_name}/predict",
                method="POST",
                status_code=504,
                latency_ms=latency_ms,
                error_message=error_msg
            )
            
            raise HTTPException(status_code=504, detail=error_msg)
            
        except requests.exceptions.RequestException as e:
            latency_ms = int((time.time() - start_time) * 1000)
            error_msg = f"Service request failed: {str(e)}"
            
            _log_api_request(
                db=db,
                model_id=model.id,
                version_id=model_version.id,
                user_id=current_user.id,
                endpoint=f"/api/v1/models/{model_name}/predict",
                method="POST",
                status_code=500,
                latency_ms=latency_ms,
                error_message=error_msg
            )
            
            raise HTTPException(status_code=500, detail=error_msg)
    
    except HTTPException:
        raise
    except Exception as e:
        latency_ms = int((time.time() - start_time) * 1000)
        logger.error(f"Inference error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Inference failed: {str(e)}")


@router.post("/{model_name}/predict/batch")
async def predict_batch(
    model_name: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Route batch inference request to BentoML service.
    Supports up to 100 samples per request.
    
    Args:
        model_name: Name of the model
        request: FastAPI request object containing batch input data
        db: Database session
        current_user: Authenticated user
        
    Returns:
        Batch prediction results from the model
    """
    start_time = time.time()
    
    try:
        # Get model by name
        model = db.query(Model).filter(Model.name == model_name).first()
        if not model:
            raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
        
        # Get default active version
        model_version = db.query(ModelVersion).filter(
            ModelVersion.model_id == model.id,
            ModelVersion.is_default == True,
            ModelVersion.is_active == True
        ).first()
        
        if not model_version:
            raise HTTPException(
                status_code=404,
                detail=f"No active default version found for model '{model_name}'"
            )
        
        # Check if service is running
        if not model_version.service_url or model_version.service_status != "running":
            raise HTTPException(
                status_code=503,
                detail=f"Model service is not running. Status: {model_version.service_status}"
            )
        
        # Parse request body
        input_data = await request.json()
        
        # Validate batch size
        if "inputs" not in input_data:
            raise HTTPException(
                status_code=400,
                detail="Batch request must contain 'inputs' field with array of samples"
            )
        
        inputs = input_data["inputs"]
        if not isinstance(inputs, list):
            raise HTTPException(
                status_code=400,
                detail="'inputs' field must be an array"
            )
        
        if len(inputs) > 100:
            raise HTTPException(
                status_code=400,
                detail=f"Batch size exceeds maximum of 100 samples. Received: {len(inputs)}"
            )
        
        if len(inputs) == 0:
            raise HTTPException(
                status_code=400,
                detail="Batch request must contain at least one sample"
            )
        
        # Forward request to BentoML service
        service_url = f"{model_version.service_url}/predict"
        
        # Longer timeout for batch requests
        timeout = 30
        
        try:
            # Process batch by sending individual requests
            # (BentoML services can handle this, or we can send as batch if supported)
            results = []
            
            for input_sample in inputs:
                response = requests.post(
                    service_url,
                    json=input_sample,
                    timeout=timeout
                )
                response.raise_for_status()
                results.append(response.json())
            
            latency_ms = int((time.time() - start_time) * 1000)
            
            batch_result = {
                "predictions": results,
                "model_version": model_version.version,
                "batch_size": len(inputs),
                "latency_ms": latency_ms
            }
            
            # Log successful request
            _log_api_request(
                db=db,
                model_id=model.id,
                version_id=model_version.id,
                user_id=current_user.id,
                endpoint=f"/api/v1/models/{model_name}/predict/batch",
                method="POST",
                status_code=200,
                latency_ms=latency_ms,
                request_size=len(str(input_data)),
                response_size=len(str(batch_result))
            )
            
            return batch_result
            
        except requests.exceptions.Timeout:
            latency_ms = int((time.time() - start_time) * 1000)
            error_msg = f"Batch request timeout after {timeout} seconds"
            
            _log_api_request(
                db=db,
                model_id=model.id,
                version_id=model_version.id,
                user_id=current_user.id,
                endpoint=f"/api/v1/models/{model_name}/predict/batch",
                method="POST",
                status_code=504,
                latency_ms=latency_ms,
                error_message=error_msg
            )
            
            raise HTTPException(status_code=504, detail=error_msg)
            
        except requests.exceptions.RequestException as e:
            latency_ms = int((time.time() - start_time) * 1000)
            error_msg = f"Batch service request failed: {str(e)}"
            
            _log_api_request(
                db=db,
                model_id=model.id,
                version_id=model_version.id,
                user_id=current_user.id,
                endpoint=f"/api/v1/models/{model_name}/predict/batch",
                method="POST",
                status_code=500,
                latency_ms=latency_ms,
                error_message=error_msg
            )
            
            raise HTTPException(status_code=500, detail=error_msg)
    
    except HTTPException:
        raise
    except Exception as e:
        latency_ms = int((time.time() - start_time) * 1000)
        logger.error(f"Batch inference error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Batch inference failed: {str(e)}")


@router.post("/{model_name}/versions/{version}/predict")
async def predict_version(
    model_name: str,
    version: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Route inference request to specific model version.
    
    Args:
        model_name: Name of the model
        version: Specific version to use
        request: FastAPI request object containing input data
        db: Database session
        current_user: Authenticated user
        
    Returns:
        Prediction results from the specified model version
    """
    start_time = time.time()
    
    try:
        # Get model by name
        model = db.query(Model).filter(Model.name == model_name).first()
        if not model:
            raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
        
        # Get specific version
        model_version = db.query(ModelVersion).filter(
            ModelVersion.model_id == model.id,
            ModelVersion.version == version,
            ModelVersion.is_active == True
        ).first()
        
        if not model_version:
            raise HTTPException(
                status_code=404,
                detail=f"Version '{version}' not found or not active for model '{model_name}'"
            )
        
        # Check if service is running
        if not model_version.service_url or model_version.service_status != "running":
            raise HTTPException(
                status_code=503,
                detail=f"Model service is not running. Status: {model_version.service_status}"
            )
        
        # Parse request body
        input_data = await request.json()
        
        # Forward request to BentoML service
        service_url = f"{model_version.service_url}/predict"
        
        # Determine timeout based on model size
        timeout = 5 if model_version.size_bytes < 500 * 1024 * 1024 else 30
        
        try:
            response = requests.post(
                service_url,
                json=input_data,
                timeout=timeout
            )
            response.raise_for_status()
            
            result = response.json()
            latency_ms = int((time.time() - start_time) * 1000)
            
            # Log successful request
            _log_api_request(
                db=db,
                model_id=model.id,
                version_id=model_version.id,
                user_id=current_user.id,
                endpoint=f"/api/v1/models/{model_name}/versions/{version}/predict",
                method="POST",
                status_code=200,
                latency_ms=latency_ms,
                request_size=len(str(input_data)),
                response_size=len(str(result))
            )
            
            # Add metadata to response
            result["model_version"] = model_version.version
            result["latency_ms"] = latency_ms
            
            return result
            
        except requests.exceptions.Timeout:
            latency_ms = int((time.time() - start_time) * 1000)
            error_msg = f"Request timeout after {timeout} seconds"
            
            _log_api_request(
                db=db,
                model_id=model.id,
                version_id=model_version.id,
                user_id=current_user.id,
                endpoint=f"/api/v1/models/{model_name}/versions/{version}/predict",
                method="POST",
                status_code=504,
                latency_ms=latency_ms,
                error_message=error_msg
            )
            
            raise HTTPException(status_code=504, detail=error_msg)
            
        except requests.exceptions.RequestException as e:
            latency_ms = int((time.time() - start_time) * 1000)
            error_msg = f"Service request failed: {str(e)}"
            
            _log_api_request(
                db=db,
                model_id=model.id,
                version_id=model_version.id,
                user_id=current_user.id,
                endpoint=f"/api/v1/models/{model_name}/versions/{version}/predict",
                method="POST",
                status_code=500,
                latency_ms=latency_ms,
                error_message=error_msg
            )
            
            raise HTTPException(status_code=500, detail=error_msg)
    
    except HTTPException:
        raise
    except Exception as e:
        latency_ms = int((time.time() - start_time) * 1000)
        logger.error(f"Inference error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Inference failed: {str(e)}")


def _log_api_request(
    db: Session,
    model_id: str,
    version_id: str,
    user_id: str,
    endpoint: str,
    method: str,
    status_code: int,
    latency_ms: int,
    request_size: int = None,
    response_size: int = None,
    error_message: str = None
):
    """Helper function to log API requests to database."""
    try:
        api_log = APILog(
            model_id=model_id,
            version_id=version_id,
            user_id=user_id,
            endpoint=endpoint,
            method=method,
            status_code=status_code,
            latency_ms=latency_ms,
            request_size_bytes=request_size,
            response_size_bytes=response_size,
            error_message=error_message
        )
        db.add(api_log)
        db.commit()
    except Exception as e:
        logger.error(f"Failed to log API request: {str(e)}")
        db.rollback()
