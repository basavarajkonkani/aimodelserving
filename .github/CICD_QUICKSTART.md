# CI/CD Pipeline Quick Start Guide

## Overview

The AI Model Serving Platform uses GitHub Actions for automated CI/CD. This guide provides quick commands and common workflows.

## Quick Commands

### Trigger Staging Deployment
```bash
# Automatic on push to main
git push origin main

# Or manually trigger
gh workflow run cd-staging.yml
```

### Trigger Production Deployment
```bash
# Blue-green deployment
gh workflow run cd-production.yml \
  -f version=v1.2.3 \
  -f deployment_strategy=blue-green

# Rolling update
gh workflow run cd-production.yml \
  -f version=v1.2.3 \
  -f deployment_strategy=rolling
```

### Run Load Tests
```bash
# Against staging (default)
gh workflow run load-test.yml

# Against production with custom settings
gh workflow run load-test.yml \
  -f target_environment=production \
  -f duration=10 \
  -f concurrent_users=2000
```

### View Workflow Status
```bash
# List recent workflow runs
gh run list --workflow=ci.yml

# View specific run
gh run view <run-id>

# Watch live logs
gh run watch
```

## Common Workflows

### 1. Feature Development Flow
```bash
# 1. Create feature branch
git checkout -b feature/new-feature

# 2. Make changes and commit
git add .
git commit -m "Add new feature"

# 3. Push and create PR
git push origin feature/new-feature
gh pr create

# 4. CI runs automatically on PR
# - Linting
# - Tests
# - Security scans
# - Docker builds

# 5. Merge to main after approval
gh pr merge

# 6. Staging deployment runs automatically
```

### 2. Production Release Flow
```bash
# 1. Ensure staging is stable
gh workflow run load-test.yml -f target_environment=staging

# 2. Create release tag
git tag -a v1.2.3 -m "Release v1.2.3"
git push origin v1.2.3

# 3. Trigger production deployment
gh workflow run cd-production.yml \
  -f version=v1.2.3 \
  -f deployment_strategy=blue-green

# 4. Approve deployment in GitHub UI
# Navigate to Actions → CD - Production Deployment → Review deployments

# 5. Monitor deployment
kubectl get pods -n ml-platform-production --watch

# 6. Verify production
curl https://api.mlplatform.com/health
```

### 3. Hotfix Flow
```bash
# 1. Create hotfix branch from production tag
git checkout -b hotfix/critical-fix v1.2.3

# 2. Apply fix and test
git add .
git commit -m "Fix critical issue"

# 3. Create new patch version
git tag -a v1.2.4 -m "Hotfix v1.2.4"
git push origin hotfix/critical-fix
git push origin v1.2.4

# 4. Deploy to staging first
git checkout main
git merge hotfix/critical-fix
git push origin main

# 5. After staging validation, deploy to production
gh workflow run cd-production.yml \
  -f version=v1.2.4 \
  -f deployment_strategy=rolling
```

## Monitoring Deployments

### Check Deployment Status
```bash
# Staging
kubectl get deployments -n ml-platform-staging
kubectl get pods -n ml-platform-staging
kubectl logs -f deployment/ml-platform-backend -n ml-platform-staging

# Production
kubectl get deployments -n ml-platform-production
kubectl get pods -n ml-platform-production
kubectl logs -f deployment/ml-platform-backend -n ml-platform-production
```

### View Helm Releases
```bash
# Staging
helm list -n ml-platform-staging
helm history ml-platform -n ml-platform-staging

# Production
helm list -n ml-platform-production
helm history ml-platform -n ml-platform-production
```

### Manual Rollback
```bash
# Staging
helm rollback ml-platform -n ml-platform-staging

# Production (if automatic rollback fails)
helm rollback ml-platform -n ml-platform-production

# Or rollback to specific revision
helm rollback ml-platform 3 -n ml-platform-production
```

## Troubleshooting

### CI Pipeline Failed

**Check logs**:
```bash
gh run view --log
```

**Common fixes**:
```bash
# Fix linting
cd backend && black app/ && isort app/
cd frontend && npm run lint:fix

# Run tests locally
cd backend && pytest tests/
cd frontend && npm test

# Check security issues
trivy fs .
```

### Deployment Failed

**Check pod status**:
```bash
kubectl describe pod <pod-name> -n ml-platform-staging
kubectl logs <pod-name> -n ml-platform-staging --previous
```

**Common issues**:
- Image pull errors: Check registry credentials
- CrashLoopBackOff: Check application logs
- Pending pods: Check resource availability

### Load Test Failed

**View results**:
```bash
gh run view <run-id>
gh run download <run-id>
```

**Analyze performance**:
- Check p95 latency trends
- Review error logs
- Compare with baseline
- Check resource utilization

## Security

### View Security Scan Results

**In GitHub**:
1. Go to Security tab
2. View Code scanning alerts
3. Review Dependabot alerts

**Locally**:
```bash
# Scan dependencies
trivy fs --severity HIGH,CRITICAL .

# Scan Docker images
trivy image mlplatform/backend:latest

# Run Bandit
cd backend && bandit -r app/
```

### Update Vulnerable Dependencies

**Backend**:
```bash
cd backend
pip install --upgrade <package>
pip freeze > requirements.txt
```

**Frontend**:
```bash
cd frontend
npm audit fix
npm update
```

## Performance Optimization

### View Load Test History
```bash
# Download recent test results
gh run list --workflow=load-test.yml
gh run download <run-id>
```

### Analyze Metrics
- P95 latency trends
- Error rate patterns
- Throughput capacity
- Resource utilization

### Optimize Based on Results
- Scale deployments: Update HPA settings
- Optimize queries: Review slow database queries
- Cache frequently accessed data
- Adjust resource limits

## Best Practices

1. **Always test in staging first**
2. **Run load tests before production deployment**
3. **Monitor deployments for at least 5 minutes**
4. **Keep staging and production configurations in sync**
5. **Document all manual interventions**
6. **Review security scans regularly**
7. **Maintain performance baselines**
8. **Use semantic versioning for releases**

## Getting Help

- **Documentation**: See `.github/workflows/README.md`
- **Logs**: Check GitHub Actions logs
- **Monitoring**: View Grafana dashboards
- **Support**: Contact DevOps team

## Useful Links

- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [Helm Documentation](https://helm.sh/docs/)
- [k6 Load Testing](https://k6.io/docs/)
- [Kubernetes Documentation](https://kubernetes.io/docs/)
