# AI Model Serving Platform - Documentation Index

Welcome to the AI Model Serving Platform documentation. This index provides quick access to all operational and deployment documentation.

## 📚 Documentation Overview

### Core Documentation

1. **[Deployment Guide](DEPLOYMENT_GUIDE.md)** - Complete deployment instructions
   - Prerequisites and system requirements
   - Local development setup with Docker Compose
   - Kubernetes deployment with Helm
   - Cloud platform configurations (AWS, GCP, Azure)
   - Troubleshooting common deployment issues

2. **[Operational Runbooks](OPERATIONAL_RUNBOOKS.md)** - Day-to-day operations
   - Scaling services (manual and automatic)
   - Deployment rollback procedures
   - Incident response guides
   - Secret rotation procedures
   - Database backup and restore

3. **[Observability Guide](OBSERVABILITY_GUIDE.md)** - Monitoring and debugging
   - Accessing Grafana dashboards
   - Querying logs with Loki
   - Distributed tracing with Tempo
   - Alert configuration and management

### Additional Documentation

- **[README.md](README.md)** - Project overview and quick start
- **[Helm Charts](helm/README.md)** - Kubernetes deployment details
- **[CI/CD Workflows](.github/workflows/README.md)** - Automated deployment pipelines
- **[Observability Setup](helm/OBSERVABILITY.md)** - Detailed observability configuration
- **[Security Guide](backend/app/SECURITY_QUICKSTART.md)** - Security best practices

## 🚀 Quick Start Paths

### For Developers (Local Setup)

