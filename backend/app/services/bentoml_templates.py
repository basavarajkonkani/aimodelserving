"""
BentoML service template generator for different ML frameworks.
Generates service code and bentofile.yaml based on model metadata.
"""
from typing import Dict, Any
import json


class BentoMLTemplateGenerator:
    """Generates BentoML service templates for different ML frameworks."""
    
    @staticmethod
    def generate_service_code(
        model_name: str,
        framework: str,
        version: str,
        input_schema: Dict[str, Any],
        output_schema: Dict[str, Any] = None
    ) -> str:
        """
        Generate BentoML service code based on model framework.
        
        Args:
            model_name: Name of the model
            framework: ML framework (tensorflow, pytorch, scikit-learn)
            version: Model version
            input_schema: JSON schema for input validation
            output_schema: JSON schema for output (optional)
            
        Returns:
            Python code string for BentoML service
        """
        framework_lower = framework.lower()
        
        if framework_lower in ["tensorflow", "keras"]:
            return BentoMLTemplateGenerator._generate_tensorflow_service(
                model_name, version, input_schema, output_schema
            )
        elif framework_lower == "pytorch":
            return BentoMLTemplateGenerator._generate_pytorch_service(
                model_name, version, input_schema, output_schema
            )
        elif framework_lower in ["scikit-learn", "sklearn"]:
            return BentoMLTemplateGenerator._generate_sklearn_service(
                model_name, version, input_schema, output_schema
            )
        else:
            raise ValueError(f"Unsupported framework: {framework}")
    
    @staticmethod
    def _generate_tensorflow_service(
        model_name: str,
        version: str,
        input_schema: Dict[str, Any],
        output_schema: Dict[str, Any] = None
    ) -> str:
        """Generate TensorFlow/Keras service template."""
        return f'''import bentoml
import numpy as np
from bentoml.io import JSON
import tensorflow as tf
from typing import List
import time
import logging

logger = logging.getLogger(__name__)

@bentoml.service(
    name="{model_name}_service",
    resources={{"cpu": "2", "memory": "4Gi"}},
    traffic={{"timeout": 60}}
)
class {model_name.replace("-", "_").title()}Service:
    """BentoML service for {model_name} TensorFlow model with adaptive batching."""
    
    def __init__(self):
        # Load the TensorFlow model with timing
        start_time = time.time()
        self.model = bentoml.tensorflow.get("{model_name}:{version}").load_model()
        load_time = time.time() - start_time
        
        logger.info(f"Model {{model_name}} loaded successfully in {{load_time:.2f}}s")
        
        # Verify load time meets requirements (< 2s for models under 500MB)
        if load_time > 2.0:
            logger.warning(f"Model load time {{load_time:.2f}}s exceeds 2s threshold")
        
        # Warmup: run a dummy prediction to preload model
        try:
            warmup_start = time.time()
            dummy_input = self._create_dummy_input()
            _ = self.model.predict(dummy_input)
            warmup_time = time.time() - warmup_start
            logger.info(f"Model warmup completed in {{warmup_time:.2f}}s")
        except Exception as e:
            logger.warning(f"Model warmup failed: {{e}}")
    
    @bentoml.api(
        input=JSON(pydantic_model=None),
        output=JSON(),
        route="/predict",
        batchable=True
    )
    @bentoml.batch(
        max_batch_size=32,
        max_latency_ms=100
    )
    def predict(self, input_data: List[dict]) -> List[dict]:
        """
        Run inference on input data with adaptive batching.
        
        Expected input schema: {json.dumps(input_schema, indent=8)}
        """
        start_time = time.time()
        batch_size = len(input_data)
        logger.info(f"Processing batch of size {{batch_size}}")
        
        try:
            # Batch preprocessing
            inputs = self._preprocess_batch(input_data)
            
            # Run batch inference
            predictions = self.model.predict(inputs)
            
            # Batch postprocessing
            results = self._postprocess_batch(predictions)
            
            latency_ms = (time.time() - start_time) * 1000
            logger.info(f"Batch inference completed in {{latency_ms:.2f}}ms")
            
            return [{{"predictions": result}} for result in results]
        except Exception as e:
            logger.error(f"Batch inference failed: {{str(e)}}")
            return [{{"error": str(e)}} for _ in input_data]
    
    def _create_dummy_input(self) -> np.ndarray:
        """Create dummy input for model warmup."""
        # Create a simple dummy input - adjust based on your model
        return np.zeros((1, 10), dtype=np.float32)
    
    def _preprocess_batch(self, input_data: List[dict]) -> np.ndarray:
        """Preprocess batch of input data for TensorFlow model."""
        # Convert list of dicts to batch numpy array
        batch = []
        for item in input_data:
            if isinstance(item, dict):
                values = list(item.values())
                batch.append(values)
            else:
                batch.append(item)
        return np.array(batch, dtype=np.float32)
    
    def _postprocess_batch(self, predictions: np.ndarray) -> List:
        """Postprocess batch of model outputs."""
        # Convert numpy array to list of serializable results
        if isinstance(predictions, np.ndarray):
            return predictions.tolist()
        return list(predictions)
    
    def _preprocess_input(self, input_data: dict) -> np.ndarray:
        """Preprocess single input data for TensorFlow model."""
        # Convert input to numpy array based on schema
        # This is a basic implementation - customize based on your model
        if isinstance(input_data, dict):
            # Handle dict inputs
            values = list(input_data.values())
            return np.array(values, dtype=np.float32)
        return np.array(input_data, dtype=np.float32)
    
    def _postprocess_output(self, predictions: np.ndarray) -> dict:
        """Postprocess model output."""
        # Convert numpy array to serializable format
        if isinstance(predictions, np.ndarray):
            return predictions.tolist()
        return predictions
'''
    
    @staticmethod
    def _generate_pytorch_service(
        model_name: str,
        version: str,
        input_schema: Dict[str, Any],
        output_schema: Dict[str, Any] = None
    ) -> str:
        """Generate PyTorch service template."""
        return f'''import bentoml
import torch
import numpy as np
from bentoml.io import JSON
from typing import List
import time
import logging

logger = logging.getLogger(__name__)

@bentoml.service(
    name="{model_name}_service",
    resources={{"cpu": "2", "memory": "4Gi"}},
    traffic={{"timeout": 60}}
)
class {model_name.replace("-", "_").title()}Service:
    """BentoML service for {model_name} PyTorch model with adaptive batching."""
    
    def __init__(self):
        # Load the PyTorch model with timing
        start_time = time.time()
        self.model = bentoml.pytorch.get("{model_name}:{version}").load_model()
        self.model.eval()
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model.to(self.device)
        
        load_time = time.time() - start_time
        logger.info(f"Model {{model_name}} loaded in {{load_time:.2f}}s on {{self.device}}")
        
        # Verify load time meets requirements (< 2s for models under 500MB)
        if load_time > 2.0:
            logger.warning(f"Model load time {{load_time:.2f}}s exceeds 2s threshold")
        
        # Warmup: run a dummy prediction to preload model
        try:
            warmup_start = time.time()
            dummy_input = self._create_dummy_input()
            with torch.no_grad():
                _ = self.model(dummy_input)
            warmup_time = time.time() - warmup_start
            logger.info(f"Model warmup completed in {{warmup_time:.2f}}s")
        except Exception as e:
            logger.warning(f"Model warmup failed: {{e}}")
    
    @bentoml.api(
        input=JSON(pydantic_model=None),
        output=JSON(),
        route="/predict",
        batchable=True
    )
    @bentoml.batch(
        max_batch_size=32,
        max_latency_ms=100
    )
    def predict(self, input_data: List[dict]) -> List[dict]:
        """
        Run inference on input data with adaptive batching.
        
        Expected input schema: {json.dumps(input_schema, indent=8)}
        """
        start_time = time.time()
        batch_size = len(input_data)
        logger.info(f"Processing batch of size {{batch_size}}")
        
        try:
            # Batch preprocessing
            inputs = self._preprocess_batch(input_data)
            
            # Run batch inference
            with torch.no_grad():
                predictions = self.model(inputs)
            
            # Batch postprocessing
            results = self._postprocess_batch(predictions)
            
            latency_ms = (time.time() - start_time) * 1000
            logger.info(f"Batch inference completed in {{latency_ms:.2f}}ms")
            
            return [{{"predictions": result}} for result in results]
        except Exception as e:
            logger.error(f"Batch inference failed: {{str(e)}}")
            return [{{"error": str(e)}} for _ in input_data]
    
    def _create_dummy_input(self) -> torch.Tensor:
        """Create dummy input for model warmup."""
        # Create a simple dummy input - adjust based on your model
        return torch.zeros((1, 10), dtype=torch.float32).to(self.device)
    
    def _preprocess_batch(self, input_data: List[dict]) -> torch.Tensor:
        """Preprocess batch of input data for PyTorch model."""
        # Convert list of dicts to batch tensor
        batch = []
        for item in input_data:
            if isinstance(item, dict):
                values = list(item.values())
                batch.append(values)
            else:
                batch.append(item)
        
        tensor = torch.tensor(batch, dtype=torch.float32)
        return tensor.to(self.device)
    
    def _postprocess_batch(self, predictions: torch.Tensor) -> List:
        """Postprocess batch of model outputs."""
        # Convert tensor to list of serializable results
        if isinstance(predictions, torch.Tensor):
            return predictions.cpu().numpy().tolist()
        return list(predictions)
    
    def _preprocess_input(self, input_data: dict) -> torch.Tensor:
        """Preprocess input data for PyTorch model."""
        # Convert input to tensor based on schema
        if isinstance(input_data, dict):
            values = list(input_data.values())
            tensor = torch.tensor(values, dtype=torch.float32)
        else:
            tensor = torch.tensor(input_data, dtype=torch.float32)
        
        return tensor.to(self.device)
    
    def _postprocess_output(self, predictions: torch.Tensor) -> dict:
        """Postprocess model output."""
        # Convert tensor to serializable format
        if isinstance(predictions, torch.Tensor):
            return predictions.cpu().numpy().tolist()
        return predictions
'''
    
    @staticmethod
    def _generate_sklearn_service(
        model_name: str,
        version: str,
        input_schema: Dict[str, Any],
        output_schema: Dict[str, Any] = None
    ) -> str:
        """Generate Scikit-learn service template."""
        return f'''import bentoml
import numpy as np
from bentoml.io import JSON
from typing import List
import time
import logging

logger = logging.getLogger(__name__)

@bentoml.service(
    name="{model_name}_service",
    resources={{"cpu": "2", "memory": "4Gi"}},
    traffic={{"timeout": 60}}
)
class {model_name.replace("-", "_").title()}Service:
    """BentoML service for {model_name} Scikit-learn model with adaptive batching."""
    
    def __init__(self):
        # Load the Scikit-learn model with timing
        start_time = time.time()
        self.model = bentoml.sklearn.get("{model_name}:{version}").load_model()
        
        load_time = time.time() - start_time
        logger.info(f"Model {{model_name}} loaded in {{load_time:.2f}}s")
        
        # Verify load time meets requirements (< 2s for models under 500MB)
        if load_time > 2.0:
            logger.warning(f"Model load time {{load_time:.2f}}s exceeds 2s threshold")
        
        # Warmup: run a dummy prediction to preload model
        try:
            warmup_start = time.time()
            dummy_input = self._create_dummy_input()
            _ = self.model.predict(dummy_input)
            warmup_time = time.time() - warmup_start
            logger.info(f"Model warmup completed in {{warmup_time:.2f}}s")
        except Exception as e:
            logger.warning(f"Model warmup failed: {{e}}")
    
    @bentoml.api(
        input=JSON(pydantic_model=None),
        output=JSON(),
        route="/predict",
        batchable=True
    )
    @bentoml.batch(
        max_batch_size=32,
        max_latency_ms=100
    )
    def predict(self, input_data: List[dict]) -> List[dict]:
        """
        Run inference on input data with adaptive batching.
        
        Expected input schema: {json.dumps(input_schema, indent=8)}
        """
        start_time = time.time()
        batch_size = len(input_data)
        logger.info(f"Processing batch of size {{batch_size}}")
        
        try:
            # Batch preprocessing
            inputs = self._preprocess_batch(input_data)
            
            # Run batch inference
            predictions = self.model.predict(inputs)
            
            # Batch postprocessing
            results = self._postprocess_batch(predictions)
            
            latency_ms = (time.time() - start_time) * 1000
            logger.info(f"Batch inference completed in {{latency_ms:.2f}}ms")
            
            return [{{"predictions": result}} for result in results]
        except Exception as e:
            logger.error(f"Batch inference failed: {{str(e)}}")
            return [{{"error": str(e)}} for _ in input_data]
    
    def _create_dummy_input(self) -> np.ndarray:
        """Create dummy input for model warmup."""
        # Create a simple dummy input - adjust based on your model
        return np.zeros((1, 10), dtype=np.float32)
    
    def _preprocess_batch(self, input_data: List[dict]) -> np.ndarray:
        """Preprocess batch of input data for Scikit-learn model."""
        # Convert list of dicts to batch numpy array
        batch = []
        for item in input_data:
            if isinstance(item, dict):
                values = list(item.values())
                batch.append(values)
            else:
                batch.append(item)
        return np.array(batch, dtype=np.float32)
    
    def _postprocess_batch(self, predictions: np.ndarray) -> List:
        """Postprocess batch of model outputs."""
        # Convert numpy array to list of serializable results
        if isinstance(predictions, np.ndarray):
            return predictions.tolist()
        return list(predictions)
    
    def _preprocess_input(self, input_data: dict) -> np.ndarray:
        """Preprocess input data for Scikit-learn model."""
        # Convert input to numpy array based on schema
        if isinstance(input_data, dict):
            # Handle dict inputs - convert to feature array
            values = list(input_data.values())
            return np.array([values])
        return np.array(input_data).reshape(1, -1)
    
    def _postprocess_output(self, predictions: np.ndarray) -> dict:
        """Postprocess model output."""
        # Convert numpy array to serializable format
        if isinstance(predictions, np.ndarray):
            return predictions.tolist()
        return predictions
'''
    
    @staticmethod
    def generate_bentofile(
        model_name: str,
        framework: str,
        version: str,
        python_version: str = "3.9",
        enable_gpu: bool = False
    ) -> str:
        """
        Generate bentofile.yaml configuration with worker pool settings.
        
        Args:
            model_name: Name of the model
            framework: ML framework
            version: Model version
            python_version: Python version to use
            enable_gpu: Whether to enable GPU support
            
        Returns:
            YAML configuration string
        """
        framework_lower = framework.lower()
        
        # Determine dependencies based on framework
        if framework_lower in ["tensorflow", "keras"]:
            dependencies = [
                "tensorflow>=2.12.0",
                "numpy>=1.23.0"
            ]
        elif framework_lower == "pytorch":
            dependencies = [
                "torch>=2.0.0",
                "numpy>=1.23.0"
            ]
        elif framework_lower in ["scikit-learn", "sklearn"]:
            dependencies = [
                "scikit-learn>=1.3.0",
                "numpy>=1.23.0"
            ]
        else:
            dependencies = ["numpy>=1.23.0"]
        
        deps_yaml = "\n  ".join([f"- {dep}" for dep in dependencies])
        
        # Configure environment variables for worker pool and concurrency
        env_vars = {
            "BENTOML_NUM_WORKERS": "4",
            "OMP_NUM_THREADS": "2",
            "MKL_NUM_THREADS": "2",
            "OPENBLAS_NUM_THREADS": "2"
        }
        
        env_yaml = "\n  ".join([f"{key}: \"{value}\"" for key, value in env_vars.items()])
        
        # Add GPU configuration if enabled
        cuda_config = ""
        if enable_gpu:
            cuda_config = f'''
  cuda_version: "11.8"
  env:
  {env_yaml}
  CUDA_VISIBLE_DEVICES: "0"'''
        else:
            cuda_config = f'''
  env:
  {env_yaml}'''
        
        return f'''service: "service:svc"
labels:
  model: "{model_name}"
  version: "{version}"
  framework: "{framework}"
python:
  packages:
  {deps_yaml}
docker:
  distro: debian
  python_version: "{python_version}"{cuda_config}
'''
    
    @staticmethod
    def generate_input_schema_validator(input_schema: Dict[str, Any]) -> str:
        """
        Generate Pydantic model for input validation.
        
        Args:
            input_schema: JSON schema for input
            
        Returns:
            Python code for Pydantic model
        """
        if not input_schema or "properties" not in input_schema:
            return ""
        
        properties = input_schema.get("properties", {})
        required = input_schema.get("required", [])
        
        fields = []
        for field_name, field_spec in properties.items():
            field_type = field_spec.get("type", "str")
            
            # Map JSON schema types to Python types
            type_mapping = {
                "string": "str",
                "integer": "int",
                "number": "float",
                "boolean": "bool",
                "array": "list",
                "object": "dict"
            }
            
            python_type = type_mapping.get(field_type, "str")
            is_required = field_name in required
            
            if is_required:
                fields.append(f"    {field_name}: {python_type}")
            else:
                fields.append(f"    {field_name}: {python_type} = None")
        
        fields_str = "\n".join(fields)
        
        return f'''from pydantic import BaseModel

class InputSchema(BaseModel):
{fields_str}
'''
