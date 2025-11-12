"""
Locust load testing script for AI Model Serving System.

This script tests:
- Inference endpoint throughput (target: 50 requests/second)
- Concurrent model deployments
- p95 latency for different model sizes

Usage:
    locust -f tests/locustfile.py --host=http://localhost:8000
"""

import json
import random
import time
from locust import HttpUser, task, between, events
from locust.runners import MasterRunner, WorkerRunner


# Test data for inference requests
SAMPLE_INFERENCE_DATA = {
    "text_classifier": {
        "inputs": {"text": "This is a test message for sentiment analysis"}
    },
    "image_classifier": {
        "inputs": {"image_url": "https://example.com/test.jpg"}
    },
    "regression_model": {
        "inputs": {"features": [1.0, 2.0, 3.0, 4.0, 5.0]}
    }
}

# Store authentication token globally
auth_token = None
model_names = []


@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """
    Initialize test environment by creating a test user and getting auth token.
    This runs once at the start of the load test.
    """
    global auth_token, model_names
    
    # Only run on master or standalone
    if isinstance(environment.runner, MasterRunner) or isinstance(environment.runner, WorkerRunner):
        return
    
    print("Initializing load test environment...")
    
    # Get authentication token
    import requests
    try:
        response = requests.post(
            f"{environment.host}/api/auth/login",
            json={"username": "admin", "password": "admin123"}
        )
        if response.status_code == 200:
            auth_token = response.json()["access_token"]
            print(f"✓ Authentication successful")
        else:
            print(f"✗ Authentication failed: {response.status_code}")
    except Exception as e:
        print(f"✗ Failed to authenticate: {e}")
    
    # Get list of available models
    if auth_token:
        try:
            response = requests.get(
                f"{environment.host}/api/models",
                headers={"Authorization": f"Bearer {auth_token}"}
            )
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [m["name"] for m in models if m.get("is_active")]
                print(f"✓ Found {len(model_names)} active models")
            else:
                print(f"✗ Failed to fetch models: {response.status_code}")
        except Exception as e:
            print(f"✗ Failed to fetch models: {e}")


