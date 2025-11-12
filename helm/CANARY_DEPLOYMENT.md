# Canary Deployment Guide

This guide explains how to perform canary deployments for BentoML model services.

## Overview

Canary deployments allow you to test new model versions with a small percentage of production traffic before fully rolling out the changes. This reduces risk and allows for gradual validation of new models.

## Prerequisites

- Istio service mesh installed in your Kubernetes cluster
- Prometheus for metrics collection
- Grafana for metrics visualization

## Configuration

### Enable Canary Deployments

Update your `values.yaml` or use `--set` flags:

```yaml
bentoml:
  canary:
    enabled: true
    replicaCount: 1
    version: "v2.0.0"
    image:
      repository: ml-platform/bentoml
      tag: canary-v2.0.0
    stableWeight: 90  # 90% traffic to stable
    canaryWeight: 10  # 10% traffic to canary

istio:
  enabled: true
```

### Deploy Canary Version

```bash
# Deploy with canary enabled
helm upgrade ml-platform . \
  --set bentoml.canary.enabled=true \
  --set bentoml.canary.image.tag=canary-v2.0.0 \
  --set bentoml.canary.version=v2.0.0
```

## Traffic Splitting

### Default Traffic Split

By default, traffic is split according to the weights configured:
- 90% to stable version
- 10% to canary version

### Manual Canary Testing

You can route specific requests to the canary version using a header:

```bash
# Test canary version explicitly
curl -H "x-canary: true" http://api.mlplatform.com/api/v1/models/my-model/predict \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{"input": "test data"}'
```

## Monitoring Canary Performance

### Prometheus Queries

Compare metrics between stable and canary:

```promql
# Request rate by deployment track
rate(http_requests_total{deployment_track="stable"}[5m])
rate(http_requests_total{deployment_track="canary"}[5m])

# Error rate comparison
rate(http_requests_total{deployment_track="stable",status=~"5.."}[5m]) / 
rate(http_requests_total{deployment_track="stable"}[5m])

rate(http_requests_total{deployment_track="canary",status=~"5.."}[5m]) / 
rate(http_requests_total{deployment_track="canary"}[5m])

# Latency comparison (p95)
histogram_quantile(0.95, 
  rate(http_request_duration_seconds_bucket{deployment_track="stable"}[5m]))

histogram_quantile(0.95, 
  rate(http_request_duration_seconds_bucket{deployment_track="canary"}[5m]))
```

### Grafana Dashboard

Create a dashboard with panels comparing:
1. Request rate (stable vs canary)
2. Error rate (stable vs canary)
3. Latency percentiles (p50, p95, p99)
4. Resource utilization (CPU, memory)

## Canary Promotion

### Gradual Rollout

Increase canary traffic gradually:

```bash
# Increase to 25%
helm upgrade ml-platform . \
  --set bentoml.canary.stableWeight=75 \
  --set bentoml.canary.canaryWeight=25

# Increase to 50%
helm upgrade ml-platform . \
  --set bentoml.canary.stableWeight=50 \
  --set bentoml.canary.canaryWeight=50

# Full rollout (100%)
helm upgrade ml-platform . \
  --set bentoml.canary.stableWeight=0 \
  --set bentoml.canary.canaryWeight=100
```

### Promote Canary to Stable

Once validated, promote the canary to stable:

```bash
# Update stable deployment with canary image
helm upgrade ml-platform . \
  --set bentoml.image.tag=canary-v2.0.0 \
  --set bentoml.canary.enabled=false
```

## Rollback Procedures

### Immediate Rollback

If issues are detected, immediately route all traffic to stable:

```bash
# Disable canary
helm upgrade ml-platform . \
  --set bentoml.canary.enabled=false
```

### Automated Rollback

Set up Prometheus alerts to trigger automatic rollback:

```yaml
# Alert rule for high error rate
- alert: CanaryHighErrorRate
  expr: |
    rate(http_requests_total{deployment_track="canary",status=~"5.."}[5m]) / 
    rate(http_requests_total{deployment_track="canary"}[5m]) > 0.05
  for: 5m
  annotations:
    summary: "Canary deployment has high error rate"
    description: "Error rate is {{ $value | humanizePercentage }}"
```

## Best Practices

1. **Start Small**: Begin with 5-10% traffic to canary
2. **Monitor Closely**: Watch metrics for at least 30 minutes at each stage
3. **Define Success Criteria**: 
   - Error rate < 1%
   - p95 latency within 10% of stable
   - No increase in resource usage
4. **Gradual Increase**: Increase traffic in steps (10% → 25% → 50% → 100%)
5. **Automated Validation**: Use CI/CD pipelines to validate metrics before promotion
6. **Rollback Plan**: Always have a rollback plan ready

## Validation Checklist

Before promoting canary to stable:

- [ ] Error rate is acceptable (< 1%)
- [ ] Latency is within acceptable range (p95 < 500ms)
- [ ] No memory leaks or resource issues
- [ ] Business metrics are stable (prediction accuracy, etc.)
- [ ] Load testing passed with expected traffic
- [ ] Manual testing completed successfully
- [ ] Stakeholder approval obtained

## Troubleshooting

### Canary Not Receiving Traffic

Check Istio configuration:
```bash
kubectl get virtualservice ml-platform-bentoml -o yaml
kubectl get destinationrule ml-platform-bentoml -o yaml
```

### Metrics Not Available

Verify ServiceMonitor is created:
```bash
kubectl get servicemonitor ml-platform-bentoml-canary
```

Check Prometheus targets:
```bash
kubectl port-forward svc/prometheus 9090:9090
# Visit http://localhost:9090/targets
```

### High Latency in Canary

1. Check pod resources:
   ```bash
   kubectl top pod -l track=canary
   ```

2. Review logs:
   ```bash
   kubectl logs -l track=canary --tail=100
   ```

3. Compare with stable:
   ```bash
   kubectl top pod -l track=stable
   ```

## Example Workflow

```bash
# 1. Deploy canary with 10% traffic
helm upgrade ml-platform . \
  --set bentoml.canary.enabled=true \
  --set bentoml.canary.image.tag=v2.0.0 \
  --set bentoml.canary.canaryWeight=10

# 2. Monitor for 30 minutes
# Check Grafana dashboard and Prometheus metrics

# 3. If metrics look good, increase to 25%
helm upgrade ml-platform . \
  --set bentoml.canary.canaryWeight=25 \
  --set bentoml.canary.stableWeight=75

# 4. Continue monitoring and gradually increase

# 5. Once at 100%, promote to stable
helm upgrade ml-platform . \
  --set bentoml.image.tag=v2.0.0 \
  --set bentoml.canary.enabled=false
```

## Additional Resources

- [Istio Traffic Management](https://istio.io/latest/docs/concepts/traffic-management/)
- [Prometheus Monitoring](https://prometheus.io/docs/prometheus/latest/querying/basics/)
- [Canary Deployment Patterns](https://martinfowler.com/bliki/CanaryRelease.html)
