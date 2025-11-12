# GPU Acceleration Guide

This guide explains how to enable and configure GPU acceleration for BentoML model serving.

## Overview

GPU acceleration significantly improves inference performance for deep learning models, especially for:
- Large neural networks (transformers, CNNs)
- Batch inference workloads
- Real-time inference with low latency requirements

## Prerequisites

### Kubernetes Cluster Requirements

1. **GPU Nodes**: Kubernetes cluster with GPU-enabled nodes
   - NVIDIA GPUs (Tesla T4, V100, A100, etc.)
   - GPU drivers installed on nodes
   - NVIDIA Container Toolkit installed

2. **NVIDIA Device Plugin**: Deploy NVIDIA device plugin for Kubernetes
   ```bash
   kubectl create -f https://raw.githubusercontent.com/NVIDIA/k8s-device-plugin/v0.14.0/nvidia-device-plugin.yml
   ```

3. **Verify GPU Availability**:
   ```bash
   kubectl get nodes -o json | jq '.items[].status.capacity."nvidia.com/gpu"'
   ```

### Model Requirements

- Model framework supports GPU (TensorFlow, PyTorch)
- Model is compatible with CUDA 11.8
- Model size fits in GPU memory

## Configuration

### Enable GPU in Helm Values

Update `values.yaml`:

```yaml
bentoml:
  gpu:
    enabled: true
    nodeSelector:
      accelerator: nvidia-tesla-t4  # Adjust based on your GPU type
    tolerations:
      - key: nvidia.com/gpu
        operator: Exists
        effect: NoSchedule
  resources:
    requests:
      cpu: 2000m
      memory: 8Gi
    limits:
      cpu: 4000m
      memory: 16Gi
      nvidia.com/gpu: 1  # Request 1 GPU
```

### Deploy with GPU Support

```bash
helm upgrade ml-platform . \
  --set bentoml.gpu.enabled=true \
  --set bentoml.gpu.nodeSelector.accelerator=nvidia-tesla-t4
```

## BentoML Configuration

### Bentofile with CUDA Support

The system automatically generates bentofiles with CUDA support when GPU is enabled:

```yaml
service: "service:svc"
labels:
  model: "my-model"
  version: "1.0.0"
  framework: "pytorch"
python:
  packages:
  - torch>=2.0.0
  - numpy>=1.23.0
docker:
  distro: debian
  python_version: "3.9"
  cuda_version: "11.8"
  env:
    BENTOML_NUM_WORKERS: "4"
    OMP_NUM_THREADS: "2"
    CUDA_VISIBLE_DEVICES: "0"
```

### PyTorch GPU Utilization

The generated PyTorch service automatically detects and uses GPU:

```python
def __init__(self):
    self.model = bentoml.pytorch.get("model_name:version").load_model()
    self.model.eval()
    self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    self.model.to(self.device)
    logger.info(f"Model loaded on {self.device}")
```

### TensorFlow GPU Utilization

TensorFlow automatically uses GPU when available:

```python
def __init__(self):
    # TensorFlow automatically detects and uses GPU
    self.model = bentoml.tensorflow.get("model_name:version").load_model()
    
    # Verify GPU is available
    import tensorflow as tf
    gpus = tf.config.list_physical_devices('GPU')
    logger.info(f"Available GPUs: {len(gpus)}")
```

## Monitoring GPU Utilization

### Using nvidia-smi

Access the pod and run nvidia-smi:

```bash
# Get pod name
POD_NAME=$(kubectl get pods -l app.kubernetes.io/component=bentoml -o jsonpath='{.items[0].metadata.name}')

# Execute nvidia-smi in pod
kubectl exec -it $POD_NAME -- nvidia-smi

# Watch GPU utilization in real-time
kubectl exec -it $POD_NAME -- watch -n 1 nvidia-smi
```

Expected output:
```
+-----------------------------------------------------------------------------+
| NVIDIA-SMI 525.60.13    Driver Version: 525.60.13    CUDA Version: 11.8     |
|-------------------------------+----------------------+----------------------+
| GPU  Name        Persistence-M| Bus-Id        Disp.A | Volatile Uncorr. ECC |
| Fan  Temp  Perf  Pwr:Usage/Cap|         Memory-Usage | GPU-Util  Compute M. |
|===============================+======================+======================|
|   0  Tesla T4            On   | 00000000:00:1E.0 Off |                    0 |
| N/A   45C    P0    28W /  70W |   2048MiB / 15360MiB |     85%      Default |
+-------------------------------+----------------------+----------------------+
```

### Prometheus Metrics

Deploy NVIDIA DCGM Exporter for GPU metrics:

```bash
helm repo add gpu-helm-charts https://nvidia.github.io/dcgm-exporter/helm-charts
helm install dcgm-exporter gpu-helm-charts/dcgm-exporter
```

Query GPU metrics in Prometheus:

```promql
# GPU utilization
DCGM_FI_DEV_GPU_UTIL{pod=~".*bentoml.*"}

# GPU memory usage
DCGM_FI_DEV_FB_USED{pod=~".*bentoml.*"}

# GPU temperature
DCGM_FI_DEV_GPU_TEMP{pod=~".*bentoml.*"}

# GPU power usage
DCGM_FI_DEV_POWER_USAGE{pod=~".*bentoml.*"}
```

### Grafana Dashboard

Create a GPU monitoring dashboard with panels:

1. **GPU Utilization** (%)
   ```promql
   DCGM_FI_DEV_GPU_UTIL{pod=~".*bentoml.*"}
   ```

2. **GPU Memory Usage** (MB)
   ```promql
   DCGM_FI_DEV_FB_USED{pod=~".*bentoml.*"} / 1024 / 1024
   ```

