# Quick Start Guide

This guide will help you deploy the ML Platform to Kubernetes in minutes.

## Prerequisites

Ensure you have:
- Kubernetes cluster (1.23+)
- kubectl configured
- Helm 3.8+
- NGINX Ingress Controller installed
- cert-manager installed

## Quick Installation

### 1. Install Dependencies

```bash
# Add Bitnami repository
helm repo add bitnami https://charts.bitnami.com/bitnami
helm repo update

# Install cert-manager (if not installed)
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml

# Install NGINX Ingress Controller (if not installed)
helm install ingress-nginx ingress-nginx/ingress-nginx \
  --namespace ingress-nginx \
  --create-namespace
```

### 2. Create Namespace

```bash
kubectl create namespace ml-platform
```

### 3. Create Secrets

**IMPORTANT**: Change these passwords before running!

```bash
kubectl create secret generic ml-platform-secrets \
  --namespace ml-platform \
  --from-literal=postgres-password='CHANGE_ME_STRONG_PASSWORD' \
  --from-literal=redis-password='CHANGE_ME_STRONG_PASSWORD' \
  --from-literal=jwt-secret='CHANGE_ME_JWT_SECRET_KEY_32_CHARS' \
  --from-literal=s3-bucket-name='my-ml-models-bucket' \
  --from-literal=aws-access-key-id='' \
  --from-literal=aws-secret-access-key='' \
  --from-literal=oauth-client-id='' \
  --from-literal=oauth-client-secret=''
```

### 4. Update Values

Edit `values.yaml` or create a custom values file:

```yaml
# Minimal required changes
ingress:
  hosts:
    - host: app.your-domain.com
      paths:
        - path: /
          pathType: Prefix
          service: frontend
    - host: api.your-domain.com
      paths:
        - path: /
          pathType: Prefix
          service: backend
  tls:
    - secretName: ml-platform-tls
      hosts:
        - app.your-domain.com
        - api.your-domain.com

# For local/dev: use local storage
config:
  storageType: local

# For production: use S3
# config:
#   storageType: s3
#   awsRegion: us-east-1
```

### 5. Install Chart

```bash
# Development/Staging
helm install ml-platform . \
  --namespace ml-platform \
  --values values-staging.yaml

# Production
helm install ml-platform . \
  --namespace ml-platform \
  --values values-prod.yaml
```

### 6. Wait for Deployment

```bash
# Watch pods come up
kubectl get pods -n ml-platform -w

# Check all resources
kubectl get all -n ml-platform
```

### 7. Create Admin User

```bash
# Get backend pod name
BACKEND_POD=$(kubectl get pods -n ml-platform -l app.kubernetes.io/component=backend -o jsonpath='{.items[0].metadata.name}')

# Create admin user
kubectl exec -it -n ml-platform $BACKEND_POD -- python create_admin.py
```

### 8. Access Application

```bash
# Get ingress address
kubectl get ingress -n ml-platform

# If using local development without ingress:
kubectl port-forward -n ml-platform svc/ml-platform-frontend 3000:80
kubectl port-forward -n ml-platform svc/ml-platform-backend 8000:8000
```

Visit:
- Frontend: `https://app.your-domain.com` (or `http://localhost:3000`)
- Backend API: `https://api.your-domain.com` (or `http://localhost:8000`)

## Local Development (Minikube/Kind)

For local Kubernetes clusters:

```bash
# Use staging values with local storage
helm install ml-platform . \
  --namespace ml-platform \
  --values values-staging.yaml \
  --set ingress.enabled=false \
  --set config.storageType=local

# Port forward services
kubectl port-forward -n ml-platform svc/ml-platform-frontend 3000:80 &
kubectl port-forward -n ml-platform svc/ml-platform-backend 8000:8000 &
```

## Verification

### Check Pod Status
```bash
kubectl get pods -n ml-platform
```

All pods should be in `Running` state.

### Check HPA
```bash
kubectl get hpa -n ml-platform
```

### Check Logs
```bash
# Backend
kubectl logs -n ml-platform -l app.kubernetes.io/component=backend --tail=50

# Frontend
kubectl logs -n ml-platform -l app.kubernetes.io/component=frontend --tail=50
```

### Test API
```bash
# Health check
curl https://api.your-domain.com/health

# Or with port-forward
curl http://localhost:8000/health
```

## Common Issues

### Pods Pending
- Check PVC status: `kubectl get pvc -n ml-platform`
- Ensure storage class exists: `kubectl get storageclass`

### ImagePullBackOff
- Verify image names in values.yaml
- Check imagePullSecrets if using private registry

### CrashLoopBackOff
- Check logs: `kubectl logs -n ml-platform <pod-name>`
- Verify secrets are created correctly
- Check database connectivity

### Ingress Not Working
- Verify NGINX ingress controller is running
- Check ingress events: `kubectl describe ingress -n ml-platform`
- Verify DNS points to ingress IP

## Next Steps

1. Upload your first model via the UI
2. Test inference endpoints
3. Configure monitoring (see main README.md)
4. Set up CI/CD pipeline
5. Configure backups for PostgreSQL

## Cleanup

```bash
# Uninstall release
helm uninstall ml-platform -n ml-platform

# Delete PVCs (optional)
kubectl delete pvc -n ml-platform --all

# Delete namespace
kubectl delete namespace ml-platform
```

## Support

For detailed documentation, see [README.md](./README.md)
