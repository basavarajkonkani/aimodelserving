# AI Model Serving Platform - Observability Guide

## Table of Contents

1. [Overview](#overview)
2. [Accessing Grafana Dashboards](#accessing-grafana-dashboards)
3. [Querying Logs with Loki](#querying-logs-with-loki)
4. [Distributed Tracing](#distributed-tracing)
5. [Alert Configuration](#alert-configuration)

---

## Overview

The AI Model Serving Platform uses a comprehensive observability stack:

- **Prometheus**: Metrics collection and storage
- **Loki**: Log aggregation and querying
- **Tempo**: Distributed tracing
- **Grafana**: Unified visualization and dashboards
- **Alertmanager**: Alert routing and notification
- **Promtail**: Log collection agent

### Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Application Pods                      │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐             │
│  │ Backend  │  │ BentoML  │  │ Frontend │             │
│  │          │  │          │  │          │             │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘             │
│       │             │             │                     │
│       │ Metrics     │ Logs        │ Traces             │
│       ▼             ▼             ▼                     │
└─────────────────────────────────────────────────────────┘
        │             │             │
        ▼             ▼             ▼
┌──────────────┐ ┌──────────┐ ┌──────────┐
│  Prometheus  │ │   Loki   │ │  Tempo   │
│  (Metrics)   │ │  (Logs)  │ │ (Traces) │
└──────┬───────┘ └────┬─────┘ └────┬─────┘
       │              │            │
       └──────────────┴────────────┘
                      │
                      ▼
              ┌──────────────┐
              │   Grafana    │
              │ (Dashboards) │
              └──────────────┘
```

---

## Accessing Grafana Dashboards

### Local Development Access

**Port Forward to Grafana**:

```bash
# Forward Grafana port
kubectl port-forward -n ml-platform svc/grafana 3000:3000

# Access Grafana
open http://localhost:3000
```

**Default Credentials**:
- Username: `admin`
- Password: Check secret or use default from values.yaml

```bash
# Get Grafana password
kubectl get secret grafana-admin -n ml-platform -o jsonpath='{.data.password}' | base64 -d
```

### Production Access

**Via Ingress**:

```bash
# Get Grafana URL
kubectl get ingress -n ml-platform | grep grafana

# Access via browser
# URL: https://grafana.mlplatform.example.com
```


### Available Dashboards

The platform includes pre-configured dashboards:

#### 1. Service Overview Dashboard

**Purpose**: High-level system health and performance

**Key Panels**:
- Request rate (requests/second)
- Error rate (percentage)
- Latency percentiles (p50, p95, p99)
- Active services and pod count
- CPU and memory utilization

**Access**: Grafana → Dashboards → Service Overview

**Key Metrics**:
```promql
# Request rate
rate(http_requests_total[5m])

# Error rate
rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m])

# P95 latency
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))

# Active pods
count(up{job="backend"} == 1)
```

#### 2. Model Performance Dashboard

**Purpose**: Per-model inference metrics

**Key Panels**:
- Inference latency by model
- Request count per model
- Error rate per model
- Model loading time
- Batch size distribution
- GPU utilization (if applicable)

**Access**: Grafana → Dashboards → Model Performance

**Filtering**: Use dashboard variables to filter by:
- Model name
- Model version
- Time range

**Example Queries**:
```promql
# Inference latency by model
histogram_quantile(0.95, 
  rate(model_inference_duration_seconds_bucket{model_name="text_classifier"}[5m])
)

# Request count per model
sum by (model_name) (rate(model_requests_total[5m]))

# Model loading time
model_loading_duration_seconds{model_name="text_classifier"}
```

#### 3. Infrastructure Dashboard

**Purpose**: Kubernetes cluster and resource metrics

**Key Panels**:
- Node CPU and memory usage
- Pod resource utilization
- Persistent volume usage
- Network I/O
- Container restarts
- Pod scheduling events

**Access**: Grafana → Dashboards → Infrastructure

**Key Metrics**:
```promql
# Node CPU usage
100 - (avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)

# Pod memory usage
sum by (pod) (container_memory_usage_bytes{namespace="ml-platform"})

# Disk usage
(node_filesystem_size_bytes - node_filesystem_free_bytes) / node_filesystem_size_bytes * 100
```

#### 4. Distributed Tracing Dashboard

**Purpose**: Service dependency visualization and trace analysis

**Key Panels**:
- Service dependency graph
- Trace duration distribution
- Error traces
- Slowest operations
- Service call patterns

**Access**: Grafana → Explore → Tempo

**Features**:
- Search traces by trace ID
- Filter by service, operation, duration
- View trace timeline and spans
- Correlate with logs and metrics

### Dashboard Navigation Tips

**Time Range Selection**:
- Use time picker in top-right corner
- Quick ranges: Last 5m, 15m, 1h, 6h, 24h, 7d
- Custom range: Click and drag on graph
- Refresh interval: Auto-refresh every 5s, 10s, 30s, 1m

**Variables and Filters**:
- Use dropdown filters at top of dashboard
- Filter by namespace, service, model, version
- Variables are dashboard-specific

**Annotations**:
- Deployment events shown as vertical lines
- Hover to see deployment details
- Correlate performance changes with deployments

**Sharing Dashboards**:
```bash
# Export dashboard JSON
# Grafana → Dashboard → Share → Export → Save to file

# Import dashboard
# Grafana → Dashboards → Import → Upload JSON file
```

---

## Querying Logs with Loki

### Accessing Loki

**Via Grafana Explore**:

1. Open Grafana
2. Navigate to Explore (compass icon)
3. Select "Loki" as data source
4. Use LogQL to query logs

**Direct Access** (for debugging):

```bash
# Port forward to Loki
kubectl port-forward -n ml-platform svc/loki 3100:3100

# Query logs via API
curl -G -s "http://localhost:3100/loki/api/v1/query_range" \
  --data-urlencode 'query={app="backend"}' \
  --data-urlencode 'limit=100' | jq
```

### LogQL Query Language

#### Basic Queries

**Filter by Label**:
```logql
# All logs from backend
{app="backend"}

# Logs from specific namespace
{namespace="ml-platform"}

# Logs from BentoML service
{app="bentoml", model_name="text_classifier"}

# Multiple labels
{app="backend", namespace="ml-platform", level="error"}
```

**Filter by Content**:
```logql
# Logs containing "error"
{app="backend"} |= "error"

# Logs NOT containing "health"
{app="backend"} != "health"

# Case-insensitive search
{app="backend"} |~ "(?i)error"

# Regular expression
{app="backend"} |~ "error|exception|failed"
```

#### Advanced Queries

**JSON Parsing**:
```logql
# Parse JSON and filter by field
{app="backend"} | json | status_code >= 500

# Extract specific fields
{app="backend"} | json | line_format "{{.timestamp}} {{.level}} {{.message}}"

# Filter by nested JSON field
{app="backend"} | json | user_id != ""
```

**Metrics from Logs**:
```logql
# Count logs per second
rate({app="backend"}[5m])

# Count errors per second
rate({app="backend", level="error"}[5m])

# Average latency from logs
avg_over_time({app="backend"} | json | unwrap latency_ms [5m])

# Quantile latency
quantile_over_time(0.95, {app="backend"} | json | unwrap latency_ms [5m])
```

**Aggregations**:
```logql
# Count by status code
sum by (status_code) (rate({app="backend"} | json [5m]))

# Top 10 endpoints by request count
topk(10, sum by (endpoint) (rate({app="backend"} | json [5m])))

# Error rate by model
sum by (model_name) (rate({app="bentoml", level="error"}[5m]))
```

### Common Log Queries

#### Application Errors

```logql
# All errors in last hour
{namespace="ml-platform", level="error"}

# Errors with stack traces
{app="backend", level="error"} |= "Traceback"

# Database errors
{app="backend"} |~ "(?i)database|connection|postgres"

# Authentication failures
{app="backend"} |= "authentication failed" or |= "invalid token"
```

#### Performance Issues

```logql
# Slow requests (>1 second)
{app="backend"} | json | latency_ms > 1000

# Requests by latency bucket
sum by (le) (
  rate({app="backend"} | json | latency_ms < 100 [5m])
)

# Top slowest endpoints
topk(10, 
  avg_over_time({app="backend"} | json | unwrap latency_ms [5m]) by (endpoint)
)
```

#### Model Inference Logs

```logql
# All inference requests
{app="bentoml"} |= "predict"

# Failed predictions
{app="bentoml", level="error"} |= "inference failed"

# Predictions by model
{app="bentoml"} | json | model_name="text_classifier"

# Slow inference (>500ms)
{app="bentoml"} | json | inference_latency_ms > 500
```

#### User Activity

```logql
# User login events
{app="backend"} |= "user logged in"

# Model uploads
{app="backend"} |= "model uploaded" | json

# API usage by user
{app="backend"} | json | user_id="user-uuid-123"
```

### Log Streaming

**Live Tail**:

In Grafana Explore:
1. Enter LogQL query
2. Click "Live" button in top-right
3. Logs will stream in real-time

**CLI Live Tail**:

```bash
# Install logcli
brew install logcli  # macOS
# or download from https://github.com/grafana/loki/releases

# Configure logcli
export LOKI_ADDR=http://localhost:3100

# Live tail
logcli query --tail -f '{app="backend"}'

# Live tail with filter
logcli query --tail -f '{app="backend", level="error"}'
```

### Log Context

**View Surrounding Logs**:

In Grafana:
1. Click on a log line
2. Click "Show Context"
3. View logs before and after the selected line

**Trace to Logs Correlation**:

```logql
# Find logs for specific trace
{app="backend"} | json | trace_id="abc123def456"
```

### Log Retention

**Default Retention**: 30 days

**Check Retention**:
```bash
kubectl get configmap loki-config -n ml-platform -o yaml | grep retention
```

**Modify Retention**:
```yaml
# In Loki ConfigMap
limits_config:
  retention_period: 60d  # Change to 60 days
```

---

## Distributed Tracing

### Understanding Traces

**Trace Structure**:
```
Trace (end-to-end request)
├── Span: API Gateway (root span)
│   ├── Span: Authentication
│   ├── Span: Rate Limiting
│   └── Span: Request Routing
│       └── Span: BentoML Service
│           ├── Span: Input Validation
│           ├── Span: Model Inference
│           │   ├── Span: Preprocessing
│           │   ├── Span: Prediction
│           │   └── Span: Postprocessing
│           └── Span: Response Formatting
```

### Accessing Traces in Grafana

**Via Explore**:

1. Open Grafana → Explore
2. Select "Tempo" as data source
3. Search traces by:
   - Trace ID
   - Service name
   - Operation name
   - Duration
   - Tags

**Search Examples**:

```
# Find traces for specific service
service.name="backend"

# Find slow traces (>1 second)
duration>1s

# Find error traces
status=error

# Find traces for specific model
model.name="text_classifier"

# Combine filters
service.name="backend" && duration>500ms && status=error
```

### Trace Analysis Examples

#### Example 1: Analyzing Slow Request

**Scenario**: User reports slow model inference

**Steps**:

1. **Find the Trace**:
   ```
   service.name="bentoml" && model.name="text_classifier" && duration>2s
   ```

2. **Analyze Span Duration**:
   - Look at trace timeline
   - Identify longest spans
   - Check for sequential vs parallel operations

3. **Example Findings**:
   ```
   Total Duration: 2.5s
   ├── Input Validation: 10ms
   ├── Model Loading: 1.8s ← BOTTLENECK
   ├── Preprocessing: 50ms
   ├── Prediction: 600ms
   └── Postprocessing: 40ms
   ```

4. **Root Cause**: Model not cached, loading from disk

5. **Solution**: Enable model caching

#### Example 2: Debugging Failed Request

**Scenario**: Inference request returning 500 error

**Steps**:

1. **Find Error Traces**:
   ```
   service.name="backend" && status=error && http.status_code=500
   ```

2. **Examine Span Tags**:
   - `error=true`
   - `error.message="CUDA out of memory"`
   - `model.name="large_transformer"`

3. **Check Span Events**:
   - Exception details
   - Stack trace
   - Error timestamp

4. **Correlate with Logs**:
   - Click "Logs for this span"
   - View detailed error logs
   - Check surrounding context

5. **Root Cause**: GPU memory exhausted

6. **Solution**: Reduce batch size or scale GPU nodes

#### Example 3: Service Dependency Analysis

**Scenario**: Understanding service call patterns

**Steps**:

1. **View Service Graph**:
   - Grafana → Dashboards → Distributed Tracing
   - Service dependency graph shows:
     - Frontend → Backend → BentoML
     - Backend → PostgreSQL
     - Backend → Redis

2. **Analyze Call Patterns**:
   ```
   # Average calls per request
   Backend → BentoML: 1.2 calls
   Backend → PostgreSQL: 3.5 calls
   Backend → Redis: 2.1 calls
   ```

3. **Identify Issues**:
   - N+1 query problem (multiple DB calls)
   - Unnecessary service calls
   - Missing caching opportunities

### Trace Sampling

**Current Sampling Rate**:
- Errors: 100% (all error traces captured)
- Success: 10% (1 in 10 successful requests)

**Check Sampling Configuration**:
```bash
kubectl get configmap tempo-config -n ml-platform -o yaml | grep sampling
```

**Adjust Sampling**:
```yaml
# In Tempo ConfigMap
overrides:
  defaults:
    sampling:
      probabilistic:
        sampling_percentage: 0.1  # 10%
```

### Trace Context Propagation

**Verify Trace Headers**:

```bash
# Make request with trace context
curl -X POST https://api.mlplatform.example.com/api/v1/models/text-classifier/predict \
  -H "Authorization: Bearer $TOKEN" \
  -H "traceparent: 00-abc123def456-789ghi012jkl-01" \
  -H "Content-Type: application/json" \
  -d '{"inputs": {"text": "test"}}'

# Trace ID: abc123def456
# Find this trace in Grafana
```

**Trace ID in Logs**:

All logs include `trace_id` field for correlation:
```json
{
  "timestamp": "2025-11-12T10:30:00Z",
  "level": "INFO",
  "trace_id": "abc123def456",
  "span_id": "789ghi012jkl",
  "message": "Inference completed"
}
```

### Performance Metrics from Traces

**RED Metrics** (Rate, Errors, Duration):

```promql
# Request rate
rate(traces_spanmetrics_calls_total[5m])

# Error rate
rate(traces_spanmetrics_calls_total{status_code="STATUS_CODE_ERROR"}[5m])

# Duration (P95)
histogram_quantile(0.95, 
  rate(traces_spanmetrics_duration_bucket[5m])
)
```

---

## Alert Configuration

### Accessing Alertmanager

**Port Forward**:

```bash
kubectl port-forward -n ml-platform svc/alertmanager 9093:9093
open http://localhost:9093
```

**Via Ingress**:
```
https://alertmanager.mlplatform.example.com
```

### Pre-configured Alerts

#### 1. High Error Rate Alert

**Trigger**: Error rate > 5% for 5 minutes

**Alert Rule**:
```yaml
- alert: HighErrorRate
  expr: |
    (
      rate(http_requests_total{status=~"5.."}[5m])
      /
      rate(http_requests_total[5m])
    ) > 0.05
  for: 5m
  labels:
    severity: critical
    component: backend
  annotations:
    summary: "High error rate detected"
    description: "Error rate is {{ $value | humanizePercentage }} for {{ $labels.service }}"
    runbook_url: "https://docs.mlplatform.io/runbooks/high-error-rate"
```

**Response**:
- Check [Incident Response Guide](OPERATIONAL_RUNBOOKS.md#high-error-rate-incident)
- Review error logs in Loki
- Check recent deployments

#### 2. High Latency Alert

**Trigger**: P95 latency > 500ms for 5 minutes

**Alert Rule**:
```yaml
- alert: HighLatency
  expr: |
    histogram_quantile(0.95,
      rate(http_request_duration_seconds_bucket[5m])
    ) > 0.5
  for: 5m
  labels:
    severity: warning
    component: backend
  annotations:
    summary: "High latency detected"
    description: "P95 latency is {{ $value }}s for {{ $labels.service }}"
```

**Response**:
- Check [High Latency Incident](OPERATIONAL_RUNBOOKS.md#high-latency-incident)
- Review slow queries
- Check resource utilization

#### 3. Pod Crash Loop Alert

**Trigger**: Pod restarting repeatedly

**Alert Rule**:
```yaml
- alert: PodCrashLooping
  expr: |
    rate(kube_pod_container_status_restarts_total[15m]) > 0
  for: 5m
  labels:
    severity: critical
    component: infrastructure
  annotations:
    summary: "Pod {{ $labels.pod }} is crash looping"
    description: "Pod has restarted {{ $value }} times in the last 15 minutes"
```

**Response**:
- Check pod logs: `kubectl logs <pod> --previous`
- Check pod events: `kubectl describe pod <pod>`
- Review recent changes

#### 4. High Memory Usage Alert

**Trigger**: Memory usage > 90%

**Alert Rule**:
```yaml
- alert: HighMemoryUsage
  expr: |
    (
      container_memory_usage_bytes{namespace="ml-platform"}
      /
      container_spec_memory_limit_bytes{namespace="ml-platform"}
    ) > 0.9
  for: 5m
  labels:
    severity: warning
    component: infrastructure
  annotations:
    summary: "High memory usage in {{ $labels.pod }}"
    description: "Memory usage is {{ $value | humanizePercentage }}"
```

**Response**:
- Scale up pods
- Check for memory leaks
- Increase memory limits

#### 5. Database Connection Pool Exhausted

**Trigger**: All database connections in use

**Alert Rule**:
```yaml
- alert: DatabaseConnectionPoolExhausted
  expr: |
    (
      pg_stat_database_numbackends
      /
      pg_settings_max_connections
    ) > 0.9
  for: 2m
  labels:
    severity: critical
    component: database
  annotations:
    summary: "Database connection pool nearly exhausted"
    description: "{{ $value | humanizePercentage }} of connections in use"
```

**Response**:
- Increase connection pool size
- Check for connection leaks
- Scale backend pods

### Configuring Notifications

#### Slack Notifications

**Configure Alertmanager**:

```yaml
# In alertmanager-config.yaml
route:
  receiver: 'slack-notifications'
  group_by: ['alertname', 'severity']
  group_wait: 10s
  group_interval: 5m
  repeat_interval: 4h
  routes:
    - match:
        severity: critical
      receiver: 'slack-critical'
    - match:
        severity: warning
      receiver: 'slack-warnings'

receivers:
  - name: 'slack-critical'
    slack_configs:
      - api_url: 'https://hooks.slack.com/services/YOUR/WEBHOOK/URL'
        channel: '#ml-platform-alerts'
        title: '🚨 Critical Alert'
        text: '{{ range .Alerts }}{{ .Annotations.description }}{{ end }}'
        send_resolved: true
  
  - name: 'slack-warnings'
    slack_configs:
      - api_url: 'https://hooks.slack.com/services/YOUR/WEBHOOK/URL'
        channel: '#ml-platform-warnings'
        title: '⚠️ Warning'
        text: '{{ range .Alerts }}{{ .Annotations.description }}{{ end }}'
```

Apply configuration:
```bash
kubectl apply -f alertmanager-config.yaml
kubectl rollout restart statefulset/alertmanager -n ml-platform
```

#### PagerDuty Integration

```yaml
receivers:
  - name: 'pagerduty'
    pagerduty_configs:
      - service_key: 'YOUR_PAGERDUTY_SERVICE_KEY'
        description: '{{ .GroupLabels.alertname }}: {{ .Annotations.summary }}'
        severity: '{{ .Labels.severity }}'
```

#### Email Notifications

```yaml
receivers:
  - name: 'email'
    email_configs:
      - to: 'oncall@example.com'
        from: 'alerts@mlplatform.example.com'
        smarthost: 'smtp.gmail.com:587'
        auth_username: 'alerts@mlplatform.example.com'
        auth_password: 'YOUR_APP_PASSWORD'
        headers:
          Subject: '[ML Platform] {{ .GroupLabels.alertname }}'
```

### Creating Custom Alerts

#### Step 1: Define Alert Rule

Create `custom-alerts.yaml`:

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: prometheus-custom-alerts
  namespace: ml-platform
data:
  custom-alerts.yml: |
    groups:
      - name: model_alerts
        interval: 30s
        rules:
          - alert: ModelInferenceFailureRate
            expr: |
              (
                rate(model_inference_errors_total[5m])
                /
                rate(model_inference_total[5m])
              ) > 0.1
            for: 5m
            labels:
              severity: warning
              component: bentoml
            annotations:
              summary: "High inference failure rate for {{ $labels.model_name }}"
              description: "Failure rate is {{ $value | humanizePercentage }}"
```

#### Step 2: Apply Alert Rule

```bash
kubectl apply -f custom-alerts.yaml

# Reload Prometheus configuration
kubectl exec -n ml-platform prometheus-0 -- kill -HUP 1
```

#### Step 3: Verify Alert

```bash
# Check alert rules in Prometheus
kubectl port-forward -n ml-platform svc/prometheus 9090:9090
# Open http://localhost:9090/alerts
```

### Alert Silencing

**Silence Alert During Maintenance**:

```bash
# Via Alertmanager UI
# 1. Go to http://localhost:9093
# 2. Click "Silences"
# 3. Click "New Silence"
# 4. Add matchers (e.g., alertname=HighLatency)
# 5. Set duration
# 6. Add comment
# 7. Create

# Via amtool CLI
amtool silence add \
  alertname=HighLatency \
  --comment="Planned maintenance" \
  --duration=2h \
  --author="ops-team"

# List active silences
amtool silence query

# Expire silence
amtool silence expire <silence-id>
```

### Alert Testing

**Test Alert Rule**:

```bash
# Port forward to Prometheus
kubectl port-forward -n ml-platform svc/prometheus 9090:9090

# Test expression in Prometheus UI
# Go to http://localhost:9090/graph
# Enter alert expression
# Check if it returns results
```

**Trigger Test Alert**:

```bash
# Create test alert
kubectl apply -f - <<EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: prometheus-test-alerts
  namespace: ml-platform
data:
  test-alerts.yml: |
    groups:
      - name: test
        rules:
          - alert: TestAlert
            expr: vector(1)
            labels:
              severity: warning
            annotations:
              summary: "This is a test alert"
EOF

# Reload Prometheus
kubectl exec -n ml-platform prometheus-0 -- kill -HUP 1

# Check Alertmanager for test alert
# Should appear within 1 minute
```

---

## Best Practices

### Monitoring Best Practices

1. **Use Dashboards for Overview**: Start with high-level dashboards
2. **Drill Down with Logs**: Use logs for detailed investigation
3. **Correlate with Traces**: Understand request flow with traces
4. **Set Meaningful Alerts**: Alert on symptoms, not causes
5. **Document Runbooks**: Link alerts to runbooks
6. **Regular Review**: Review and update dashboards quarterly

### Query Optimization

1. **Use Appropriate Time Ranges**: Shorter ranges for faster queries
2. **Limit Result Sets**: Use `limit` in LogQL queries
3. **Use Label Filters**: Filter by labels before content
4. **Aggregate When Possible**: Use aggregations instead of raw data
5. **Cache Dashboard Queries**: Enable query caching in Grafana

### Alert Fatigue Prevention

1. **Set Appropriate Thresholds**: Avoid too sensitive alerts
2. **Use Alert Grouping**: Group related alerts
3. **Implement Alert Routing**: Route to appropriate teams
4. **Regular Alert Review**: Disable noisy alerts
5. **Use Silences**: Silence during maintenance

---

## Troubleshooting Observability Stack

### Prometheus Not Scraping Metrics

```bash
# Check Prometheus targets
kubectl port-forward -n ml-platform svc/prometheus 9090:9090
# Open http://localhost:9090/targets

# Check ServiceMonitor
kubectl get servicemonitor -n ml-platform

# Check pod annotations
kubectl get pod <pod-name> -n ml-platform -o yaml | grep prometheus
```

### Loki Not Receiving Logs

```bash
# Check Promtail status
kubectl get pods -n ml-platform -l app=promtail
kubectl logs -n ml-platform -l app=promtail

# Check Loki ingestion
kubectl logs -n ml-platform -l app=loki | grep -i "ingester"

# Test log ingestion
kubectl exec -n ml-platform <promtail-pod> -- wget -O- http://loki:3100/ready
```

### Tempo Not Receiving Traces

```bash
# Check Tempo status
kubectl get pods -n ml-platform -l app=tempo
kubectl logs -n ml-platform -l app=tempo

# Verify OTLP endpoint
kubectl exec -n ml-platform <backend-pod> -- env | grep OTEL

# Test trace export
kubectl logs -n ml-platform -l app=backend | grep -i "trace\|span"
```

### Grafana Dashboard Not Loading

```bash
# Check Grafana logs
kubectl logs -n ml-platform -l app=grafana

# Check data source configuration
# Grafana → Configuration → Data Sources

# Test data source connection
# Click "Test" button on data source page

# Check Grafana provisioning
kubectl get configmap -n ml-platform | grep grafana
```

---

## Additional Resources

- **Prometheus Documentation**: https://prometheus.io/docs/
- **Loki Documentation**: https://grafana.com/docs/loki/
- **Tempo Documentation**: https://grafana.com/docs/tempo/
- **Grafana Documentation**: https://grafana.com/docs/grafana/
- **LogQL Cheat Sheet**: https://grafana.com/docs/loki/latest/logql/
- **PromQL Cheat Sheet**: https://promlabs.com/promql-cheat-sheet/

**Internal Documentation**:
- [Deployment Guide](DEPLOYMENT_GUIDE.md)
- [Operational Runbooks](OPERATIONAL_RUNBOOKS.md)
- [Helm Observability Setup](helm/OBSERVABILITY.md)

**Last Updated**: 2025-11-12
**Next Review**: 2026-02-12
