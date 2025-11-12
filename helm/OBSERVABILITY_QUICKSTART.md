# Observability Stack Quick Start

This guide will help you quickly deploy and verify the observability stack for the ML Platform.

## Prerequisites

- Kubernetes cluster (1.24+)
- Helm 3.x installed
- kubectl configured
- At least 10Gi of available storage

## Quick Deploy

### 1. Deploy with Observability Enabled

```bash
# Deploy the full stack with observability
helm install ml-platform ./helm \
  --set observability.loki.enabled=true \
  --set observability.promtail.enabled=true \
  --set observability.prometheus.enabled=true \
  --set observability.grafana.enabled=true \
  --set observability.tempo.enabled=true \
  --set observability.alertmanager.enabled=true
```

### 2. Wait for Pods to be Ready

```bash
# Check all pods are running
kubectl get pods -l app.kubernetes.io/instance=ml-platform

# Wait for observability stack
kubectl wait --for=condition=ready pod \
  -l app=loki \
  -l app=prometheus \
  -l app=grafana \
  -l app=tempo \
  --timeout=300s
```

### 3. Access Grafana

```bash
# Port-forward to Grafana
kubectl port-forward svc/ml-platform-grafana 3000:3000

# Open http://localhost:3000
# Login: admin / changeme (change in values.yaml)
```

### 4. Verify Data Sources

In Grafana:
1. Go to Configuration → Data Sources
2. Verify Prometheus, Loki, and Tempo are connected
3. Test each data source

### 5. View Dashboards

In Grafana:
1. Go to Dashboards → Browse
2. Open "ML Platform" folder
3. View pre-built dashboards:
   - Service Overview
   - Model Performance
   - Infrastructure Metrics
   - Distributed Tracing

## Verify Observability

### Check Logs in Loki

```bash
# Port-forward to Loki
kubectl port-forward svc/ml-platform-loki 3100:3100

# Query logs
curl -G -s "http://localhost:3100/loki/api/v1/query" \
  --data-urlencode 'query={app="backend"}' \
  --data-urlencode 'limit=10' | jq
```

### Check Metrics in Prometheus

```bash
# Port-forward to Prometheus
kubectl port-forward svc/ml-platform-prometheus 9090:9090

# Open http://localhost:9090
# Query: rate(http_requests_total[5m])
```

### Check Traces in Tempo

```bash
# Port-forward to Tempo
kubectl port-forward svc/ml-platform-tempo 3200:3200

# Tempo is accessed via Grafana
# Go to Grafana → Explore → Select Tempo
```

### Generate Test Traffic

```bash
# Port-forward to backend
kubectl port-forward svc/ml-platform-backend 8000:8000

# Make test requests
for i in {1..10}; do
  curl -X GET http://localhost:8000/health
  sleep 1
done
```

### View Traces in Grafana

1. Open Grafana → Explore
2. Select Tempo datasource
3. Search for recent traces
4. Click on a trace to view details
5. See spans across services

### View Logs with Trace Correlation

1. Open Grafana → Explore
2. Select Loki datasource
3. Query: `{app="backend"} | json`
4. Click on a log entry
5. Click "Tempo" button to view related trace

## Configure Alerts

### 1. Update Alertmanager Config

Edit `values.yaml`:

```yaml
observability:
  alertmanager:
    config:
      receivers:
        - name: 'critical'
          slack_configs:
            - api_url: 'https://hooks.slack.com/services/YOUR/WEBHOOK/URL'
              channel: '#alerts-critical'
              title: 'Critical Alert: {{ .GroupLabels.alertname }}'
```

### 2. Apply Changes

```bash
helm upgrade ml-platform ./helm \
  -f values.yaml
```

### 3. Test Alerts

```bash
# Port-forward to Alertmanager
kubectl port-forward svc/ml-platform-alertmanager 9093:9093

# Open http://localhost:9093
# View active alerts
```

## Customize Dashboards

### Import Custom Dashboard

1. Open Grafana → Dashboards → Import
2. Upload JSON file or paste JSON
3. Select datasources
4. Save dashboard

### Create New Dashboard

1. Open Grafana → Dashboards → New Dashboard
2. Add panels with queries
3. Configure visualizations
4. Save dashboard

## Troubleshooting

### Pods Not Starting

```bash
# Check pod status
kubectl get pods -l app.kubernetes.io/instance=ml-platform

# Check pod logs
kubectl logs -l app=loki
kubectl logs -l app=prometheus
kubectl logs -l app=grafana
```

### No Logs in Loki

```bash
# Check Promtail is running
kubectl get pods -l app=promtail

# Check Promtail logs
kubectl logs -l app=promtail

# Verify Loki is accessible
kubectl exec -it deploy/ml-platform-backend -- \
  curl http://ml-platform-loki:3100/ready
```

### No Metrics in Prometheus

```bash
# Check Prometheus targets
kubectl port-forward svc/ml-platform-prometheus 9090:9090
# Open http://localhost:9090/targets

# Check ServiceMonitor
kubectl get servicemonitor

# Check pod labels
kubectl get pods -l app=backend -o yaml | grep labels -A 5
```

### No Traces in Tempo

```bash
# Check backend environment variables
kubectl get pod -l app=backend -o yaml | grep OTEL

# Check Tempo is receiving traces
kubectl logs -l app=tempo | grep "received spans"

# Verify OTLP endpoint is accessible
kubectl exec -it deploy/ml-platform-backend -- \
  curl http://ml-platform-tempo:4317
```

## Performance Tuning

### Reduce Log Volume

```yaml
backend:
  config:
    logLevel: WARNING  # Change from INFO
```

### Adjust Trace Sampling

Edit `backend/app/tracing.py`:

```python
# Add sampling configuration
from opentelemetry.sdk.trace.sampling import TraceIdRatioBased

sampler = TraceIdRatioBased(0.1)  # Sample 10% of traces
provider = TracerProvider(resource=resource, sampler=sampler)
```

### Reduce Retention

```yaml
observability:
  loki:
    config:
      limits_config:
        retention_period: 168h  # 7 days instead of 30
  
  prometheus:
    # Edit prometheus-statefulset.yaml
    # Change --storage.tsdb.retention.time=7d
```

## Production Checklist

- [ ] Change Grafana admin password
- [ ] Configure alert notification channels
- [ ] Set up proper RBAC for Grafana
- [ ] Configure persistent storage
- [ ] Set resource limits appropriately
- [ ] Enable TLS for external access
- [ ] Configure backup for Prometheus data
- [ ] Set up log retention policies
- [ ] Test alert routing
- [ ] Document custom dashboards

## Next Steps

1. Create custom dashboards for your use cases
2. Set up alert rules for your SLOs
3. Configure notification channels
4. Integrate with incident management tools
5. Set up automated reporting
6. Train team on observability tools

## Additional Resources

- [Helm Chart Documentation](./README.md)
- [Observability Architecture](./OBSERVABILITY.md)
- [Backend Observability Guide](../backend/app/README_OBSERVABILITY.md)
- [Grafana Documentation](https://grafana.com/docs/)
- [Prometheus Documentation](https://prometheus.io/docs/)
- [Loki Documentation](https://grafana.com/docs/loki/)
