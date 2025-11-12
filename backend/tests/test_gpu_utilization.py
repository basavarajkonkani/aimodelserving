"""
Test script for GPU utilization during inference.
This script helps verify that models are properly using GPU acceleration.
"""
import subprocess
import time
import requests
import json
from typing import Dict, List
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GPUUtilizationTester:
    """Test GPU utilization during model inference."""
    
    def __init__(self, model_endpoint: str, pod_name: str):
        """
        Initialize GPU utilization tester.
        
        Args:
            model_endpoint: URL of the model inference endpoint
            pod_name: Name of the Kubernetes pod running BentoML
        """
        self.model_endpoint = model_endpoint
        self.pod_name = pod_name
        self.gpu_metrics = []
    
    def get_gpu_utilization(self) -> Dict:
        """
        Get current GPU utilization from nvidia-smi.
        
        Returns:
            Dictionary with GPU metrics
        """
        try:
            cmd = [
                "kubectl", "exec", self.pod_name, "--",
                "nvidia-smi", "--query-gpu=utilization.gpu,utilization.memory,memory.used,memory.total,temperature.gpu",
                "--format=csv,noheader,nounits"
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            output = result.stdout.strip()
            
            if output:
                parts = output.split(',')
                return {
                    "gpu_util": float(parts[0]),
                    "memory_util": float(parts[1]),
                    "memory_used_mb": float(parts[2]),
                    "memory_total_mb": float(parts[3]),
                    "temperature_c": float(parts[4]),
                    "timestamp": time.time()
                }
        except Exception as e:
            logger.error(f"Failed to get GPU utilization: {e}")
            return {}
    
    def send_inference_request(self, input_data: Dict) -> float:
        """
        Send inference request and measure latency.
        
        Args:
            input_data: Input data for inference
            
        Returns:
            Latency in milliseconds
        """
        start_time = time.time()
        try:
            response = requests.post(
                self.model_endpoint,
                json=input_data,
                timeout=10
            )
            response.raise_for_status()
            latency_ms = (time.time() - start_time) * 1000
            return latency_ms
        except Exception as e:
            logger.error(f"Inference request failed: {e}")
            return -1
    
    def run_load_test(
        self,
        input_data: Dict,
        num_requests: int = 100,
        concurrent_requests: int = 10
    ) -> Dict:
        """
        Run load test while monitoring GPU utilization.
        
        Args:
            input_data: Input data for inference
            num_requests: Total number of requests to send
            concurrent_requests: Number of concurrent requests
            
        Returns:
            Dictionary with test results
        """
        logger.info(f"Starting load test: {num_requests} requests, {concurrent_requests} concurrent")
        
        latencies = []
        gpu_metrics = []
        
        # Warm up
        logger.info("Warming up...")
        for _ in range(10):
            self.send_inference_request(input_data)
        
        # Start monitoring GPU
        logger.info("Starting GPU monitoring...")
        start_time = time.time()
        
        # Send requests
        for i in range(num_requests):
            # Get GPU metrics every 10 requests
            if i % 10 == 0:
                metrics = self.get_gpu_utilization()
                if metrics:
                    gpu_metrics.append(metrics)
                    logger.info(f"GPU Util: {metrics['gpu_util']}%, Memory: {metrics['memory_used_mb']:.0f}MB")
            
            # Send inference request
            latency = self.send_inference_request(input_data)
            if latency > 0:
                latencies.append(latency)
            
            # Simple rate limiting
            if (i + 1) % concurrent_requests == 0:
                time.sleep(0.1)
        
        duration = time.time() - start_time
        
        # Calculate statistics
        if latencies:
            avg_latency = sum(latencies) / len(latencies)
            p95_latency = sorted(latencies)[int(len(latencies) * 0.95)]
            p99_latency = sorted(latencies)[int(len(latencies) * 0.99)]
        else:
            avg_latency = p95_latency = p99_latency = 0
        
        if gpu_metrics:
            avg_gpu_util = sum(m['gpu_util'] for m in gpu_metrics) / len(gpu_metrics)
            max_gpu_util = max(m['gpu_util'] for m in gpu_metrics)
            avg_memory_used = sum(m['memory_used_mb'] for m in gpu_metrics) / len(gpu_metrics)
        else:
            avg_gpu_util = max_gpu_util = avg_memory_used = 0
        
        results = {
            "total_requests": num_requests,
            "successful_requests": len(latencies),
            "duration_seconds": duration,
            "throughput_rps": len(latencies) / duration,
            "latency": {
                "avg_ms": avg_latency,
                "p95_ms": p95_latency,
                "p99_ms": p99_latency
            },
            "gpu": {
                "avg_utilization_pct": avg_gpu_util,
                "max_utilization_pct": max_gpu_util,
                "avg_memory_used_mb": avg_memory_used
            }
        }
        
        return results
    
    def print_results(self, results: Dict):
        """Print test results in a formatted way."""
        print("\n" + "="*60)
        print("GPU UTILIZATION TEST RESULTS")
        print("="*60)
        print(f"\nRequests:")
        print(f"  Total: {results['total_requests']}")
        print(f"  Successful: {results['successful_requests']}")
        print(f"  Duration: {results['duration_seconds']:.2f}s")
        print(f"  Throughput: {results['throughput_rps']:.2f} req/s")
        
        print(f"\nLatency:")
        print(f"  Average: {results['latency']['avg_ms']:.2f}ms")
        print(f"  P95: {results['latency']['p95_ms']:.2f}ms")
        print(f"  P99: {results['latency']['p99_ms']:.2f}ms")
        
        print(f"\nGPU Utilization:")
        print(f"  Average: {results['gpu']['avg_utilization_pct']:.1f}%")
        print(f"  Maximum: {results['gpu']['max_utilization_pct']:.1f}%")
        print(f"  Avg Memory Used: {results['gpu']['avg_memory_used_mb']:.0f}MB")
        
        print("\n" + "="*60)
        
        # Recommendations
        if results['gpu']['avg_utilization_pct'] < 50:
            print("\n⚠️  WARNING: Low GPU utilization detected!")
            print("   Consider:")
            print("   - Increasing batch size")
            print("   - Reducing CPU preprocessing overhead")
            print("   - Using asynchronous inference")
        elif results['gpu']['avg_utilization_pct'] > 90:
            print("\n✅ Excellent GPU utilization!")
        else:
            print("\n✓ Good GPU utilization")


def main():
    """Main function to run GPU utilization test."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Test GPU utilization during inference")
    parser.add_argument("--endpoint", required=True, help="Model inference endpoint URL")
    parser.add_argument("--pod", required=True, help="Kubernetes pod name")
    parser.add_argument("--requests", type=int, default=100, help="Number of requests")
    parser.add_argument("--concurrent", type=int, default=10, help="Concurrent requests")
    parser.add_argument("--input-file", help="JSON file with input data")
    
    args = parser.parse_args()
    
    # Load input data
    if args.input_file:
        with open(args.input_file, 'r') as f:
            input_data = json.load(f)
    else:
        # Default test data
        input_data = {
            "inputs": [[0.1] * 10]  # Adjust based on your model
        }
    
    # Run test
    tester = GPUUtilizationTester(args.endpoint, args.pod)
    results = tester.run_load_test(
        input_data,
        num_requests=args.requests,
        concurrent_requests=args.concurrent
    )
    
    # Print results
    tester.print_results(results)
    
    # Save results to file
    output_file = f"gpu_test_results_{int(time.time())}.json"
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    logger.info(f"Results saved to {output_file}")


if __name__ == "__main__":
    main()
