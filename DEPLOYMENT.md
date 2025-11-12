# AI Model Serving System - Deployment Guide

This guide provides comprehensive instructions for deploying the AI Model Serving System in various environments.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Local Development Deployment](#local-development-deployment)
- [Production Deployment](#production-deployment)
- [AWS Deployment](#aws-deployment)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)

## Prerequisites

### Required Software

- **Docker**: Version 20.10 or higher
- **Docker Compose**: Version 2.0 or higher
- **Git**: For cloning the repository

### System Requirements

- **CPU**: 4 cores minimum (8 cores recommended)
- **RAM**: 8GB minimum (16GB recommended)
- **Disk**: 50GB minimum (100GB recommended for model storage)
- **OS**: Linux, macOS, or Windows with WSL2

## Local Development Deployment

### Quick Start

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd ai-model-serving-system
   ```

2. **Run the deployment script**:
   ```bash
   ./deploy.sh
   ```

   The script will:
   - Check for Docker and Docker Compose
   - Create `.env` file from template
   - Build and start all services
   - Run database migrations
   - Create default admin user

3. **Access the application**:
   - Frontend Dashboard: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs
   - Prometheus: http://localhost:9090

4. **Login with default credentials**:
   - Username: `admin`
   - Password: `admin123`

### Manual Deployment

If you prefer manual deployment:

1. **Create environment file**:
   ```bash
   cp .env.example .env
   ```

2. **Edit `.env` file** with your configuration

3. **Start services**:
   ```bash
   docker-compose up -d --build
   ```

4. **Run database migrations**:
   ```bash
   docker exec mlserving_backend alembic upgrade head
   ```

5. **Create admin user**:
   ```bash
   docker exec -it mlserving_backend python create_admin.py
   ```

### Development Mode

For active development with hot-reload:

1. **Start backend in development mode**:
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

2. **Start frontend in development mode**:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

3. **Start supporting services**:
   ```bash
   docker-compose up db redis prometheus
   ```

## Production Deployment

### Docker Compose Production

1. **Create production environment file**:
   ```bash
   cp .env.example .env.production
   ```

2. **Update `.env.production`** with production values:
   ```env
   DATABASE_URL=postgresql://prod_user:secure_password@db:5432/mlserving_prod
   JWT_SECRET=<generate-strong-secret-key>
   STORAGE_TYPE=s3
   S3_BUCKET_NAME=your-production-bucket
   ```

3. **Deploy with production configuration**:
   ```bash
   docker-compose --env-file .env.production up -d --build
   ```

4. **Set up SSL/TLS** using nginx or a reverse proxy

5. **Configure backups** for PostgreSQL database

### Security Considerations

- **Change default passwords** immediately
- **Use strong JWT secret** (generate with `openssl rand -hex 32`)
- **Enable HTTPS** for all external communication
- **Restrict database access** to backend only
- **Use environment-specific secrets** management
- **Enable firewall rules** to restrict access
- **Regular security updates** for all dependencies

## AWS Deployment

### Architecture Overview

```
Internet → ALB (HTTPS) → ECS/EKS Cluster
                          ├── Backend Service
                          ├── Frontend Service
                          └── BentoML Services
                          
Backend connects to:
├── RDS PostgreSQL
├── ElastiCache Redis
└── S3 (Model Storage)
```

### Prerequisites

- AWS Account with appropriate permissions
- AWS CLI configured
- Terraform or CloudFormation (optional)

### Step-by-Step AWS Deployment

#### 1. Create RDS PostgreSQL Database

```bash
aws rds create-db-instance \
  --db-instance-identifier mlserving-db \
  --db-instance-class db.t3.medium \
  --engine postgres \
  --engine-version 15 \
  --master-username admin \
  --master-user-password <secure-password> \
  --allocated-storage 100 \
  --vpc-security-group-ids <security-group-id> \
  --db-subnet-group-name <subnet-group-name>
```

#### 2. Create ElastiCache Redis

```bash
aws elasticache create-cache-cluster \
  --cache-cluster-id mlserving-redis \
  --cache-node-type cache.t3.medium \
  --engine redis \
  --num-cache-nodes 1 \
  --security-group-ids <security-group-id> \
  --cache-subnet-group-name <subnet-group-name>
```

#### 3. Create S3 Bucket

```bash
aws s3 mb s3://mlserving-models-<unique-id>
aws s3api put-bucket-versioning \
  --bucket mlserving-models-<unique-id> \
  --versioning-configuration Status=Enabled
```

#### 4. Create ECR Repositories

```bash
aws ecr create-repository --repository-name mlserving-backend
aws ecr create-repository --repository-name mlserving-frontend
```

#### 5. Build and Push Docker Images

```bash
# Login to ECR
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com

# Build and push backend
cd backend
docker build -t mlserving-backend .
docker tag mlserving-backend:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/mlserving-backend:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/mlserving-backend:latest

# Build and push frontend
cd ../frontend
docker build -t mlserving-frontend .
docker tag mlserving-frontend:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/mlserving-frontend:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/mlserving-frontend:latest
```

#### 6. Create ECS Task Definitions

Create `backend-task-definition.json`:

```json
{
  "family": "mlserving-backend",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "1024",
  "memory": "2048",
  "containerDefinitions": [
    {
      "name": "backend",
      "image": "<account-id>.dkr.ecr.us-east-1.amazonaws.com/mlserving-backend:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "DATABASE_URL",
          "value": "postgresql://admin:<password>@<rds-endpoint>:5432/mlserving"
        },
        {
          "name": "REDIS_URL",
          "value": "redis://<elasticache-endpoint>:6379"
        },
        {
          "name": "STORAGE_TYPE",
          "value": "s3"
        },
        {
          "name": "S3_BUCKET_NAME",
          "value": "mlserving-models-<unique-id>"
        }
      ],
      "secrets": [
        {
          "name": "JWT_SECRET",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:<account-id>:secret:mlserving/jwt-secret"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/mlserving-backend",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

Register the task definition:

```bash
aws ecs register-task-definition --cli-input-json file://backend-task-definition.json
```

#### 7. Create ECS Service

```bash
aws ecs create-service \
  --cluster mlserving-cluster \
  --service-name mlserving-backend \
  --task-definition mlserving-backend \
  --desired-count 2 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[<subnet-ids>],securityGroups=[<security-group-id>],assignPublicIp=ENABLED}" \
  --load-balancers "targetGroupArn=<target-group-arn>,containerName=backend,containerPort=8000"
```

#### 8. Configure Application Load Balancer

- Create ALB with HTTPS listener
- Configure SSL certificate
- Set up target groups for backend and frontend
- Configure health checks

### AWS Configuration Examples

#### IAM Role for ECS Tasks

```json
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
        "arn:aws:s3:::mlserving-models-*/*",
        "arn:aws:s3:::mlserving-models-*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue"
      ],
      "Resource": "arn:aws:secretsmanager:*:*:secret:mlserving/*"
    }
  ]
}
```

## Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://user:password@localhost:5432/mlserving` | Yes |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379` | Yes |
| `JWT_SECRET` | Secret key for JWT tokens | `your-secret-key-change-in-production` | Yes |
| `JWT_ALGORITHM` | JWT signing algorithm | `HS256` | No |
| `JWT_EXPIRATION_HOURS` | Token expiration time | `24` | No |
| `STORAGE_TYPE` | Storage backend type | `local` | Yes |
| `LOCAL_STORAGE_PATH` | Local storage path | `/data/models` | If `STORAGE_TYPE=local` |
| `S3_BUCKET_NAME` | S3 bucket name | - | If `STORAGE_TYPE=s3` |
| `S3_REGION` | AWS region | `us-east-1` | If `STORAGE_TYPE=s3` |
| `MAX_MODEL_SIZE_GB` | Maximum model file size | `5` | No |

### Storage Backend Configuration

#### Local Storage

```env
STORAGE_TYPE=local
LOCAL_STORAGE_PATH=/data/models
```

Ensure the directory exists and has proper permissions:

```bash
mkdir -p /data/models
chmod 755 /data/models
```

#### AWS S3 Storage

```env
STORAGE_TYPE=s3
S3_BUCKET_NAME=your-bucket-name
S3_REGION=us-east-1
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
```

Or use IAM roles (recommended for EC2/ECS):

```env
STORAGE_TYPE=s3
S3_BUCKET_NAME=your-bucket-name
S3_REGION=us-east-1
```

## Troubleshooting

### Common Issues

#### Database Connection Failed

**Symptom**: Backend fails to start with database connection error

**Solution**:
1. Check if database is running: `docker ps | grep mlserving_db`
2. Verify database credentials in `.env`
3. Check database logs: `docker logs mlserving_db`
4. Ensure database is healthy: `docker exec mlserving_db pg_isready -U user -d mlserving`

#### Redis Connection Failed

**Symptom**: Rate limiting not working, backend errors

**Solution**:
1. Check if Redis is running: `docker ps | grep mlserving_redis`
2. Verify Redis URL in `.env`
3. Test connection: `docker exec mlserving_redis redis-cli ping`

#### Model Upload Fails

**Symptom**: 500 error when uploading models

**Solution**:
1. Check storage backend configuration
2. Verify storage path permissions (local) or S3 credentials (S3)
3. Check model file size (max 5GB)
4. Review backend logs: `docker logs mlserving_backend`

#### Frontend Cannot Connect to Backend

**Symptom**: API calls fail from frontend

**Solution**:
1. Verify `VITE_API_URL` in frontend environment
2. Check CORS configuration in backend
3. Ensure backend is running: `curl http://localhost:8000/docs`

#### BentoML Service Fails to Start

**Symptom**: Model activation fails

**Solution**:
1. Check model artifact integrity
2. Verify framework dependencies are installed
3. Check available system resources (CPU, memory)
4. Review BentoML service logs

### Viewing Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker logs -f mlserving_backend
docker logs -f mlserving_frontend
docker logs -f mlserving_db

# Last 100 lines
docker logs --tail 100 mlserving_backend
```

### Restarting Services

```bash
# Restart all services
docker-compose restart

# Restart specific service
docker-compose restart backend

# Rebuild and restart
docker-compose up -d --build backend
```

### Database Migrations

```bash
# Run migrations
docker exec mlserving_backend alembic upgrade head

# Rollback migration
docker exec mlserving_backend alembic downgrade -1

# View migration history
docker exec mlserving_backend alembic history
```

### Backup and Restore

#### Database Backup

```bash
# Create backup
docker exec mlserving_db pg_dump -U user mlserving > backup_$(date +%Y%m%d).sql

# Restore backup
docker exec -i mlserving_db psql -U user mlserving < backup_20231111.sql
```

#### Model Storage Backup

```bash
# Local storage
tar -czf models_backup_$(date +%Y%m%d).tar.gz /data/models

# S3 storage (already versioned)
aws s3 sync s3://mlserving-models-bucket s3://mlserving-models-backup-bucket
```

## Monitoring and Maintenance

### Health Checks

- Backend health: `curl http://localhost:8000/health`
- Database health: `docker exec mlserving_db pg_isready`
- Redis health: `docker exec mlserving_redis redis-cli ping`

### Prometheus Metrics

Access Prometheus at http://localhost:9090

Key metrics to monitor:
- Request latency: `http_request_duration_seconds`
- Request count: `http_requests_total`
- Error rate: `http_requests_total{status=~"5.."}`
- Active models: `active_models_count`

### Log Rotation

Configure log rotation for production:

```bash
# /etc/logrotate.d/mlserving
/var/log/mlserving/*.log {
    daily
    rotate 30
    compress
    delaycompress
    notifempty
    create 0640 root root
    sharedscripts
}
```

## Support

For issues and questions:
- Check the [Troubleshooting](#troubleshooting) section
- Review logs for error messages
- Consult the API documentation at `/docs`
- Open an issue on the project repository

## License

[Your License Here]
