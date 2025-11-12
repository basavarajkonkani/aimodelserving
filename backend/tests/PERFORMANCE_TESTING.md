# Performance Testing Documentation

This document describes the performance and load testing strategy for the AI Model Serving System, including test scenarios, targets, and analysis guidelines.

## Overview

The performance tests validate that the system meets the requirements specified in the design document:

- **Requirement 2.5**: Minimum throughput of 50 requests/second per model instance
- **Requirement 2.2**: p95 latency < 5 seconds for models under 500MB
- **Concurrent deployments**: Support multiple simultaneous model deployments

## Test Tools

We provide two load testing tools:

### 1. Locust (Python-based)
- **Best for**: Python developers, integration with existing Python test infrastructure
- **Pros**: Easy to write custom logic, good for complex scenarios
- **File**: `tests/locustfile.py`

### 2. K6 (JavaScript-based)
- **Best for**: High-performance testing, CI/CD integration
- **Pros**: Better performance, built-in metrics, cloud integration
- **File**: `tests/k6_load_test.js`

## Test Scenarios

### 1. Throughput Test
**Objective**: Verify the system can handle 50 requests/second

**Configuration**:
- Users: 50 concurrent
- Duration: 120 seconds
- Target: ≥50 req/s

**Locust**:
```bash
locust -f tests/locustfile.py --host=http://localhost:8000 \
  --users 50 --spawn-rate 10 --run-time 120s --headless
```

**K6**:
```bash
k6 run --scenarios throughput_test tests/k6_load_test.js
```

**Success Criteria**:
- Total RPS ≥ 50
- Error rate < 1%
- p95 latency < 5000ms

### 2. Latency Measurement Test
**Objective**: Measure p95 latency for different model sizes

**Configuration**:
- Users: 30 concurrent
- Duration: 300 seconds
- Ramp-up: Gradual increase

**Locust**:
```bash
locust -f tests/locustfile.py --host=http://localhost:8000 \
  --users 30 --spawn-rate 5 --run-time 300s --headless \
  LatencyMeasurementUser
```

**K6**:
```bash
k6 run --scenarios latency_test tests/k6_load_test.js
```

**Success Criteria**:
- p95 latency < 5000ms for models < 500MB
- p99 latency < 10000ms
- No timeouts

### 3. Concurrent Model Management Test
**Objective**: Test concurrent model deployments and management operations

**Configuration**:
- Users: 20 concurrent
- Duration: 180 seconds
- Operations: List, search, metrics, logs

**Locust**:
```bash
locust -f tests/locustfile.py --host=http://localhost:8000 \
  --users 20 --spawn-rate 5 --run-time 180s --headless \
  ModelManagementUser
```

**K6**:
```bash
k6 run --scenarios concurrent_management tests/k6_load_test.js
```

**Success Criteria**:
- All operations complete successfully
- No database deadlocks
- Consistent response times

### 4. Stress Test
**Objective**: Find system breaking point

**Configuration**:
- Users: 100 concurrent
- Duration: 300 seconds
- Aggressive load

**Locust**:
```bash
./tests/run_load_tests.sh stress
```

**Success Criteria**:
- Identify maximum capacity
- Graceful degradation
- No crashes or data corruption

## Running Tests

### Quick Start

1. **Start the system**:
```bash
docker-compose up -d
```

2. **Create test data**:
```bash
python backend/create_admin.py
# Upload at least one model through the UI
```

3. **Run smoke test**:
```bash
cd backend
./tests/run_load_tests.sh smoke
```

### Using the Test Runner Script

The `run_load_tests.sh` script provides convenient commands:

```bash
# Quick smoke test
./tests/run_load_tests.sh smoke

# Throughput test
./tests/run_load_tests.sh throughput

# Latency test
./tests/run_load_tests.sh latency

# Concurrent operations test
./tests/run_load_tests.sh concurrent

# Stress test
./tests/run_load_tests.sh stress

# Run all tests
./tests/run_load_tests.sh all
```

### Custom Test Runs

**Locust with custom parameters**:
```bash
locust -f tests/locustfile.py \
  --host=http://localhost:8000 \
  --users 100 \
  --spawn-rate 10 \
  --run-time 600s \
  --headless \
  --csv=results/custom_test \
  --html=results/custom_test.html
```

**K6 with custom parameters**:
```bash
k6 run \
  --vus 100 \
  --duration 600s \
  --out json=results/custom_test.json \
  tests/k6_load_test.js
```

## Analyzing Results

### Locust Results

Locust generates three types of output:

1. **Console Output**: Real-time statistics
2. **CSV Files**: Detailed metrics for analysis
3. **HTML Report**: Visual dashboard

**Key metrics to check**:
```
Total requests: 5432
Total failures: 12
Failure rate: 0.22%
Average response time: 234.56ms
Median response time: 189.23ms
95th percentile: 567.89ms
99th percentile: 1234.56ms
Requests per second: 54.32
```

**Interpreting results**:
- ✓ RPS ≥ 50: System meets throughput target
- ✓ p95 ≤ 5000ms: Latency target met
- ✓ Failure rate < 1%: Acceptable error rate

### K6 Results

K6 provides built-in metrics and thresholds:

