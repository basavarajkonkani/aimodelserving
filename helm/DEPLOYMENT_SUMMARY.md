# Kubernetes Deployment Summary

This document provides an overview of the Kubernetes deployment manifests and Helm charts created for the AI Model Serving Platform.

## Overview

The Helm chart provides a complete, production-ready deployment of the ML Platform with:
- Frontend (React + NGINX)
- Backend (FastAPI)
- BentoML model serving
- PostgreSQL database
- Redis cache
- Ingress with TLS
- Auto-scaling (HPA)
- RBAC and security

## Chart Structure

```
helm/
├── Chart.yaml                      # Chart metadata and dependencies
├── values.yaml                     # Default configuration values
├── values-staging.yaml             # Staging environment overrides
├── values-prod.yaml                # Production environment overrides
├── values.schema.json              # Values validation schema
├── .helmignore                     # Files to ignore in chart package
├── NOTES.txt                       # Post-installation notes
├── README.md                       # Comprehensive documentation
├── QUICKSTART.md                   # Quick start guide
├── deploy.sh                       # Deployment helper script
└── templates/                      # Kubernetes manifests
    ├── _helpers.tpl                # Template helpers
    ├── configmap.yaml              # Application configuration
    ├── secrets.yaml                # Sensitive data
    ├── serviceaccount.yaml         # Service account
    ├── rbac.yaml                   # RBAC roles and bindings
    ├── ingress.yaml                # Ingress with TLS
    ├── frontend/
    │   ├── deployment.yaml         # Frontend deployment
    │   ├── service.yaml            # Frontend service
    │   ├── hpa.yaml                # Frontend auto-scaling
    │   └── configmap.yaml          # NGINX configuration
    ├── backend/
    │   ├── deployment.yaml         # Backend deployment with health probes
    │   ├── service.yaml            # Backend service
    │   └── hpa.yaml                # Backend auto-scaling (CPU + memory)
    ├── bentoml/
    │   ├── deployment.yaml         # BentoML deployment with GPU support
    │   ├── service.yaml            # BentoML service
    │   └── hpa.yaml                # Custom metrics-based auto-scaling
    ├── postgresql/
    │   ├── statefulset.yaml        # PostgreSQL StatefulSet
    │   └── service.yaml            # PostgreSQL service (headless + regular)
    └── redis/
        ├── statefulset.yaml        # Redis StatefulSet
        └── service.yaml            # Redis service (headless + regular)
```

## Key Features

### 1. Multi-Environment Support
- **Staging** (`values-staging.yaml`): Lower resources, local storage, debug logging
- **Production** (`values-prod.yaml`): High availability, S3 storage, optimized resources

### 2. Auto-Scaling
- **Frontend**: CPU-based (70% threshold, 2-5 replicas)
- **Backend**: CPU + Memory-based (70%/80% thresholds, 3-10 replicas)
- **BentoML**: Custom metrics-based (request queue length, 2-20 replicas)

### 3. Health Checks
- **Backend**:
  - Liveness probe: `/health` endpoint, 10s interval
  - Readiness probe: `/ready` endpoint, 5s interval
- **PostgreSQL**: `pg_isready` checks
- **Redis**: `redis-cli ping` checks

### 4. Security
- RBAC with minimal permissions
- Secrets management for sensitive data
- TLS/HTTPS enforcement via Ingress
- Security headers and CORS configuration
- Rate limiting at Ingress level

### 5. Storage
- StatefulSets for PostgreSQL and Redis with PVCs
- Configurable storage class
- Support for both S3 and local storage backends

### 6. GPU Support
- Optional GPU acceleration for BentoML
- Node affinity for GPU nodes
- CUDA environment configuration

## Resource Requirements

### Minimum (Staging)
- **Frontend**: 50m CPU, 64Mi memory
- **Backend**: 250m CPU, 512Mi memory
- **BentoML**: 500m CPU, 1Gi memory
- **PostgreSQL**: 100m CPU, 256Mi memory, 10Gi storage
- **Redis**: 50m CPU, 128Mi memory, 4Gi storage

### Recommended (Production)
- **Frontend**: 200m CPU, 256Mi memory (3-10 replicas)
- **Backend**: 1 CPU, 2Gi memory (5-20 replicas)
- **BentoML**: 2 CPU, 4Gi memory (3-50 replicas)
- **PostgreSQL**: 1 CPU, 2Gi memory, 100Gi storage
- **Redis**: 500m CPU, 1Gi memory, 20Gi storage

## Configuration

### Critical Values to Update

Before deployment, update these values:

```yaml
# Secrets (REQUIRED)
secrets:
  jwtSecret: "CHANGE-ME-32-CHARS-MINIMUM"
  
postgresql:
  auth:
    password: "CHANGE-ME-STRONG-PASSWORD"
    
redis:
  auth:
    password: "CHANGE-ME-STRONG-PASSWORD"

# Ingress (REQUIRED for external access)
ingress:
  hosts:
    - host: app.your-domain.com
    - host: api.your-domain.com
  tls:
    - hosts:
        - app.your-domain.com
        - api.your-domain.com

# Storage (REQUIRED for production)
config:
  storageType: s3  # or 'local' for dev
  awsRegion: us-east-1

secrets:
  s3BucketName: "your-bucket-name"
  awsAccessKeyId: "your-aws-key"
  awsSecretAccessKey: "your-aws-secret"
```

