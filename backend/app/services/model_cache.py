"""
Model caching with LRU eviction policy.
Keeps frequently accessed models in memory to reduce loading overhead.
"""
from functools import lru_cache
from typing import Any, Optional
import time
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class ModelCache:
    """
    LRU cache for ML models with size-based eviction.
    
    This cache keeps frequently accessed models in memory to avoid
    repeated loading from disk/storage.
    """
    
    def __init__(self, max_cache_size: int = 5):
        """
        Initialize model cache.
        
        Args:
            max_cache_size: Maximum number of models to keep in cache
        """
        self.max_cache_size = max_cache_size
        self.cache = {}
        self.access_times = {}
        self.load_times = {}
        logger.info(f"Model cache initialized with max size: {max_cache_size}")
    
    def get(self, model_key: str) -> Optional[Any]:
        """
        Get model from cache.
        
        Args:
            model_key: Unique identifier for the model (e.g., "model_name:version")
            
        Returns:
            Cached model or None if not in cache
        """
        if model_key in self.cache:
            self.access_times[model_key] = time.time()
            logger.debug(f"Cache hit for model: {model_key}")
            return self.cache[model_key]
        
        logger.debug(f"Cache miss for model: {model_key}")
        return None
    
    def put(self, model_key: str, model: Any, load_time: float = 0.0):
        """
        Add model to cache with LRU eviction.
        
        Args:
            model_key: Unique identifier for the model
            model: The loaded model object
            load_time: Time taken to load the model in seconds
        """
        # Check if cache is full
        if len(self.cache) >= self.max_cache_size and model_key not in self.cache:
            # Evict least recently used model
            lru_key = min(self.access_times.items(), key=lambda x: x[1])[0]
            logger.info(f"Cache full, evicting LRU model: {lru_key}")
            del self.cache[lru_key]
            del self.access_times[lru_key]
            if lru_key in self.load_times:
                del self.load_times[lru_key]
        
        # Add model to cache
        self.cache[model_key] = model
        self.access_times[model_key] = time.time()
        self.load_times[model_key] = load_time
        logger.info(f"Model cached: {model_key} (load time: {load_time:.2f}s)")
    
    def remove(self, model_key: str):
        """
        Remove model from cache.
        
        Args:
            model_key: Unique identifier for the model
        """
        if model_key in self.cache:
            del self.cache[model_key]
            del self.access_times[model_key]
            if model_key in self.load_times:
                del self.load_times[model_key]
            logger.info(f"Model removed from cache: {model_key}")
    
    def clear(self):
        """Clear all models from cache."""
        self.cache.clear()
        self.access_times.clear()
        self.load_times.clear()
        logger.info("Model cache cleared")
    
    def get_stats(self) -> dict:
        """
        Get cache statistics.
        
        Returns:
            Dictionary with cache statistics
        """
        return {
            "size": len(self.cache),
            "max_size": self.max_cache_size,
            "models": list(self.cache.keys()),
            "load_times": self.load_times.copy()
        }


# Global model cache instance
_model_cache = None


def get_model_cache(max_size: int = 5) -> ModelCache:
    """
    Get or create global model cache instance.
    
    Args:
        max_size: Maximum number of models to cache
        
    Returns:
        ModelCache instance
    """
    global _model_cache
    if _model_cache is None:
        _model_cache = ModelCache(max_cache_size=max_size)
    return _model_cache


@lru_cache(maxsize=128)
def get_model_path(model_name: str, version: str) -> str:
    """
    Get cached model path.
    
    This uses functools.lru_cache to cache path lookups.
    
    Args:
        model_name: Name of the model
        version: Model version
        
    Returns:
        Path to model artifact
    """
    # This would typically query the database or storage
    # For now, return a placeholder path
    return f"/models/{model_name}/{version}/model_artifact"


def preload_models(model_list: list):
    """
    Preload a list of models into cache during startup.
    
    Args:
        model_list: List of (model_name, version) tuples to preload
    """
    cache = get_model_cache()
    logger.info(f"Preloading {len(model_list)} models into cache")
    
    for model_name, version in model_list:
        model_key = f"{model_name}:{version}"
        try:
            start_time = time.time()
            # Load model (implementation depends on framework)
            # This is a placeholder - actual loading would use bentoml.models.get()
            logger.info(f"Preloading model: {model_key}")
            load_time = time.time() - start_time
            
            # Add to cache (placeholder - actual model would be loaded)
            # cache.put(model_key, loaded_model, load_time)
            
            logger.info(f"Model preloaded: {model_key} in {load_time:.2f}s")
        except Exception as e:
            logger.error(f"Failed to preload model {model_key}: {str(e)}")
