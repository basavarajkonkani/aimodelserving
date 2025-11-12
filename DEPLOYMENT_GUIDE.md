# AI Model Serving Platform - Deployment Guide

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Local Development Deployment](#local-development-deployment)
3. [Kubernetes Deployment with Helm](#kubernetes-deployment-with-helm)
4. [Cloud Platform Configuration](#cloud-platform-configuration)
5. [Troubleshooting](#troubleshooting)

## Prerequisites

### Required Tools

Before deploying the AI Model Serving Platform, ensure you have the following tools installed:

#### For Local Development
- **Docker** (v20.10+): Container runtime
  ```bash
  docker --version
  ```
- **Docker Compose** (v2.0+): Multi-container orchestration
  ```bash
  docker-compose --version
  ```

#### For Kubernetes Deployment
- **kubectl** (v1.24+): Kubernetes command-line tool
  ```bash
  kubectl version --client
  ```
- **Helm** (v3.10+): Kubernetes package manager
  ```bash
  helm version
  ```

#### For Cloud Deployments

**AWS**
- **AWS CLI** (v2.0+)
  ```bash
  aws --version
  aws configure  # Set up credentials
  ```
- **eksctl** (optional, for EKS cluster management)
  ```bash
  eksctl version
  ```

**GCP**
- **gcloud CLI**
  ```bash
  gcloud version
  gcloud auth login
  gcloud config set project YOUR_PROJECT_ID
  ```

**Azure**
- **Azure CLI**
  ```bash
  az --version
  az login
  ```

### System Requirements

**Minimum Requirements (Local Development)**
- CPU: 4 cores
- RAM: 8 GB
- Disk: 50 GB free space

**Recommended Requirements (Production)**
- CPU: 16+ cores per node
- RAM: 32+ GB per node
- Disk: 200+ GB SSD storage
- GPU: NVIDIA GPU with CUDA 11.8+ (for GPU-accelerated models)

---

## Local Development Deployment

### Step 1: Clone the Repository

```bash
git clone https://github.com/your-org/ai-model-serving.git
cd ai-model-serving
```

### Step 2: Configure Environment Variables

Create environment files from templates:

```bash
cp .env.example .env
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Edit `.env` with your configuration:

```bash
# Database Configuration
POSTGRES_USER=mlserving
POSTGRES_PASSWORD=your_secure_password
POSTGRES_DB=mlserving

# JWT Configuration
JWT_SECRET=your_jwt_secret_key_min_32_chars
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24

# Storage Configuration
STORAGE_TYPE=local  # or 's3' for production
STORAGE_PATH=/data/models

# Redis Configuration
REDIS_HOST=redis
REDIS_PORT=6379

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
```

Edit `backend/.env`:

```bash
DATABASE_URL=postgresql://mlserving:your_secure_password@db:5432/mlserving
REDIS_URL=redis://redis:6379/0
STORAGE_TYPE=local
JWT_SECRET=your_jwt_secret_key_min_32_chars
```

Edit `frontend/.env`:

```bash
VITE_API_URL=http://localhost:8000
```

### Step 3: Build and Start Services

```bash
# Build all Docker images
docker-compose build

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f
```

### Step 4: Initialize the Database

```bash
# Run database migrations
docker-compose exec backend alembic upgrade head

# Create default admin user
docker-compose exec backend python create_admin.py
```

Default admin credentials:
- Username: `admin`
- Password: `admin123` (change immediately after first login)

### Step 5: Verify Deployment

Check service health:

```bash
# Check all services are running
docker-compose ps

# Test backend API
curl http://localhost:8000/health

# Test frontend
curl http://localhost:3000
```

Access the application:
- **Frontend Dashboard**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Prometheus**: http://localhost:9090

### Step 6: Upload Your First Model

Using the dashboard:
1. Login with admin credentials
2. Click "Upload Model" button
3. Fill in model metadata (name, framework, version)
4. Select your model file (.pkl, .pt, .h5)
5. Click "Upload"

Using the API:
```bash
curl -X POST http://localhost:8000/api/models \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -F "name=text_classifier" \
  -F "framework=pytorch" \
  -F "version=1.0.0" \
  -F "file=@model.pt"
```

### Stopping Services

```bash
# Stop all services
docker-compose down

# Stop and remove volumes (WARNING: deletes all data)
docker-compose down -v
```

---

## Kubernetes Deployment with Helm

### Step 1: Prepare Kubernetes Cluster

Ensure you have a running Kubernetes cluster and kubectl is configured:

```bash
# Verify cluster connection
kubectl cluster-info
kubectl get nodes
```

### Step 2: Create Namespace

```bash
kubectl create namespace ml-platform
kubectl config set-context --current --namespace=ml-platform
```

### Step 3: Configure Secrets

Create a secrets file `secrets.yaml`:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: ml-platform-secrets
  namespace: ml-platform
type: Opaque
stringData:
  database-url: "postgresql://mlserving:YOUR_PASSWORD@postgresql:5432/mlserving"
  jwt-secret: "YOUR_JWT_SECRET_MIN_32_CHARS"
  oauth-client-id: "YOUR_OAUTH_CLIENT_ID"
  oauth-client-secret: "YOUR_OAUTH_CLIENT_SECRET"
```

Apply secrets:

```bash
kubectl apply -f secrets.yaml
```

### Step 4: Configure Helm Values

Create a custom values file `values-custom.yaml`:

```yaml
# Global configuration
global:
  domain: mlplatform.example.com
  environment: production

# Backend configuration
backend:
  replicaCount: 3
  image:
    repository: your-registry/ml-platform-backend
    tag: "1.0.0"
  resources:
    requests:
      cpu: "1000m"
      memory: "2Gi"
    limits:
      cpu: "2000m"
      memory: "4Gi"
  autoscaling:
    enabled: true
    minReplicas: 3
    maxReplicas: 10
    targetCPUUtilizationPercentage: 70

# Frontend configuration
frontend:
  replicaCount: 2
  image:
    repository: your-registry/ml-platform-frontend
    tag: "1.0.0"

# Database configuration
postgresql:
  enabled: true
  persistence:
    enabled: true
    size: 100Gi
    storageClass: "gp3"  # AWS EBS gp3

# Redis configuration
redis:
  enabled: true
  persistence:
    enabled: true
    size: 10Gi

# Ingress configuration
ingress:
  enabled: true
  className: nginx
  tls:
    enabled: true
    secretName: ml-platform-tls
  annotations:
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/ssl-redirect: "true"

# Observability
observability:
  enabled: true
  prometheus:
    retention: 30d
    storageSize: 50Gi
  grafana:
    adminPassword: "YOUR_SECURE_PASSWORD"
  loki:
    retention: 30d
    storageSize: 100Gi
```

### Step 5: Install Helm Chart

```bash
# Add Helm repository (if using external chart)
helm repo add ml-platform https://charts.mlplatform.io
helm repo update

# Install from local chart
cd helm
helm install ml-platform . \
  --namespace ml-platform \
  --values values-custom.yaml \
  --create-namespace

# Or install from repository
helm install ml-platform ml-platform/ml-platform \
  --namespace ml-platform \
  --values values-custom.yaml
```

### Step 6: Verify Deployment

```bash
# Check all pods are running
kubectl get pods -n ml-platform

# Check services
kubectl get svc -n ml-platform

# Check ingress
kubectl get ingress -n ml-platform

# View deployment status
helm status ml-platform -n ml-platform
```

### Step 7: Initialize Database

```bash
# Get backend pod name
BACKEND_POD=$(kubectl get pods -n ml-platform -l app=backend -o jsonpath='{.items[0].metadata.name}')

# Run migrations
kubectl exec -n ml-platform $BACKEND_POD -- alembic upgrade head

# Create admin user
kubectl exec -n ml-platform $BACKEND_POD -- python create_admin.py
```

### Step 8: Access the Application

Get the ingress URL:

```bash
kubectl get ingress -n ml-platform
```

Access via:
- **Application**: https://mlplatform.example.com
- **API**: https://api.mlplatform.example.com
- **Grafana**: https://grafana.mlplatform.example.com

### Upgrading the Deployment

```bash
# Update values or image tags
helm upgrade ml-platform . \
  --namespace ml-platform \
  --values values-custom.yaml \
  --reuse-values

# View upgrade history
helm history ml-platform -n ml-platform
```

### Uninstalling

```bash
# Uninstall the release
helm uninstall ml-platform -n ml-platform

# Delete namespace (WARNING: deletes all data)
kubectl delete namespace ml-platform
```

---

## Cloud Platform Configuration

### AWS Deployment

#### Prerequisites

1. **Create EKS Cluster**

```bash
eksctl create cluster \
  --name ml-platform-cluster \
  --region us-east-1 \
  --nodegroup-name standard-workers \
  --node-type m5.xlarge \
  --nodes 3 \
  --nodes-min 3 \
  --nodes-max 10 \
  --managed
```

2. **Configure kubectl**

```bash
aws eks update-kubeconfig --name ml-platform-cluster --region us-east-1
```

3. **Install AWS Load Balancer Controller**

```bash
helm repo add eks https://aws.github.io/eks-charts
helm install aws-load-balancer-controller eks/aws-load-balancer-controller \
  -n kube-system \
  --set clusterName=ml-platform-cluster
```

4. **Install cert-manager**

```bash
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml
```

#### Storage Configuration

**S3 for Model Artifacts**

Update `values-aws.yaml`:

```yaml
backend:
  env:
    - name: STORAGE_TYPE
      value: "s3"
    - name: AWS_S3_BUCKET
      value: "ml-platform-models-prod"
    - name: AWS_REGION
      value: "us-east-1"
  
  serviceAccount:
    create: true
    annotations:
      eks.amazonaws.com/role-arn: arn:aws:iam::ACCOUNT_ID:role/ml-platform-s3-access

postgresql:
  enabled: false  # Use RDS instead

externalDatabase:
  host: ml-platform-db.xxxxx.us-east-1.rds.amazonaws.com
  port: 5432
  database: mlserving
  existingSecret: rds-credentials
```

**Create IAM Role for S3 Access**

```bash
# Create IAM policy
cat > s3-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject",
        "s3:DeleteObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::ml-platform-models-prod",
        "arn:aws:s3:::ml-platform-models-prod/*"
      ]
    }
  ]
}
EOF

aws iam create-policy \
  --policy-name MLPlatformS3Access \
  --policy-document file://s3-policy.json
```

**Create RDS PostgreSQL Instance**

```bash
aws rds create-db-instance \
  --db-instance-identifier ml-platform-db \
  --db-instance-class db.t3.large \
  --engine postgres \
  --engine-version 15.3 \
  --master-username mlserving \
  --master-user-password YOUR_SECURE_PASSWORD \
  --allocated-storage 100 \
  --storage-type gp3 \
  --vpc-security-group-ids sg-xxxxx \
  --db-subnet-group-name ml-platform-subnet-group \
  --backup-retention-period 7 \
  --multi-az
```

#### Deploy to AWS

```bash
helm install ml-platform ./helm \
  --namespace ml-platform \
  --values helm/values-aws.yaml \
  --create-namespace
```

---

### GCP Deployment

#### Prerequisites

1. **Create GKE Cluster**

```bash
gcloud container clusters create ml-platform-cluster \
  --region us-central1 \
  --machine-type n1-standard-4 \
  --num-nodes 3 \
  --enable-autoscaling \
  --min-nodes 3 \
  --max-nodes 10 \
  --enable-autorepair \
  --enable-autoupgrade
```

2. **Configure kubectl**

```bash
gcloud container clusters get-credentials ml-platform-cluster --region us-central1
```

3. **Install Ingress Controller**

```bash
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.8.1/deploy/static/provider/cloud/deploy.yaml
```

#### Storage Configuration

**Cloud Storage for Model Artifacts**

Update `values-gcp.yaml`:

```yaml
backend:
  env:
    - name: STORAGE_TYPE
      value: "gcs"
    - name: GCS_BUCKET
      value: "ml-platform-models-prod"
    - name: GCP_PROJECT
      value: "your-project-id"
  
  serviceAccount:
    create: true
    annotations:
      iam.gke.io/gcp-service-account: ml-platform-sa@your-project-id.iam.gserviceaccount.com

postgresql:
  enabled: false

externalDatabase:
  host: 10.x.x.x  # Cloud SQL private IP
  port: 5432
  database: mlserving
  existingSecret: cloudsql-credentials
```

**Create Cloud SQL Instance**

```bash
gcloud sql instances create ml-platform-db \
  --database-version=POSTGRES_15 \
  --tier=db-n1-standard-2 \
  --region=us-central1 \
  --storage-size=100GB \
  --storage-type=SSD \
  --backup \
  --availability-type=REGIONAL
```

#### Deploy to GCP

```bash
helm install ml-platform ./helm \
  --namespace ml-platform \
  --values helm/values-gcp.yaml \
  --create-namespace
```

---

### Azure Deployment

#### Prerequisites

1. **Create AKS Cluster**

```bash
az aks create \
  --resource-group ml-platform-rg \
  --name ml-platform-cluster \
  --node-count 3 \
  --node-vm-size Standard_D4s_v3 \
  --enable-cluster-autoscaler \
  --min-count 3 \
  --max-count 10 \
  --enable-managed-identity \
  --generate-ssh-keys
```

2. **Configure kubectl**

```bash
az aks get-credentials --resource-group ml-platform-rg --name ml-platform-cluster
```

3. **Install Ingress Controller**

```bash
helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
helm install ingress-nginx ingress-nginx/ingress-nginx \
  --namespace ingress-nginx \
  --create-namespace
```

#### Storage Configuration

**Azure Blob Storage for Model Artifacts**

Update `values-azure.yaml`:

```yaml
backend:
  env:
    - name: STORAGE_TYPE
      value: "azure"
    - name: AZURE_STORAGE_ACCOUNT
      value: "mlplatformstorage"
    - name: AZURE_STORAGE_CONTAINER
      value: "models"
  
  serviceAccount:
    create: true

postgresql:
  enabled: false

externalDatabase:
  host: ml-platform-db.postgres.database.azure.com
  port: 5432
  database: mlserving
  existingSecret: azure-db-credentials
```

**Create Azure Database for PostgreSQL**

```bash
az postgres flexible-server create \
  --resource-group ml-platform-rg \
  --name ml-platform-db \
  --location eastus \
  --admin-user mlserving \
  --admin-password YOUR_SECURE_PASSWORD \
  --sku-name Standard_D4s_v3 \
  --tier GeneralPurpose \
  --storage-size 128 \
  --version 15 \
  --high-availability Enabled
```

#### Deploy to Azure

```bash
helm install ml-platform ./helm \
  --namespace ml-platform \
  --values helm/values-azure.yaml \
  --create-namespace
```

---

## Troubleshooting

### Common Issues and Solutions

#### Issue 1: Pods Not Starting

**Symptoms**: Pods stuck in `Pending` or `CrashLoopBackOff` state

**Diagnosis**:
```bash
kubectl get pods -n ml-platform
kubectl describe pod <pod-name> -n ml-platform
kubectl logs <pod-name> -n ml-platform
```

**Solutions**:

1. **Insufficient Resources**
   ```bash
   # Check node resources
   kubectl top nodes
   kubectl describe nodes
   
   # Solution: Scale cluster or reduce resource requests
   ```

2. **Image Pull Errors**
   ```bash
   # Check image pull secrets
   kubectl get secrets -n ml-platform
   
   # Create image pull secret
   kubectl create secret docker-registry regcred \
     --docker-server=your-registry.io \
     --docker-username=your-username \
     --docker-password=your-password \
     -n ml-platform
   ```

3. **Configuration Errors**
   ```bash
   # Check ConfigMaps and Secrets
   kubectl get configmap -n ml-platform
   kubectl get secrets -n ml-platform
   
   # Verify environment variables
   kubectl exec <pod-name> -n ml-platform -- env
   ```

#### Issue 2: Database Connection Failures

**Symptoms**: Backend pods failing with database connection errors

**Diagnosis**:
```bash
kubectl logs -l app=backend -n ml-platform | grep -i "database\|connection"
```

**Solutions**:

1. **Check Database Credentials**
   ```bash
   kubectl get secret ml-platform-secrets -n ml-platform -o yaml
   
   # Decode and verify
   echo "encoded-value" | base64 -d
   ```

2. **Verify Database Service**
   ```bash
   kubectl get svc postgresql -n ml-platform
   kubectl exec -it <backend-pod> -n ml-platform -- nc -zv postgresql 5432
   ```

3. **Run Migrations**
   ```bash
   kubectl exec -it <backend-pod> -n ml-platform -- alembic upgrade head
   ```

#### Issue 3: Ingress Not Working

**Symptoms**: Cannot access application via domain name

**Diagnosis**:
```bash
kubectl get ingress -n ml-platform
kubectl describe ingress ml-platform-ingress -n ml-platform
```

**Solutions**:

1. **Check Ingress Controller**
   ```bash
   kubectl get pods -n ingress-nginx
   kubectl logs -n ingress-nginx -l app.kubernetes.io/component=controller
   ```

2. **Verify DNS Configuration**
   ```bash
   nslookup mlplatform.example.com
   dig mlplatform.example.com
   ```

3. **Check TLS Certificate**
   ```bash
   kubectl get certificate -n ml-platform
   kubectl describe certificate ml-platform-tls -n ml-platform
   ```

#### Issue 4: High Memory Usage

**Symptoms**: Pods being OOMKilled or high memory consumption

**Diagnosis**:
```bash
kubectl top pods -n ml-platform
kubectl describe pod <pod-name> -n ml-platform | grep -A 5 "Limits\|Requests"
```

**Solutions**:

1. **Increase Memory Limits**
   ```yaml
   # In values.yaml
   backend:
     resources:
       limits:
         memory: "8Gi"  # Increase from 4Gi
   ```

2. **Enable Horizontal Pod Autoscaling**
   ```bash
   kubectl get hpa -n ml-platform
   ```

3. **Check for Memory Leaks**
   ```bash
   kubectl exec -it <pod-name> -n ml-platform -- python -m memory_profiler app/main.py
   ```

#### Issue 5: Model Inference Timeouts

**Symptoms**: Inference requests timing out or taking too long

**Diagnosis**:
```bash
kubectl logs -l app=bentoml -n ml-platform | grep -i "timeout\|latency"
```

**Solutions**:

1. **Increase Timeout Values**
   ```yaml
   # In BentoML service configuration
   traffic:
     timeout: 120  # Increase from 60 seconds
   ```

2. **Enable Model Caching**
   ```python
   # Verify model cache is enabled
   kubectl exec <bentoml-pod> -n ml-platform -- env | grep CACHE
   ```

3. **Scale BentoML Pods**
   ```bash
   kubectl scale deployment bentoml-service -n ml-platform --replicas=5
   ```

#### Issue 6: Certificate Issues

**Symptoms**: TLS certificate not being issued or expired

**Diagnosis**:
```bash
kubectl get certificate -n ml-platform
kubectl describe certificate ml-platform-tls -n ml-platform
kubectl logs -n cert-manager -l app=cert-manager
```

**Solutions**:

1. **Check ClusterIssuer**
   ```bash
   kubectl get clusterissuer
   kubectl describe clusterissuer letsencrypt-prod
   ```

2. **Manually Trigger Certificate Renewal**
   ```bash
   kubectl delete certificate ml-platform-tls -n ml-platform
   # Certificate will be recreated automatically
   ```

3. **Verify DNS Challenge**
   ```bash
   kubectl get challenges -n ml-platform
   kubectl describe challenge <challenge-name> -n ml-platform
   ```

### Getting Help

If you encounter issues not covered here:

1. **Check Logs**: Always start with pod logs
   ```bash
   kubectl logs <pod-name> -n ml-platform --previous  # For crashed pods
   ```

2. **Check Events**: Kubernetes events often provide clues
   ```bash
   kubectl get events -n ml-platform --sort-by='.lastTimestamp'
   ```

3. **Enable Debug Logging**: Set log level to DEBUG
   ```yaml
   backend:
     env:
       - name: LOG_LEVEL
         value: "DEBUG"
   ```

4. **Community Support**:
   - GitHub Issues: https://github.com/your-org/ai-model-serving/issues
   - Slack Channel: #ml-platform-support
   - Documentation: https://docs.mlplatform.io

### Health Check Commands

Quick commands to verify system health:

```bash
# Check all pods
kubectl get pods -n ml-platform -o wide

# Check resource usage
kubectl top pods -n ml-platform
kubectl top nodes

# Check service endpoints
kubectl get endpoints -n ml-platform

# Test backend health
kubectl exec -it <backend-pod> -n ml-platform -- curl http://localhost:8000/health

# Check database connectivity
kubectl exec -it <backend-pod> -n ml-platform -- python -c "from app.database import engine; engine.connect()"

# Verify Redis connectivity
kubectl exec -it <backend-pod> -n ml-platform -- redis-cli -h redis ping
```
