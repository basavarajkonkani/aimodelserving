# Secrets Management Guide

This document describes how to manage sensitive configuration and credentials in the AI Model Serving System.

## Overview

The system supports two methods for managing secrets:

1. **Environment Variables** (Development/Testing)
2. **AWS Secrets Manager** (Production)

The system automatically detects which method to use based on the presence of the `AWS_REGION` environment variable.

## Development Setup (Environment Variables)

For local development, secrets are stored in environment variables or a `.env` file.

### Required Secrets

Create a `.env` file in the `backend/` directory:

```bash
# Database credentials
DATABASE_URL=postgresql://user:password@localhost:5432/mlserving

# JWT authentication
JWT_SECRET=your-secret-key-change-in-production
JWT_ALGORITHM=HS256

# OAuth (optional)
OAUTH_ENABLED=false
OAUTH_CLIENT_ID=your-oauth-client-id
OAUTH_CLIENT_SECRET=your-oauth-client-secret

# AWS credentials (for S3 storage)
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
S3_BUCKET_NAME=your-bucket-name

# Redis
REDIS_URL=redis://localhost:6379
```

### Security Best Practices for Development

- Never commit `.env` files to version control
- Use different secrets for each environment
- Rotate secrets regularly
- Use strong, randomly generated secrets

## Production Setup (AWS Secrets Manager)

For production deployments, use AWS Secrets Manager to store sensitive configuration.

### Creating Secrets in AWS

#### 1. Database Credentials

```bash
aws secretsmanager create-secret \
  --name prod/mlplatform/database \
  --description "Database credentials for ML Platform" \
  --secret-string '{
    "username": "mlplatform_user",
    "password": "STRONG_RANDOM_PASSWORD",
    "host": "mlplatform-db.cluster-xxxxx.us-east-1.rds.amazonaws.com",
    "port": "5432",
    "database": "mlserving"
  }' \
  --region us-east-1
```

#### 2. JWT Secret

```bash
aws secretsmanager create-secret \
  --name prod/mlplatform/jwt \
  --description "JWT authentication secret" \
  --secret-string '{
    "secret": "STRONG_RANDOM_SECRET_KEY",
    "algorithm": "HS256"
  }' \
  --region us-east-1
```

#### 3. OAuth Credentials

```bash
aws secretsmanager create-secret \
  --name prod/mlplatform/oauth \
  --description "OAuth provider credentials" \
  --secret-string '{
    "client_id": "your-oauth-client-id",
    "client_secret": "your-oauth-client-secret"
  }' \
  --region us-east-1
```

#### 4. AWS Credentials (for S3)

```bash
aws secretsmanager create-secret \
  --name prod/mlplatform/aws \
  --description "AWS credentials for S3 storage" \
  --secret-string '{
    "access_key_id": "AKIAIOSFODNN7EXAMPLE",
    "secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
    "s3_bucket": "mlplatform-models-prod"
  }' \
  --region us-east-1
```

### IAM Permissions

The application needs the following IAM permissions to access secrets:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue",
        "secretsmanager:DescribeSecret"
      ],
      "Resource": [
        "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:prod/mlplatform/*"
      ]
    }
  ]
}
```

Attach this policy to the IAM role used by your EKS pods or EC2 instances.

### Using Secrets in Code

```python
from app.utils.secrets_manager import get_secrets_manager

# Get secrets manager instance
secrets_mgr = get_secrets_manager()

# Retrieve database credentials
db_secret = secrets_mgr.get_secret('prod/mlplatform/database')
database_url = secrets_mgr.get_database_url()

# Retrieve JWT secret
jwt_secret = secrets_mgr.get_secret('prod/mlplatform/jwt')

# Retrieve OAuth credentials
oauth_secret = secrets_mgr.get_secret('prod/mlplatform/oauth')
```

## Kubernetes Secrets

For Kubernetes deployments, secrets are managed through Helm values and Kubernetes Secret resources.

### Creating Secrets with Helm

Update `values.yaml` or use `--set` flags:

```yaml
secrets:
  jwtSecret: "your-jwt-secret"
  oauthClientId: "your-oauth-client-id"
  oauthClientSecret: "your-oauth-client-secret"
  awsAccessKeyId: "your-aws-access-key"
  awsSecretAccessKey: "your-aws-secret-key"
  s3BucketName: "your-s3-bucket"

postgresql:
  auth:
    password: "your-postgres-password"

redis:
  auth:
    password: "your-redis-password"