class InferenceUser(HttpUser):
    """
    Simulates a user making inference requests to deployed models.
    Tests the primary use case: model inference at scale.
    """
    wait_time = between(0.1, 0.5)  # Wait 0.1-0.5 seconds between requests
    
    def on_start(self):
        """Called when a simulated user starts."""
        self.auth_headers = {}
        if auth_token:
            self.auth_headers = {"Authorization": f"Bearer {auth_token}"}
    
    @task(10)
    def predict_single(self):
        """
        Test single prediction requests.
        This is the most common operation (weight: 10).
        """
        if not model_names:
            return
        
        model_name = random.choice(model_names)
        inference_data = random.choice(list(SAMPLE_INFERENCE_DATA.values()))
        
        with self.client.post(
            f"/api/v1/models/{model_name}/predict",
            json=inference_data,
            headers=self.auth_headers,
            catch_response=True,
            name="/api/v1/models/[model]/predict"
        ) as response:
            if response.status_code == 200:
                response.success()
            elif response.status_code == 404:
                # Model might not exist, mark as failure but don't crash
                response.failure(f"Model {model_name} not found")
            else:
                response.failure(f"Got status code {response.status_code}")
    
    @task(3)
    def predict_batch(self):
        """
        Test batch prediction requests.
        Less common than single predictions (weight: 3).
        """
        if not model_names:
            return
        
        model_name = random.choice(model_names)
        
        # Create batch of 10-50 samples
        batch_size = random.randint(10, 50)
        sample_data = random.choice(list(SAMPLE_INFERENCE_DATA.values()))
        batch_data = {
            "inputs": [sample_data["inputs"] for _ in range(batch_size)]
        }
        
        with self.client.post(
            f"/api/v1/models/{model_name}/predict/batch",
            json=batch_data,
            headers=self.auth_headers,
            catch_response=True,
            name="/api/v1/models/[model]/predict/batch"
        ) as response:
            if response.status_code == 200:
                response.success()
            elif response.status_code == 404:
                response.failure(f"Model {model_name} not found")
            else:
                response.failure(f"Got status code {response.status_code}")
    
    @task(1)
    def get_model_list(self):
        """
        Test model listing endpoint.
        Occasional operation (weight: 1).
        """
        with self.client.get(
            "/api/models",
            headers=self.auth_headers,
            catch_response=True,
            name="/api/models"
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Got status code {response.status_code}")
    
    @task(1)
    def get_model_metrics(self):
        """
        Test metrics endpoint.
        Occasional operation (weight: 1).
        """
        if not model_names:
            return
        
        # Get a random model ID (simplified - in real scenario we'd track IDs)
        with self.client.get(
            "/api/metrics/system",
            headers=self.auth_headers,
            catch_response=True,
            name="/api/metrics/system"
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Got status code {response.status_code}")


class ModelManagementUser(HttpUser):
    """
    Simulates users performing model management operations.
    Tests concurrent model deployments and version management.
    """
    wait_time = between(2, 5)  # Longer wait time for management operations
    
    def on_start(self):
        """Called when a simulated user starts."""
        self.auth_headers = {}
        if auth_token:
            self.auth_headers = {"Authorization": f"Bearer {auth_token}"}
    
    @task(5)
    def list_models(self):
        """List all models with pagination."""
        params = {
            "skip": random.randint(0, 20),
            "limit": random.randint(10, 50)
        }
        
        with self.client.get(
            "/api/models",
            params=params,
            headers=self.auth_headers,
            catch_response=True,
            name="/api/models?skip=[n]&limit=[n]"
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Got status code {response.status_code}")
    
    @task(3)
    def search_models(self):
        """Search models by name or framework."""
        search_terms = ["classifier", "regression", "pytorch", "tensorflow"]
        params = {"search": random.choice(search_terms)}
        
        with self.client.get(
            "/api/models",
            params=params,
            headers=self.auth_headers,
            catch_response=True,
            name="/api/models?search=[term]"
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Got status code {response.status_code}")
    
    @task(2)
    def get_logs(self):
        """Query API logs."""
        params = {
            "skip": 0,
            "limit": 50
        }
        
        with self.client.get(
            "/api/logs",
            params=params,
            headers=self.auth_headers,
            catch_response=True,
            name="/api/logs"
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Got status code {response.status_code}")


class LatencyMeasurementUser(HttpUser):
    """
    Specialized user for measuring p95 latency across different model sizes.
    Tracks detailed timing information for analysis.
    """
    wait_time = between(0.5, 1)
    
    # Track latencies for different model sizes
    latencies = {
        "small": [],   # < 100MB
        "medium": [],  # 100-500MB
        "large": []    # > 500MB
    }
    
    def on_start(self):
        """Called when a simulated user starts."""
        self.auth_headers = {}
        if auth_token:
            self.auth_headers = {"Authorization": f"Bearer {auth_token}"}
    
    @task
    def measure_inference_latency(self):
        """
        Measure inference latency and categorize by model size.
        """
        if not model_names:
            return
        
        model_name = random.choice(model_names)
        inference_data = random.choice(list(SAMPLE_INFERENCE_DATA.values()))
        
        start_time = time.time()
        
        with self.client.post(
            f"/api/v1/models/{model_name}/predict",
            json=inference_data,
            headers=self.auth_headers,
            catch_response=True,
            name="/api/v1/models/[model]/predict [latency]"
        ) as response:
            latency_ms = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                response.success()
                
                # Categorize by model size (simplified - would need actual size info)
                # For now, categorize by latency as a proxy
                if latency_ms < 100:
                    category = "small"
                elif latency_ms < 500:
                    category = "medium"
                else:
                    category = "large"
                
                self.latencies[category].append(latency_ms)
            else:
                response.failure(f"Got status code {response.status_code}")


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """
    Print summary statistics at the end of the test.
    """
    if isinstance(environment.runner, WorkerRunner):
        return
    
    print("\n" + "="*60)
    print("LOAD TEST SUMMARY")
    print("="*60)
    
    stats = environment.stats
    
    # Overall statistics
    print(f"\nTotal requests: {stats.total.num_requests}")
    print(f"Total failures: {stats.total.num_failures}")
    print(f"Failure rate: {stats.total.fail_ratio * 100:.2f}%")
    print(f"Average response time: {stats.total.avg_response_time:.2f}ms")
    print(f"Median response time: {stats.total.median_response_time:.2f}ms")
    print(f"95th percentile: {stats.total.get_response_time_percentile(0.95):.2f}ms")
    print(f"99th percentile: {stats.total.get_response_time_percentile(0.99):.2f}ms")
    print(f"Requests per second: {stats.total.total_rps:.2f}")
    
    # Check if we met the 50 req/s target
    print("\n" + "-"*60)
    if stats.total.total_rps >= 50:
        print(f"✓ PASSED: Throughput target met ({stats.total.total_rps:.2f} req/s >= 50 req/s)")
    else:
        print(f"✗ FAILED: Throughput target not met ({stats.total.total_rps:.2f} req/s < 50 req/s)")
    
    # Check p95 latency for models under 500MB (using 5000ms as threshold)
    p95_latency = stats.total.get_response_time_percentile(0.95)
    if p95_latency <= 5000:
        print(f"✓ PASSED: p95 latency within target ({p95_latency:.2f}ms <= 5000ms)")
    else:
        print(f"✗ FAILED: p95 latency exceeds target ({p95_latency:.2f}ms > 5000ms)")
    
    print("-"*60)
    
    # Per-endpoint statistics
    print("\nPer-Endpoint Statistics:")
    print("-"*60)
    for name, entry in stats.entries.items():
        if entry.num_requests > 0:
            print(f"\n{name}:")
            print(f"  Requests: {entry.num_requests}")
            print(f"  Failures: {entry.num_failures} ({entry.fail_ratio * 100:.2f}%)")
            print(f"  Avg: {entry.avg_response_time:.2f}ms")
            print(f"  p95: {entry.get_response_time_percentile(0.95):.2f}ms")
            print(f"  RPS: {entry.total_rps:.2f}")
    
    print("\n" + "="*60)