## Deployment Methods

### Method 1: Using deploy.sh Script (Recommended)

```bash
# Interactive installation
./deploy.sh install -e prod

# Check status
./deploy.sh status

# Create admin user
./deploy.sh admin

# View logs
./deploy.sh logs backend

# Port forwarding for local access
./deploy.sh forward
```

### Method 2: Manual Helm Commands

```bash
# Install
helm install ml-platform . \
  --namespace ml-platform \
  --create-namespace \
  --values values-prod.yaml

# Upgrade
helm upgrade ml-platform . \
  --namespace ml-platform \
  --values values-prod.yaml

# Rollback
helm rollback ml-platform -n ml-platform
```

### Method 3: GitOps (ArgoCD/Flux)

Add the chart to your GitOps repository and configure:

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: ml-platform
spec:
  source:
    repoURL: https://github.com/your-org/ml-platform
    path: helm
    targetRevision: main
    helm:
      valueFiles:
        - values-prod.yaml
  destination:
    server: https://kubernetes.default.svc
    namespace: ml-platform
```

## Monitoring

### Check Deployment Health

```bash
# All resources
kubectl get all -n ml-platform

# Pods with details
kubectl get pods -n ml-platform -o wide

# HPA status
kubectl get hpa -n ml-platform

# PVC status
kubectl get pvc -n ml-platform

# Ingress
kubectl get ingress -n ml-platform
```

### View Logs

```bash
# Backend
kubectl logs -n ml-platform -l app.kubernetes.io/component=backend -f

# Frontend
kubectl logs -n ml-platform -l app.kubernetes.io/component=frontend -f

# BentoML
kubectl logs -n ml-platform -l app.kubernetes.io/component=bentoml -f

# PostgreSQL
kubectl logs -n ml-platform ml-platform-postgresql-0 -f
```

### Debug Issues

```bash
# Describe pod
kubectl describe pod <pod-name> -n ml-platform

# Get events
kubectl get events -n ml-platform --sort-by='.lastTimestamp'

# Execute into pod
kubectl exec -it <pod-name> -n ml-platform -- /bin/bash

# Check secrets
kubectl get secrets -n ml-platform
kubectl describe secret ml-platform-secrets -n ml-platform
```

## Scaling

### Manual Scaling

```bash
# Scale backend
kubectl scale deployment ml-platform-backend -n ml-platform --replicas=10

# Scale BentoML
kubectl scale deployment ml-platform-bentoml -n ml-platform --replicas=20
```

### Auto-Scaling Configuration

Edit values and upgrade:

```yaml
backend:
  autoscaling:
    minReplicas: 5
    maxReplicas: 20
    targetCPUUtilizationPercentage: 60
```

## Backup and Recovery

### Database Backup

```bash
# Backup PostgreSQL
kubectl exec -n ml-platform ml-platform-postgresql-0 -- \
  pg_dump -U mlplatform mlserving > backup.sql

# Restore
kubectl exec -i -n ml-platform ml-platform-postgresql-0 -- \
  psql -U mlplatform mlserving < backup.sql
```

### PVC Snapshots

Use VolumeSnapshot for PVC backups:

```yaml
apiVersion: snapshot.storage.k8s.io/v1
kind: VolumeSnapshot
metadata:
  name: postgres-snapshot
spec:
  volumeSnapshotClassName: csi-snapclass
  source:
    persistentVolumeClaimName: data-ml-platform-postgresql-0
```

## Troubleshooting

### Common Issues

1. **Pods in Pending state**
   - Check PVC status and storage class
   - Verify node resources

2. **ImagePullBackOff**
   - Verify image names and tags
   - Check imagePullSecrets

3. **CrashLoopBackOff**
   - Check logs for errors
   - Verify secrets and config
   - Check database connectivity

4. **Ingress not working**
   - Verify NGINX ingress controller
   - Check DNS configuration
   - Verify TLS certificates

5. **Database connection errors**
   - Check PostgreSQL pod status
   - Verify credentials in secrets
   - Check network policies

## Maintenance

### Update Chart

```bash
# Update dependencies
helm dependency update

# Upgrade release
helm upgrade ml-platform . -n ml-platform --values values-prod.yaml
```

### Certificate Renewal

Certificates are auto-renewed by cert-manager. To force renewal:

```bash
kubectl delete certificate ml-platform-tls -n ml-platform
```

### Clean Up

```bash
# Uninstall release
helm uninstall ml-platform -n ml-platform

# Delete PVCs
kubectl delete pvc -n ml-platform --all

# Delete namespace
kubectl delete namespace ml-platform
```

## Next Steps

1. Review and customize values files for your environment
2. Set up monitoring with Prometheus and Grafana (see task 13)
3. Configure CI/CD pipeline (see task 12)
4. Set up backup automation
5. Configure alerting rules
6. Implement disaster recovery procedures

## References

- [Helm Documentation](https://helm.sh/docs/)
- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [NGINX Ingress Controller](https://kubernetes.github.io/ingress-nginx/)
- [cert-manager](https://cert-manager.io/docs/)
- [BentoML](https://docs.bentoml.org/)

## Support

For issues and questions:
- Check logs and events first
- Review the README.md for detailed documentation
- Consult the QUICKSTART.md for common scenarios
- Open an issue on GitHub