```

Or use command-line flags:

```bash
helm install ml-platform ./helm \
  --set secrets.jwtSecret="$(openssl rand -base64 32)" \
  --set postgresql.auth.password="$(openssl rand -base64 32)" \
  --set redis.auth.password="$(openssl rand -base64 32)"
```

### Using External Secrets Operator

For better security, use the [External Secrets Operator](https://external-secrets.io/) to sync secrets from AWS Secrets Manager to Kubernetes:

```yaml
apiVersion: external-secrets.io/v1beta1
kind: SecretStore
metadata:
  name: aws-secrets-manager
spec:
  provider:
    aws:
      service: SecretsManager
      region: us-east-1
      auth:
        jwt:
          serviceAccountRef:
            name: ml-platform
---
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: ml-platform-secrets
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: aws-secrets-manager
    kind: SecretStore
  target:
    name: ml-platform-secrets
    creationPolicy: Owner
  data:
    - secretKey: jwt-secret
      remoteRef:
        key: prod/mlplatform/jwt
        property: secret
    - secretKey: oauth-client-id
      remoteRef:
        key: prod/mlplatform/oauth
        property: client_id
    - secretKey: oauth-client-secret
      remoteRef:
        key: prod/mlplatform/oauth
        property: client_secret
```

## Secret Rotation

### Manual Rotation

#### AWS Secrets Manager

```bash
# Update the secret value
aws secretsmanager update-secret \
  --secret-id prod/mlplatform/database \
  --secret-string '{
    "username": "mlplatform_user",
    "password": "NEW_STRONG_PASSWORD",
    "host": "mlplatform-db.cluster-xxxxx.us-east-1.rds.amazonaws.com",
    "port": "5432",
    "database": "mlserving"
  }' \
  --region us-east-1

# Restart the application to pick up new secrets
kubectl rollout restart deployment/backend
```

#### Kubernetes Secrets

```bash
# Update the secret
kubectl create secret generic ml-platform-secrets \
  --from-literal=jwt-secret="NEW_SECRET" \
  --dry-run=client -o yaml | kubectl apply -f -

# Restart the application
kubectl rollout restart deployment/backend
```

### Automated Rotation

For database credentials, use AWS Secrets Manager automatic rotation:

```bash
aws secretsmanager rotate-secret \
  --secret-id prod/mlplatform/database \
  --rotation-lambda-arn arn:aws:lambda:us-east-1:ACCOUNT_ID:function:SecretsManagerRotation \
  --rotation-rules AutomaticallyAfterDays=30 \
  --region us-east-1
```

### Programmatic Rotation

Use the secrets manager API:

```python
from app.utils.secrets_manager import get_secrets_manager

secrets_mgr = get_secrets_manager()

# Rotate a secret
new_value = {
    "username": "mlplatform_user",
    "password": "NEW_GENERATED_PASSWORD",
    "host": "mlplatform-db.cluster-xxxxx.us-east-1.rds.amazonaws.com",
    "port": "5432",
    "database": "mlserving"
}

secrets_mgr.rotate_secret('prod/mlplatform/database', new_value)
```

## Security Checklist

- [ ] All secrets are stored in AWS Secrets Manager or Kubernetes Secrets (not in code)
- [ ] No hardcoded credentials in source code or configuration files
- [ ] `.env` files are in `.gitignore`
- [ ] IAM roles have least-privilege access to secrets
- [ ] Secrets are rotated regularly (at least every 90 days)
- [ ] Different secrets are used for each environment (dev, staging, prod)
- [ ] Secrets are encrypted at rest and in transit
- [ ] Access to secrets is logged and monitored
- [ ] Service accounts use IAM roles (not access keys) when possible

## Troubleshooting

### Secret Not Found

```
Exception: Secret not found: prod/mlplatform/database
```

**Solution**: Verify the secret exists in AWS Secrets Manager:

```bash
aws secretsmanager describe-secret \
  --secret-id prod/mlplatform/database \
  --region us-east-1
```

### Permission Denied

```
Exception: Failed to retrieve secret: AccessDeniedException
```

**Solution**: Verify IAM permissions:

```bash
aws iam get-role-policy \
  --role-name ml-platform-role \
  --policy-name SecretsManagerAccess
```

### Decryption Failure

```
Exception: Failed to decrypt secret
```

**Solution**: Verify KMS key permissions and that the key is enabled.

## References

- [AWS Secrets Manager Documentation](https://docs.aws.amazon.com/secretsmanager/)
- [Kubernetes Secrets](https://kubernetes.io/docs/concepts/configuration/secret/)
- [External Secrets Operator](https://external-secrets.io/)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
