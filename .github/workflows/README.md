# CI/CD Pipeline Documentation

This directory contains GitHub Actions workflows for the AI Model Serving Platform's CI/CD pipeline.

## Workflows Overview

### 1. CI Pipeline (`ci.yml`)

**Trigger**: Push to `main` or `develop` branches, Pull Requests

**Purpose**: Continuous Integration - validates code quality, runs tests, and builds Docker images

**Jobs**:
- **lint-backend**: Runs flake8, black, and isort on Python code
- **lint-frontend**: Runs ESLint and Prettier on TypeScript/React code
- **test-backend**: Executes pytest with 80% coverage requirement
- **test-frontend**: Runs Jest tests with 70% coverage requirement
- **build-backend**: Builds backend Docker image for multiple platforms
- **build-frontend**: Builds frontend Docker image for multiple platforms
- **build-bentoml**: Builds BentoML service Docker image
- **security-scan-code**: Runs CodeQL and Bandit for static code analysis
- **security-scan-dependencies**: Scans dependencies with Trivy
- **security-scan-images**: Scans Docker images for vulnerabilities

**Key Features**:
- Multi-platform builds (linux/amd64, linux/arm64)
- Comprehensive security scanning
- Coverage reporting to Codecov
- Build caching for faster execution
- Fails on critical vulnerabilities

### 2. Staging Deployment (`cd-staging.yml`)

**Trigger**: Push to `main` branch, Manual workflow dispatch

**Purpose**: Automated deployment to staging environment

**Jobs**:
- **push-images**: Builds and pushes Docker images to container registry
- **deploy-staging**: Deploys to Kubernetes staging cluster using Helm
- **smoke-tests**: Validates deployment with health checks
- **notify**: Sends deployment notifications via Slack/Email

**Key Features**:
- Automatic deployment on main branch updates
- Health endpoint validation
- Database connectivity checks
- Slack and email notifications
- 10-minute deployment timeout

**Required Secrets**:
- `STAGING_KUBECONFIG`: Base64-encoded kubeconfig for staging cluster
- `SLACK_WEBHOOK_URL`: Slack webhook for notifications (optional)
- `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USERNAME`, `MAIL_PASSWORD`: Email notification settings (optional)

### 3. Production Deployment (`cd-production.yml`)

**Trigger**: Manual workflow dispatch only

**Purpose**: Controlled production deployment with approval gates

**Jobs**:
- **validate-staging**: Runs load tests against staging before production deployment
- **push-production-images**: Builds and pushes production-tagged images
- **deploy-production-blue-green**: Blue-green deployment strategy
- **deploy-production-rolling**: Rolling update deployment strategy
- **post-deployment-tests**: Validates production deployment
- **notify-production**: Sends production deployment notifications

**Deployment Strategies**:

1. **Blue-Green Deployment**:
   - Deploys to inactive environment (blue or green)
   - Runs smoke tests on new environment
   - Switches traffic to new environment
   - Monitors for 5 minutes
   - Automatic rollback on failure

2. **Rolling Update**:
   - Gradually replaces pods with new version
   - Maintains availability during deployment
   - Monitors health for 5 minutes
   - Automatic rollback on failure

**Key Features**:
- Manual approval required (GitHub environment protection)
- Performance validation against baseline (20% degradation threshold)
- Automatic rollback within 5 minutes on failure
- Version verification post-deployment
- Comprehensive monitoring and notifications

**Required Secrets**:
- `PRODUCTION_KUBECONFIG`: Base64-encoded kubeconfig for production cluster
- `STAGING_JWT_TOKEN`: JWT token for staging load tests
- `K6_CLOUD_TOKEN`: k6 cloud token (optional)

**Usage**:
```bash
# Trigger production deployment
gh workflow run cd-production.yml \
  -f version=v1.2.3 \
  -f deployment_strategy=blue-green
```

### 4. Load Testing (`load-test.yml`)

**Trigger**: Manual workflow dispatch, Scheduled (daily at 2 AM UTC)

**Purpose**: Performance validation and regression testing

**Jobs**:
- **load-test**: Executes k6 load tests
- **analyze-results**: Generates performance reports
- **compare-baseline**: Compares against baseline metrics
- **notify-results**: Sends test result notifications

**Test Configuration**:
- Default: 1000 concurrent users for 5 minutes
- Customizable via workflow inputs
- Scheduled runs target staging environment

**Performance Thresholds**:
- P95 Latency: < 500ms
- Error Rate: < 1%
- Throughput: > 500 requests/second
- Degradation Threshold: 20% from baseline

**Key Features**:
- Automated baseline comparison
- Performance regression detection
- Detailed metrics reporting
- Integration with CD pipeline
- Blocks deployment on performance degradation