1. Read [Prerequisites](DEPLOYMENT_GUIDE.md#prerequisites)
2. Follow [Local Development Deployment](DEPLOYMENT_GUIDE.md#local-development-deployment)
3. Upload your first model
4. Test inference endpoints

### For DevOps Engineers (Production Deployment)

1. Review [Prerequisites](DEPLOYMENT_GUIDE.md#prerequisites)
2. Choose your cloud platform:
   - [AWS Deployment](DEPLOYMENT_GUIDE.md#aws-deployment)
   - [GCP Deployment](DEPLOYMENT_GUIDE.md#gcp-deployment)
   - [Azure Deployment](DEPLOYMENT_GUIDE.md#azure-deployment)
3. Follow [Kubernetes Deployment](DEPLOYMENT_GUIDE.md#kubernetes-deployment-with-helm)
4. Set up [Observability](OBSERVABILITY_GUIDE.md)
5. Configure [Alerts](OBSERVABILITY_GUIDE.md#alert-configuration)

### For On-Call Engineers (Operations)

1. Bookmark [Operational Runbooks](OPERATIONAL_RUNBOOKS.md)
2. Review [Incident Response Guide](OPERATIONAL_RUNBOOKS.md#incident-response-guide)
3. Familiarize with [Grafana Dashboards](OBSERVABILITY_GUIDE.md#accessing-grafana-dashboards)
4. Test [Rollback Procedures](OPERATIONAL_RUNBOOKS.md#deployment-rollback-procedures)

## 🔍 Common Tasks

### Deployment Tasks

| Task | Documentation |
|------|---------------|
| Deploy locally | [Local Development Deployment](DEPLOYMENT_GUIDE.md#local-development-deployment) |
| Deploy to Kubernetes | [Kubernetes Deployment](DEPLOYMENT_GUIDE.md#kubernetes-deployment-with-helm) |
| Configure cloud storage | [Cloud Platform Configuration](DEPLOYMENT_GUIDE.md#cloud-platform-configuration) |
| Set up TLS certificates | [Kubernetes Deployment - Step 6](DEPLOYMENT_GUIDE.md#step-6-verify-deployment) |
| Troubleshoot deployment | [Troubleshooting](DEPLOYMENT_GUIDE.md#troubleshooting) |

### Operational Tasks

| Task | Documentation |
|------|---------------|
| Scale services | [Scaling Services](OPERATIONAL_RUNBOOKS.md#scaling-services) |
| Rollback deployment | [Deployment Rollback](OPERATIONAL_RUNBOOKS.md#deployment-rollback-procedures) |
| Respond to incidents | [Incident Response](OPERATIONAL_RUNBOOKS.md#incident-response-guide) |
| Rotate secrets | [Secret Rotation](OPERATIONAL_RUNBOOKS.md#secret-rotation-procedures) |
| Backup database | [Database Backup](OPERATIONAL_RUNBOOKS.md#database-backup-and-restore) |

### Monitoring Tasks

| Task | Documentation |
|------|---------------|
| View dashboards | [Grafana Dashboards](OBSERVABILITY_GUIDE.md#accessing-grafana-dashboards) |
| Query logs | [Querying Logs](OBSERVABILITY_GUIDE.md#querying-logs-with-loki) |
| Analyze traces | [Distributed Tracing](OBSERVABILITY_GUIDE.md#distributed-tracing) |
| Configure alerts | [Alert Configuration](OBSERVABILITY_GUIDE.md#alert-configuration) |
| Debug issues | [Trace Analysis](OBSERVABILITY_GUIDE.md#trace-analysis-examples) |

## 🆘 Emergency Procedures

### Critical Incidents

1. **Service Outage**
   - [Service Outage Incident](OPERATIONAL_RUNBOOKS.md#service-outage-incident)
   - [Emergency Rollback](OPERATIONAL_RUNBOOKS.md#emergency-rollback)

2. **High Error Rate**
   - [High Error Rate Incident](OPERATIONAL_RUNBOOKS.md#high-error-rate-incident)
   - [Error Log Analysis](OBSERVABILITY_GUIDE.md#application-errors)

3. **Performance Degradation**
   - [High Latency Incident](OPERATIONAL_RUNBOOKS.md#high-latency-incident)
   - [Performance Queries](OBSERVABILITY_GUIDE.md#performance-issues)

4. **Data Loss**
   - [Database Restore](OPERATIONAL_RUNBOOKS.md#restore-from-backup)
   - [Point-in-Time Recovery](OPERATIONAL_RUNBOOKS.md#point-in-time-recovery-pitr)

### Emergency Contacts

Refer to [Emergency Contacts](OPERATIONAL_RUNBOOKS.md#emergency-contacts) section in the Operational Runbooks.

## 📊 Monitoring Dashboards

Quick links to monitoring interfaces (update with your actual URLs):

- **Grafana**: https://grafana.mlplatform.example.com
- **Prometheus**: https://prometheus.mlplatform.example.com
- **Alertmanager**: https://alertmanager.mlplatform.example.com
- **Application**: https://mlplatform.example.com

## 🔐 Security

- [Security Quickstart](backend/app/SECURITY_QUICKSTART.md)
- [OAuth Security](backend/app/README_OAUTH_SECURITY.md)
- [HTTPS Setup](backend/app/README_HTTPS_SETUP.md)
- [Secrets Management](backend/app/README_SECRETS_MANAGEMENT.md)

## 🎯 Performance Optimization

- [BentoML Optimization](backend/app/README_BENTOML_OPTIMIZATION.md)
- [GPU Acceleration](backend/app/README_GPU_ACCELERATION.md)
- [Canary Deployments](helm/CANARY_DEPLOYMENT.md)

## 📝 Contributing

When updating documentation:

1. Keep it concise and actionable
2. Include code examples
3. Add troubleshooting sections
4. Update the last modified date
5. Test all commands and procedures

## 🔄 Documentation Maintenance

- **Review Frequency**: Quarterly
- **Last Updated**: 2025-11-12
- **Next Review**: 2026-02-12
- **Maintainers**: Platform Team

## 📞 Support

- **GitHub Issues**: https://github.com/your-org/ai-model-serving/issues
- **Slack Channel**: #ml-platform-support
- **Email**: platform-team@example.com
- **On-Call**: See [Emergency Contacts](OPERATIONAL_RUNBOOKS.md#emergency-contacts)

---

**Note**: This documentation is version-controlled. Always refer to the latest version in the main branch.
