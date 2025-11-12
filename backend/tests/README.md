# Load Testing Guide

This directory contains performance and load tests for the AI Model Serving System.

## Prerequisites

1. Install Locust:
```bash
pip install locust==2.20.0
```

2. Ensure the system is running:
```bash
# Start all services
docker-compose up -d

# Or run backend directly
cd backend
uvicorn app.main:app --reload
```

3. Create test data (at least one deployed model):
```bash
# Create admin user if not exists
python backend/create_admin.py

# Upload a test model through the API or UI
```

## Running Load Tests

### Basic Load Test

Run a basic load test with 10 concurrent users:

```bash
cd backend
locust -f tests/locustfile.py --host=http://localhost:8000 --users 10 --spawn-rate 2 --run-time 60s
```

### Throughput Test (50 req/s target)

Test if the system can handle 50 requests per second:

```bash
locust -f tests/locustfile.py --host=http://localhost:8000 --users 50 --spawn-rate 10 --run-time 120s --headless
```

### Concurrent Model Deployment Test

Test multiple users performing model management operations:

```bash
locust -f tests/locustfile.py --host=http://localhost:8000 --users 20 --spawn-rate 5 --run-time 180s --headless ModelManagementUser
```

### Latency Measurement Test

Measure p95 latency for different model sizes:

```bash
locust -f tests/locustfile.py --host=http://localhost:8000 --users 30 --spawn-rate 5 --run-time 300s --headless LatencyMeasurementUser
```

### Web UI Mode

Run Locust with the web interface for interactive testing:

```bash
locust -f tests/locustfile.py --host=http://localhost:8000
```

Then open http://localhost:8089 in your browser.

## Test Scenarios

### 1. InferenceUser
Simulates users making inference requests to deployed models.

**Tasks:**
- `predict_single` (weight: 10) - Single prediction requests
- `predict_batch` (weight: 3) - Batch prediction requests (10-50 samples)
- `get_model_list` (weight: 1) - List available models
- `get_model_metrics` (weight: 1) - Fetch system metrics

**Wait time:** 0.1-0.5 seconds between requests

### 2. ModelManagementUser
Simulates users performing model management operations.

**Tasks:**
- `list_models` (weight: 5) - List models with pagination
- `search_models` (weight: 3) - Search models by name/framework
- `get_logs` (weight: 2) - Query API logs

**Wait time:** 2-5 seconds between requests

### 3. LatencyMeasurementUser
Specialized user for measuring detailed latency metrics.

**Tasks:**
- `measure_inference_latency` - Tracks latency by model size category

**Wait time:** 0.5-1 second between requests

## Performance Targets

Based on Requirement 2.5, the system should meet these targets:

- **Throughput:** Minimum 50 requests/second per model instance
- **Latency (p95):** < 5 seconds for models under 500MB
- **Concurrent Deployments:** Support multiple simultaneous model deployments

## Interpreting Results

### Key Metrics

1. **Total RPS (Requests Per Second)**
   - Target: ≥ 50 req/s
   - Indicates overall system throughput

2. **p95 Latency**
   - Target: ≤ 5000ms for models < 500MB
   - 95% of requests should complete within this time

3. **Failure Rate**
   - Target: < 1%
   - Percentage of failed requests

4. **Average Response Time**
   - Lower is better
   - Indicates typical user experience

### Example Output

```
LOAD TEST SUMMARY
============================================================

Total requests: 5432
Total failures: 12
Failure rate: 0.22%
Average response time: 234.56ms
Median response time: 189.23ms
95th percentile: 567.89ms
99th percentile: 1234.56ms
Requests per second: 54.32

------------------------------------------------------------
✓ PASSED: Throughput target met (54.32 req/s >= 50 req/s)
✓ PASSED: p95 latency within target (567.89ms <= 5000ms)
------------------------------------------------------------
```

## Troubleshooting

### Authentication Failures

If you see authentication errors:
1. Ensure the admin user exists: `python backend/create_admin.py`
2. Check credentials in `locustfile.py` (default: admin/admin123)

### No Models Found

If tests skip because no models are available:
1. Upload at least one model through the UI or API
2. Ensure the model is activated

### Connection Errors

If Locust can't connect to the backend:
1. Verify the backend is running: `curl http://localhost:8000/docs`
2. Check the `--host` parameter matches your backend URL

### High Failure Rate

If you see many failures:
1. Check backend logs for errors
2. Reduce the number of users or spawn rate
3. Ensure database and Redis are running
4. Check if models are properly deployed

## Advanced Usage

### Distributed Load Testing

Run Locust in distributed mode for higher load:

```bash
# Start master
locust -f tests/locustfile.py --master --host=http://localhost:8000

# Start workers (in separate terminals)
locust -f tests/locustfile.py --worker --master-host=localhost
locust -f tests/locustfile.py --worker --master-host=localhost
```

### Custom Test Duration

```bash
# Run for 10 minutes
locust -f tests/locustfile.py --host=http://localhost:8000 --users 100 --spawn-rate 10 --run-time 10m --headless

# Run for 1 hour
locust -f tests/locustfile.py --host=http://localhost:8000 --users 100 --spawn-rate 10 --run-time 1h --headless
```

### Export Results

```bash
# Export to CSV
locust -f tests/locustfile.py --host=http://localhost:8000 --users 50 --spawn-rate 10 --run-time 120s --headless --csv=results

# This creates:
# - results_stats.csv
# - results_stats_history.csv
# - results_failures.csv
```

## CI/CD Integration

Example GitHub Actions workflow:

```yaml
- name: Run Load Tests
  run: |
    cd backend
    locust -f tests/locustfile.py \
      --host=http://localhost:8000 \
      --users 50 \
      --spawn-rate 10 \
      --run-time 60s \
      --headless \
      --csv=load_test_results \
      --exit-code-on-error 1
```

The `--exit-code-on-error 1` flag makes Locust exit with code 1 if any requests fail, which will fail the CI/CD pipeline.
