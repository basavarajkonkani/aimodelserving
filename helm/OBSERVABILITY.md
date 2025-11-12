# Observability Stack

This document describes the observability stack deployed with the ML Platform, including monitoring, logging, and distributed tracing.

## Components

### 1. OpenTelemetry (Backend Integration)

The backend application is instrumented with OpenTelemetry for distributed tracing:

- **Automatic instrumentation**: FastAPI, SQLAlchemy, and Redis are automatically instrumented
- **Manual spans**: Critical operations like model loading, inference, and database queries have custom spans
- **Context propagation**: Trace context is propagated to BentoML services via HTTP headers

**Configuration**:
```yaml
observability:
  tempo:
    enabled: true
```

### 2. Loki (Log Aggregation)

Loki aggregates logs from all pods in the cluster:

- **Storage**: 50Gi persistent volume with 30-day retention
- **Collection**: Promtail DaemonSet collects logs from all pods
- **Labels**: Logs are labeled with namespace, pod, container, and app

**Accessing Logs**:
```bash
# Port-forward to Loki
kubectl port-forward svc/ml-platform-loki 3100:3100

# Query logs with LogQL
curl -G -s "http://localhost:3100/loki/api/v1/query" \
  --data-urlencode 'query={app="backend"}' | jq
```

### 3. Promtail (Log Collection)

Promtail runs as a DaemonSet on every node to collect logs:

- **Label extraction**: Automatically extracts Kubernetes labels
- **Path mapping**: Maps pod logs to Loki
- **Filtering**: Can be configured to filter specific log levels

### 4. Prometheus (Metrics Collection)

Prometheus scrapes metrics from backend and BentoML services:

- **Scrape interval**: 15 seconds
- **Retention**: 30 days
- **Storage**: 50Gi persistent volume

**Custom Metrics**:
- `http_requests_total`: Total HTTP requests by endpoint, method, and status
- `http_request_duration_seconds`: Request latency histogram
- `bentoml_model_loading_duration_seconds`: Model loading time
- `bentoml_request_queue_length`: Request queue length for autoscaling

**Accessing Prometheus**:
```bash
# Port-forward to Prometheus
kubectl port-forward svc/ml-platform-prometheus 9090:9090

# Open http://localhost:9090 in browser
```

### 5. Tempo (Distributed Tracing)

Tempo stores and queries distributed traces:

- **OTLP receivers**: Accepts traces via gRPC (4317) and HTTP (4318)
- **Storage**: 30Gi persistent volume with 30-day retention
- **Integration**: Connected to Grafana for trace visualization

**Trace Structure**:
```
Request Trace
├── API Gateway Span
│   ├── Authentication Span
│   ├── Database Query Span
│   └── Request Routing Span
└── BentoML Service Span
    ├── Input Validation Span
    ├── Model Inference Span
    └── Response Formatting Span
```

### 6. Grafana (Visualization)

Grafana provides dashboards for metrics, logs, and traces:

- **Datasources**: Prometheus, Loki, and Tempo pre-configured
- **Dashboards**: 4 pre-built dashboards included

**Accessing Grafana**:
```bash
# Port-forward to Grafana
kubectl port-forward svc/ml-platform-grafana 3000:3000

# Open http://localhost:3000 in browser
# Default credentials: admin / changeme (change in values.yaml)
```

**Pre-built Dashboards**:

1. **Service Overview**
   - Request rate by service
   - Error rate percentage
   - P95 latency
   - Active pod count

2. **Model Performance**
   - Inference latency by model
   - Request count per model
   - Error rate per model
   - Model loading time

3. **Infrastructure Metrics**
   - CPU and memory usage
   - Pod count and scaling events
   - Network I/O
   - Disk usage

4. **Distributed Tracing**
   - Service dependency graph
   - Trace duration distribution
   - Spans per service
   - Error traces

### 7. Alertmanager (Alert Routing)

Alertmanager handles alerts from Prometheus:

- **Grouping**: Groups alerts by alertname, cluster, and service
- **Routing**: Routes critical and warning alerts to different receivers
- **Notification channels**: Email, Slack, PagerDuty (configurable)

**Accessing Alertmanager**:
```bash
# Port-forward to Alertmanager
kubectl port-forward svc/ml-platform-alertmanager 9093:9093

# Open http://localhost:9093 in browser
```

## Alert Rules

The following alert rules are pre-configured:

### Critical Alerts

1. **HighErrorRate**: Error rate > 5% for 5 minutes
2. **PodCrashLooping**: Pod is restarting frequently
3. **PodOOMKilled**: Pod was killed due to out of memory