3. **GPU Temperature** (°C)
   ```promql
   DCGM_FI_DEV_GPU_TEMP{pod=~".*bentoml.*"}
   ```

4. **Inference Throughput** (requests/sec)
   ```promql
   rate(http_requests_total{pod=~".*bentoml.*"}[5m])
   ```

## Performance Testing

### Test GPU Inference

```python
import requests
import time
import numpy as np

# Prepare test data
test_data = {
    "inputs": np.random.randn(1, 224, 224, 3).tolist()
}

# Warm up
for _ in range(10):
    requests.post("http://api.mlplatform.com/api/v1/models/my-model/predict", json=test_data)

# Measure latency
latencies = []
for _ in range(100):
    start = time.time()
    response = requests.post("http://api.mlplatform.com/api/v1/models/my-model/predict", json=test_data)
    latency = (time.time() - start) * 1000
    latencies.append(latency)

print(f"Average latency: {np.mean(latencies):.2f}ms")
print(f"P95 latency: {np.percentile(latencies, 95):.2f}ms")
print(f"P99 latency: {np.percentile(latencies, 99):.2f}ms")
```

### Load Testing with GPU

```bash
# Run k6 load test
k6 run --vus 50 --duration 5m backend/tests/k6_load_test.js

# Monitor GPU utilization during test
kubectl exec -it $POD_NAME -- watch -n 1 nvidia-smi
```

## Optimization Tips

### 1. Batch Size Tuning

Adjust batch size for optimal GPU utilization:

```python
@bentoml.batch(
    max_batch_size=64,  # Increase for better GPU utilization
    max_latency_ms=100
)
def predict(self, inputs: List[dict]) -> List[dict]:
    # Batch inference on GPU
    pass
```

### 2. Mixed Precision Training

Use FP16 for faster inference:

```python
# PyTorch
self.model.half()  # Convert to FP16

# TensorFlow
policy = tf.keras.mixed_precision.Policy('mixed_float16')
tf.keras.mixed_precision.set_global_policy(policy)
```

### 3. CUDA Streams

For advanced users, use CUDA streams for concurrent operations:

```python
import torch

stream = torch.cuda.Stream()
with torch.cuda.stream(stream):
    output = self.model(input_tensor)
```

### 4. Model Optimization

- Use TorchScript for PyTorch models
- Use TensorRT for optimized inference
- Quantize models to INT8 when possible

## Troubleshooting

### GPU Not Detected

1. Check NVIDIA device plugin:
   ```bash
   kubectl get pods -n kube-system | grep nvidia
   ```

2. Verify GPU resources:
   ```bash
   kubectl describe node <node-name> | grep nvidia.com/gpu
   ```

3. Check pod events:
   ```bash
   kubectl describe pod $POD_NAME
   ```

### Out of Memory Errors

1. Reduce batch size:
   ```python
   @bentoml.batch(max_batch_size=16)  # Reduce from 32
   ```

2. Clear GPU cache:
   ```python
   import torch
   torch.cuda.empty_cache()
   ```

3. Increase GPU memory limit:
   ```yaml
   resources:
     limits:
       nvidia.com/gpu: 2  # Use 2 GPUs
   ```

### Low GPU Utilization

1. Increase batch size
2. Reduce CPU preprocessing overhead
3. Use asynchronous inference
4. Profile with NVIDIA Nsight Systems:
   ```bash
   nsys profile -o profile.qdrep python service.py
   ```

### CUDA Version Mismatch

Ensure CUDA version matches:
- Node GPU driver supports CUDA 11.8
- Docker image has CUDA 11.8
- PyTorch/TensorFlow compiled with CUDA 11.8

```bash
# Check CUDA version in pod
kubectl exec -it $POD_NAME -- nvcc --version
```

## Multi-GPU Support

### Data Parallel Inference

For models that benefit from multiple GPUs:

```python
import torch.nn as nn

class MultiGPUService:
    def __init__(self):
        self.model = bentoml.pytorch.get("model:version").load_model()
        if torch.cuda.device_count() > 1:
            self.model = nn.DataParallel(self.model)
        self.model.to('cuda')
```

### GPU Affinity

Assign specific GPUs to pods:

```yaml
env:
  - name: CUDA_VISIBLE_DEVICES
    value: "0,1"  # Use GPUs 0 and 1
```

## Cost Optimization

### GPU Node Autoscaling

Configure cluster autoscaler for GPU nodes:

```yaml
nodeSelector:
  cloud.google.com/gke-accelerator: nvidia-tesla-t4

tolerations:
  - key: nvidia.com/gpu
    operator: Exists
    effect: NoSchedule
```

### Spot/Preemptible Instances

Use spot instances for cost savings:

```yaml
nodeSelector:
  cloud.google.com/gke-preemptible: "true"
  cloud.google.com/gke-accelerator: nvidia-tesla-t4
```

### GPU Sharing

For smaller models, consider GPU sharing:
- NVIDIA MPS (Multi-Process Service)
- Time-slicing GPU sharing

## Best Practices

1. **Profile First**: Measure CPU vs GPU performance before enabling
2. **Monitor Utilization**: Ensure GPU utilization > 70%
3. **Batch Requests**: Use batching for better GPU utilization
4. **Warm Up**: Always warm up models during initialization
5. **Error Handling**: Gracefully handle GPU OOM errors
6. **Cost Awareness**: Monitor GPU costs and optimize usage

## References

- [NVIDIA GPU Operator](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/getting-started.html)
- [Kubernetes GPU Support](https://kubernetes.io/docs/tasks/manage-gpus/scheduling-gpus/)
- [BentoML GPU Guide](https://docs.bentoml.org/en/latest/guides/gpu.html)
- [PyTorch CUDA Best Practices](https://pytorch.org/docs/stable/notes/cuda.html)