```
✓ http_req_duration..............: avg=234.56ms p(95)=567.89ms
✓ http_reqs......................: 5432 (54.32/s)
✓ errors.........................: 0.22%
✓ http_req_failed................: 0.22%
```

**Threshold checks**:
- ✓ All green: System meets all targets
- ✗ Any red: Investigation needed

### Performance Bottlenecks

Common bottlenecks and solutions:

1. **High latency**:
   - Check model loading time
   - Verify BentoML service health
   - Review database query performance
   - Check network latency

2. **Low throughput**:
   - Scale BentoML services horizontally
   - Increase database connection pool
   - Add Redis caching
   - Use load balancer

3. **High error rate**:
   - Check backend logs
   - Verify database connections
   - Check Redis availability
   - Review rate limiting settings

4. **Memory issues**:
   - Monitor container memory usage
   - Adjust model loading strategy
   - Implement model unloading for inactive models

## CI/CD Integration

### GitHub Actions Example

```yaml
name: Performance Tests

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  performance-test:
    runs-on: ubuntu-latest
    
    steps:
      - uses: actions/checkout@v2
      
      - name: Start services
        run: docker-compose up -d
      
      - name: Wait for services
        run: |
          timeout 60 bash -c 'until curl -f http://localhost:8000/docs; do sleep 2; done'
      
      - name: Install Locust
        run: pip install locust==2.20.0
      
      - name: Run smoke test
        run: |
          cd backend
          locust -f tests/locustfile.py \
            --host=http://localhost:8000 \
            --users 10 \
            --spawn-rate 2 \
            --run-time 30s \
            --headless \
            --exit-code-on-error 1
      
      - name: Run throughput test
        run: |
          cd backend
          locust -f tests/locustfile.py \
            --host=http://localhost:8000 \
            --users 50 \
            --spawn-rate 10 \
            --run-time 60s \
            --headless \
            --csv=results/throughput \
            --exit-code-on-error 1
      
      - name: Upload results
        uses: actions/upload-artifact@v2
        with:
          name: performance-results
          path: backend/results/
```

### GitLab CI Example

```yaml
performance-test:
  stage: test
  image: python:3.9
  services:
    - postgres:15
    - redis:7
  script:
    - pip install -r backend/requirements.txt
    - cd backend
    - locust -f tests/locustfile.py --host=http://localhost:8000 --users 50 --spawn-rate 10 --run-time 60s --headless --csv=results/perf
  artifacts:
    paths:
      - backend/results/
    expire_in: 1 week
```

## Monitoring During Tests

### System Metrics to Monitor

1. **CPU Usage**:
```bash
docker stats
```

2. **Memory Usage**:
```bash
docker stats --format "table {{.Name}}\t{{.MemUsage}}"
```

3. **Database Connections**:
```sql
SELECT count(*) FROM pg_stat_activity;
```

4. **Redis Memory**:
```bash
docker exec -it redis redis-cli INFO memory
```

5. **Application Logs**:
```bash
docker-compose logs -f backend
```

### Prometheus Queries

If Prometheus is running:

```promql
# Request rate
rate(http_requests_total[1m])

# Latency p95
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))

# Error rate
rate(http_requests_total{status=~"5.."}[1m])
```

## Best Practices

1. **Baseline Testing**:
   - Run tests on a clean system
   - Document baseline performance
   - Compare future tests against baseline

2. **Consistent Environment**:
   - Use same hardware/cloud instance
   - Same data volume
   - Same configuration

3. **Gradual Load Increase**:
   - Start with smoke test
   - Gradually increase load
   - Monitor for degradation

4. **Test Isolation**:
   - Run one test at a time
   - Clean up between tests
   - Reset database if needed

5. **Result Documentation**:
   - Save all test results
   - Document test conditions
   - Track trends over time

## Troubleshooting

### Common Issues

**Issue**: "Connection refused"
- **Solution**: Ensure backend is running: `curl http://localhost:8000/docs`

**Issue**: "Authentication failed"
- **Solution**: Create admin user: `python backend/create_admin.py`

**Issue**: "No models found"
- **Solution**: Upload at least one model through the UI

**Issue**: "High error rate"
- **Solution**: Check backend logs: `docker-compose logs backend`

**Issue**: "Locust not found"
- **Solution**: Install Locust: `pip install locust==2.20.0`

**Issue**: "K6 not found"
- **Solution**: Install K6: `brew install k6` (macOS)

## Performance Tuning Tips

1. **Database Optimization**:
   - Add indexes on frequently queried columns
   - Use connection pooling
   - Enable query caching

2. **BentoML Optimization**:
   - Adjust worker count based on CPU cores
   - Enable model batching
   - Use GPU if available

3. **Redis Optimization**:
   - Increase max memory
   - Configure eviction policy
   - Use Redis cluster for scale

4. **Application Optimization**:
   - Enable async endpoints
   - Implement response caching
   - Use CDN for static assets

## References

- [Locust Documentation](https://docs.locust.io/)
- [K6 Documentation](https://k6.io/docs/)
- [BentoML Performance Guide](https://docs.bentoml.org/en/latest/guides/performance.html)
- [FastAPI Performance](https://fastapi.tiangolo.com/deployment/concepts/)