### Warning Alerts

1. **HighLatency**: P95 latency > 500ms for 5 minutes
2. **HighCPUUsage**: CPU usage > 80% for 10 minutes
3. **HighMemoryUsage**: Memory usage > 90% for 10 minutes

## Configuration

### Enable/Disable Components

Edit `values.yaml`:

```yaml
observability:
  loki:
    enabled: true  # Set to false to disable
  promtail:
    enabled: true
  prometheus:
    enabled: true
  grafana:
    enabled: true
  tempo:
    enabled: true
  alertmanager:
    enabled: true
```

### Configure Alert Notifications

Edit `values.yaml` to configure notification channels:

```yaml
observability:
  alertmanager:
    config:
      receivers:
        - name: 'critical'
          slack_configs:
            - api_url: 'YOUR_SLACK_WEBHOOK_URL'
              channel: '#alerts-critical'
          pagerduty_configs:
            - service_key: 'YOUR_PAGERDUTY_SERVICE_KEY'
          email_configs:
            - to: 'alerts@example.com'
```

### Adjust Resource Limits

Modify resource requests and limits in `values.yaml`:

```yaml
observability:
  prometheus:
    resources:
      requests:
        cpu: 500m
        memory: 1Gi
      limits:
        cpu: 2000m
        memory: 4Gi
```

### Change Retention Periods

```yaml
observability:
  loki:
    config:
      limits_config:
        retention_period: 720h  # 30 days
  
  prometheus:
    # Retention is set in StatefulSet args
    # Edit prometheus-statefulset.yaml
  
  tempo:
    config:
      compactor:
        compaction:
          block_retention: 720h  # 30 days
```

## Troubleshooting

### Logs Not Appearing in Loki

1. Check Promtail pods are running:
   ```bash
   kubectl get pods -l app=promtail
   ```

2. Check Promtail logs:
   ```bash
   kubectl logs -l app=promtail
   ```

3. Verify Loki is accessible:
   ```bash
   kubectl port-forward svc/ml-platform-loki 3100:3100
   curl http://localhost:3100/ready
   ```

### Traces Not Appearing in Tempo

1. Check backend environment variables:
   ```bash
   kubectl get pod -l app=backend -o yaml | grep OTEL
   ```

2. Verify Tempo is receiving traces:
   ```bash
   kubectl logs -l app=tempo
   ```

3. Check trace propagation headers in requests

### Prometheus Not Scraping Metrics

1. Check ServiceMonitor resources:
   ```bash
   kubectl get servicemonitor
   ```

2. Verify Prometheus targets:
   ```bash
   kubectl port-forward svc/ml-platform-prometheus 9090:9090
   # Open http://localhost:9090/targets
   ```

3. Check pod labels match scrape configs

### Alerts Not Firing

1. Check Prometheus alert rules:
   ```bash
   kubectl port-forward svc/ml-platform-prometheus 9090:9090
   # Open http://localhost:9090/alerts
   ```

2. Verify Alertmanager is connected:
   ```bash
   kubectl logs -l app=alertmanager
   ```

3. Test alert notification:
   ```bash
   kubectl port-forward svc/ml-platform-alertmanager 9093:9093
   # Use Alertmanager UI to send test alert
   ```

## Best Practices

1. **Log Levels**: Use appropriate log levels (DEBUG for development, INFO for production)
2. **Trace Sampling**: Adjust trace sampling rate based on traffic volume
3. **Alert Tuning**: Fine-tune alert thresholds to reduce false positives
4. **Dashboard Customization**: Create custom dashboards for specific use cases
5. **Resource Monitoring**: Monitor observability stack resource usage
6. **Retention Policies**: Adjust retention based on compliance requirements
7. **Security**: Secure Grafana with proper authentication and RBAC

## Integration with CI/CD

The observability stack integrates with CI/CD pipelines:

1. **Performance Testing**: Load tests validate metrics against baselines
2. **Deployment Validation**: Smoke tests check service health after deployment
3. **Rollback Triggers**: High error rates trigger automatic rollbacks
4. **Canary Analysis**: Compare metrics between stable and canary versions

## Additional Resources

- [Prometheus Query Language (PromQL)](https://prometheus.io/docs/prometheus/latest/querying/basics/)
- [LogQL (Loki Query Language)](https://grafana.com/docs/loki/latest/logql/)
- [OpenTelemetry Documentation](https://opentelemetry.io/docs/)
- [Grafana Dashboard Best Practices](https://grafana.com/docs/grafana/latest/best-practices/)
