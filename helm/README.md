# ML Platform Helm Chart

This Helm chart deploys the AI Model Serving Platform with BentoML on Kubernetes.

## Prerequisites

- Kubernetes 1.23+
- Helm 3.8+
- kubectl configured to communicate with your cluster
- cert-manager (for TLS certificate management)
- NGINX Ingress Controller

## Installation

### 1. Add Required Dependencies

First, add the Bitnami repository for PostgreSQL and Redis:

```bash
helm repo add bitnami https://charts.bitnami.com/bitnami
helm repo update
```

### 2. Install cert-manager (if not already installed)

```bash
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml
```

### 3. Create Namespace

```bash
kubectl create namespace ml-platform
```

### 4. Configure Values

Copy and customize the values file for your environment:

```bash
# For staging
cp values-staging.yaml my-values.yaml

# For production
cp values-prod.yaml my-values.yaml
```

Edit `my-values.yaml` and update the following critical values:

- `secrets.jwtSecret`: Strong random secret for JWT tokens
- `postgresql.auth.password`: Strong database password
- `redis.auth.password`: Strong Redis password
- `secrets.awsAccessKeyId` and `secrets.awsSecretAccessKey`: AWS credentials (if using S3)
- `secrets.s3BucketName`: S3 bucket name for model storage
- `ingress.hosts`: Your domain names

### 5. Install the Chart

```bash
helm install ml-platform . \
  --namespace ml-platform \
  --values my-values.yaml
```

Or for an upgrade:

```bash
helm upgrade --install ml-platform . \
  --namespace ml-platform \
  --values my-values.yaml
```

## Configuration

### Key Configuration Options

| Parameter | Description | Default |
|-----------|-------------|---------|
| `frontend.replicaCount` | Number of frontend replicas | `2` |
| `backend.replicaCount` | Number of backend replicas | `3` |
| `bentoml.replicaCount` | Number of BentoML replicas | `2` |
| `postgresql.auth.password` | PostgreSQL password | `changeme` |
| `redis.auth.password` | Redis password | `changeme` |
| `secrets.jwtSecret` | JWT secret key | `changeme-jwt-secret-key` |
| `config.storageType` | Storage backend (`s3` or `local`) | `s3` |
| `ingress.enabled` | Enable ingress | `true` |
| `bentoml.gpu.enabled` | Enable GPU support | `false` |

### Environment-Specific Values

#### Staging (`values-staging.yaml`)
- Lower resource limits
- Fewer replicas
- Local storage option
- Debug logging enabled

#### Production (`values-prod.yaml`)
- Higher resource limits
- More replicas for HA
- S3 storage required
- Info-level logging
- GPU support enabled

## Secret Management

### Using kubectl

Create secrets manually before installation:

```bash
kubectl create secret generic ml-platform-secrets \
  --namespace ml-platform \
  --from-literal=postgres-password='your-strong-password' \
  --from-literal=redis-password='your-strong-password' \
  --from-literal=jwt-secret='your-jwt-secret' \
  --from-literal=aws-access-key-id='your-aws-key' \
  --from-literal=aws-secret-access-key='your-aws-secret' \
  --from-literal=s3-bucket-name='your-bucket-name'
```

Then disable secret creation in values:

```yaml
secrets:
  create: false
```

### Using External Secrets Operator

For production environments, use External Secrets Operator to sync secrets from AWS Secrets Manager, HashiCorp Vault, or other secret stores:

```yaml
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: ml-platform-secrets
  namespace: ml-platform
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: aws-secrets-manager
    kind: SecretStore
  target:
    name: ml-platform-secrets
  data:
    - secretKey: postgres-password
      remoteRef:
        key: ml-platform/postgres
        property: password
    - secretKey: jwt-secret
      remoteRef:
        key: ml-platform/jwt
        property: secret
```

## Accessing the Application

After installation, get the ingress address:

```bash
kubectl get ingress -n ml-platform
```

Access the application:
- Frontend: `https://app.mlplatform.com`
- Backend API: `https://api.mlplatform.com`

## Monitoring

### Check Pod Status

```bash
kubectl get pods -n ml-platform
```

### View Logs

```bash
# Backend logs
kubectl logs -n ml-platform -l app.kubernetes.io/component=backend -f

# Frontend logs
kubectl logs -n ml-platform -l app.kubernetes.io/component=frontend -f

# BentoML logs
kubectl logs -n ml-platform -l app.kubernetes.io/component=bentoml -f
```

### Check HPA Status

```bash
kubectl get hpa -n ml-platform
```

## Scaling

### Manual Scaling

```bash
# Scale backend
kubectl scale deployment ml-platform-backend -n ml-platform --replicas=5

# Scale BentoML
kubectl scale deployment ml-platform-bentoml -n ml-platform --replicas=10
```

### Auto-scaling

HPA is enabled by default. Adjust thresholds in values:

```yaml
backend:
  autoscaling:
    minReplicas: 3
    maxReplicas: 10
    targetCPUUtilizationPercentage: 70
    targetMemoryUtilizationPercentage: 80
```

## Upgrading

### Update Chart

```bash
helm upgrade ml-platform . \
  --namespace ml-platform \
  --values my-values.yaml
```

### Rollback

```bash
# List releases
helm history ml-platform -n ml-platform

# Rollback to previous version
helm rollback ml-platform -n ml-platform
```

## Uninstallation

```bash
helm uninstall ml-platform -n ml-platform
```

To also delete PVCs:

```bash
kubectl delete pvc -n ml-platform -l app.kubernetes.io/instance=ml-platform
```

## Troubleshooting

### Pods Not Starting

Check events:
```bash
kubectl describe pod <pod-name> -n ml-platform
```

### Database Connection Issues

Verify PostgreSQL is running:
```bash
kubectl exec -it ml-platform-postgresql-0 -n ml-platform -- psql -U mlplatform -d mlserving
```

### Ingress Not Working

Check ingress controller:
```bash
kubectl get pods -n ingress-nginx
kubectl logs -n ingress-nginx -l app.kubernetes.io/component=controller
```

### Certificate Issues

Check cert-manager:
```bash
kubectl get certificate -n ml-platform
kubectl describe certificate ml-platform-tls -n ml-platform
```

## GPU Support

To enable GPU support for BentoML:

1. Ensure your cluster has GPU nodes with NVIDIA drivers installed
2. Install NVIDIA device plugin:
   ```bash
   kubectl apply -f https://raw.githubusercontent.com/NVIDIA/k8s-device-plugin/v0.14.0/nvidia-device-plugin.yml
   ```

3. Enable GPU in values:
   ```yaml
   bentoml:
     gpu:
       enabled: true
       nodeSelector:
         accelerator: nvidia-tesla-t4
   ```

## Advanced Configuration

### Using External Database

To use an external PostgreSQL database:

```yaml
postgresql:
  enabled: false
  external: true

config:
  databaseHost: "external-postgres.example.com"
  databasePort: 5432
```

### Using External Redis

```yaml
redis:
  enabled: false
  external: true

config:
  redisHost: "external-redis.example.com"
  redisPort: 6379
```

### Custom Storage Class

```yaml
global:
  storageClass: "fast-ssd"
```

## Support

For issues and questions:
- GitHub Issues: https://github.com/your-org/ml-platform/issues
- Documentation: https://docs.mlplatform.com
- Email: support@mlplatform.com