**Usage**:
```bash
# Run load test against staging
gh workflow run load-test.yml \
  -f target_environment=staging \
  -f duration=10 \
  -f concurrent_users=2000

# Run load test against production
gh workflow run load-test.yml \
  -f target_environment=production \
  -f duration=5 \
  -f concurrent_users=1000
```

## Setup Instructions

### 1. Configure Secrets

Add the following secrets to your GitHub repository:

**Required**:
- `STAGING_KUBECONFIG`: Staging Kubernetes cluster configuration
- `PRODUCTION_KUBECONFIG`: Production Kubernetes cluster configuration
- `STAGING_JWT_TOKEN`: JWT token for staging API access
- `PRODUCTION_JWT_TOKEN`: JWT token for production API access

**Optional**:
- `SLACK_WEBHOOK_URL`: Slack webhook for notifications
- `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USERNAME`, `MAIL_PASSWORD`: Email settings
- `K6_CLOUD_TOKEN`: k6 cloud integration token

### 2. Configure Variables

Add the following variables to your GitHub repository:

- `NOTIFICATION_EMAIL`: Email address for deployment notifications
- `SLACK_WEBHOOK_URL`: Slack webhook URL (can also be a secret)

### 3. Set Up Environments

Create GitHub environments for deployment protection:

1. **staging**: No protection rules (auto-deploy)
2. **production**: 
   - Required reviewers (1-2 approvers)
   - Deployment branch: `main` only
   - Environment URL: https://mlplatform.com

### 4. Configure Container Registry

The workflows use GitHub Container Registry (ghcr.io) by default. To use a different registry:

1. Update the `REGISTRY` environment variable in workflow files
2. Add registry credentials as secrets
3. Update login action in push-images jobs

### 5. Prepare Kubernetes Clusters

Ensure your Kubernetes clusters have:

- Helm 3.13+ installed
- Ingress controller (NGINX recommended)
- Cert-manager for TLS certificates
- Sufficient resources for deployments
- Network policies configured

## Workflow Dependencies

```
CI Pipeline (ci.yml)
    ↓
Staging Deployment (cd-staging.yml)
    ↓
Load Testing (load-test.yml)
    ↓
Production Deployment (cd-production.yml)
```

## Best Practices

1. **Always test in staging first**: Never deploy directly to production without staging validation
2. **Monitor deployments**: Watch logs and metrics during and after deployment
3. **Use blue-green for major changes**: Safer rollback for significant updates
4. **Run load tests regularly**: Catch performance regressions early
5. **Review security scan results**: Address vulnerabilities before deployment
6. **Keep secrets secure**: Rotate credentials regularly
7. **Document changes**: Update this README when modifying workflows

## Troubleshooting

### CI Pipeline Failures

**Linting errors**:
```bash
# Fix Python formatting
cd backend
black app/
isort app/

# Fix JavaScript formatting
cd frontend
npm run lint:fix
npx prettier --write "src/**/*.{ts,tsx}"
```

**Test failures**:
- Check test logs in GitHub Actions
- Run tests locally: `pytest backend/tests/` or `npm test` in frontend
- Ensure test database is accessible

**Security scan failures**:
- Review Trivy and CodeQL reports
- Update vulnerable dependencies
- Apply security patches

### Deployment Failures

**Helm deployment timeout**:
- Check pod status: `kubectl get pods -n ml-platform-staging`
- View pod logs: `kubectl logs <pod-name> -n ml-platform-staging`
- Check resource limits and node capacity

**Smoke test failures**:
- Verify ingress configuration
- Check service endpoints
- Validate DNS resolution
- Review application logs

**Rollback issues**:
- Manual rollback: `helm rollback ml-platform -n ml-platform-production`
- Check previous deployment: `helm history ml-platform -n ml-platform-production`

### Load Test Failures

**Performance degradation**:
- Review application logs for errors
- Check database query performance
- Analyze resource utilization
- Compare with baseline metrics

**Connection errors**:
- Verify API endpoint accessibility
- Check JWT token validity
- Validate network connectivity

## Monitoring and Alerts

Monitor workflow execution:
- GitHub Actions dashboard
- Slack notifications
- Email alerts
- Grafana dashboards (for deployed services)

Set up alerts for:
- Failed deployments
- Security vulnerabilities
- Performance degradation
- Test failures

## Contributing

When modifying workflows:

1. Test changes in a feature branch
2. Use workflow_dispatch for manual testing
3. Document changes in this README
4. Update required secrets/variables list
5. Test in staging before production

## Support

For issues or questions:
- Check GitHub Actions logs
- Review this documentation
- Contact DevOps team
- Create an issue in the repository
