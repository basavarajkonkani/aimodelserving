# AI Model Serving Platform - Operational Runbooks

## Table of Contents

1. [Scaling Services](#scaling-services)
2. [Deployment Rollback Procedures](#deployment-rollback-procedures)
3. [Incident Response Guide](#incident-response-guide)
4. [Secret Rotation Procedures](#secret-rotation-procedures)
5. [Database Backup and Restore](#database-backup-and-restore)

---

## Scaling Services

### Manual Scaling

#### Scale Backend Service

**When to Scale**:
- CPU utilization consistently above 70%
- Response times increasing
- Request queue building up

**Procedure**:

```bash
# Check current replica count
kubectl get deployment backend -n ml-platform

# Scale up
kubectl scale deployment backend -n ml-platform --replicas=10

# Verify scaling
kubectl get pods -n ml-platform -l app=backend -w

# Monitor resource usage
kubectl top pods -n ml-platform -l app=backend
```

**Rollback**:
```bash
# Scale back down
kubectl scale deployment backend -n ml-platform --replicas=3
```

#### Scale BentoML Service

**When to Scale**:
- Model inference latency increasing
- High request volume for specific model
- GPU utilization at capacity

**Procedure**:

```bash
# Scale specific model service
kubectl scale deployment bentoml-text-classifier -n ml-platform --replicas=5

# For GPU models, ensure GPU nodes are available
kubectl get nodes -l accelerator=nvidia-tesla-t4

# Verify pods are scheduled on GPU nodes
kubectl get pods -n ml-platform -l app=bentoml -o wide
```

#### Scale Database Connections

**When to Scale**:
- Database connection pool exhausted
- "Too many connections" errors

**Procedure**:

```bash
# Update backend deployment with increased pool size
kubectl set env deployment/backend -n ml-platform \
  DB_POOL_SIZE=50 \
  DB_MAX_OVERFLOW=20

# Restart pods to apply changes
kubectl rollout restart deployment/backend -n ml-platform
```


### Automatic Scaling (HPA)

#### Configure Horizontal Pod Autoscaler

**Backend HPA**:

```bash
# Check current HPA status
kubectl get hpa backend-hpa -n ml-platform

# View HPA details
kubectl describe hpa backend-hpa -n ml-platform

# Modify HPA thresholds
kubectl edit hpa backend-hpa -n ml-platform
```

Example HPA configuration:
```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: backend-hpa
  namespace: ml-platform
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: backend
  minReplicas: 3
  maxReplicas: 20
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
      - type: Percent
        value: 50
        periodSeconds: 60
    scaleUp:
      stabilizationWindowSeconds: 0
      policies:
      - type: Percent
        value: 100
        periodSeconds: 30
```

**BentoML Custom Metrics HPA**:

```bash
# Create HPA based on request queue length
kubectl apply -f - <<EOF
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: bentoml-hpa
  namespace: ml-platform
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: bentoml-service
  minReplicas: 2
  maxReplicas: 20
  metrics:
  - type: Pods
    pods:
      metric:
        name: request_queue_length
      target:
        type: AverageValue
        averageValue: "10"
EOF
```

#### Monitor Autoscaling Events

```bash
# Watch HPA in real-time
kubectl get hpa -n ml-platform -w

# View scaling events
kubectl get events -n ml-platform --field-selector reason=ScalingReplicaSet

# Check metrics server
kubectl top pods -n ml-platform
kubectl top nodes
```

### Cluster Autoscaling

#### AWS EKS Cluster Autoscaler

**Verify Cluster Autoscaler**:

```bash
# Check cluster autoscaler status
kubectl get deployment cluster-autoscaler -n kube-system
kubectl logs -n kube-system -l app=cluster-autoscaler

# View node groups
aws eks describe-nodegroup \
  --cluster-name ml-platform-cluster \
  --nodegroup-name standard-workers
```

**Trigger Node Scaling**:

```bash
# Cluster autoscaler will automatically add nodes when:
# - Pods are pending due to insufficient resources
# - CPU/Memory requests cannot be satisfied

# Monitor node scaling
kubectl get nodes -w

# View cluster autoscaler decisions
kubectl logs -n kube-system -l app=cluster-autoscaler --tail=100
```

#### GKE Cluster Autoscaler

```bash
# Check autoscaling status
gcloud container clusters describe ml-platform-cluster \
  --region us-central1 \
  --format="value(autoscaling)"

# Update autoscaling limits
gcloud container clusters update ml-platform-cluster \
  --enable-autoscaling \
  --min-nodes 3 \
  --max-nodes 20 \
  --region us-central1
```

---

## Deployment Rollback Procedures

### Helm Rollback

#### Check Deployment History

```bash
# View release history
helm history ml-platform -n ml-platform

# Example output:
# REVISION  UPDATED                   STATUS      CHART           DESCRIPTION
# 1         Mon Nov 11 10:00:00 2025  superseded  ml-platform-1.0 Install complete
# 2         Mon Nov 11 14:00:00 2025  superseded  ml-platform-1.1 Upgrade complete
# 3         Mon Nov 11 16:00:00 2025  deployed    ml-platform-1.2 Upgrade complete
```

#### Rollback to Previous Version

**Quick Rollback** (to previous revision):

```bash
# Rollback to previous revision
helm rollback ml-platform -n ml-platform

# Verify rollback
helm status ml-platform -n ml-platform
kubectl get pods -n ml-platform -w
```

**Rollback to Specific Revision**:

```bash
# Rollback to revision 2
helm rollback ml-platform 2 -n ml-platform

# Rollback with timeout
helm rollback ml-platform 2 -n ml-platform --timeout 10m

# Dry run first
helm rollback ml-platform 2 -n ml-platform --dry-run
```

#### Verify Rollback Success

```bash
# Check pod status
kubectl get pods -n ml-platform

# Check application health
kubectl exec -it $(kubectl get pod -n ml-platform -l app=backend -o jsonpath='{.items[0].metadata.name}') \
  -n ml-platform -- curl http://localhost:8000/health

# Check logs for errors
kubectl logs -n ml-platform -l app=backend --tail=100

# Test API endpoint
curl -k https://api.mlplatform.example.com/health
```

### Kubernetes Deployment Rollback

#### Rollback Deployment

```bash
# Check rollout history
kubectl rollout history deployment/backend -n ml-platform

# Rollback to previous version
kubectl rollout undo deployment/backend -n ml-platform

# Rollback to specific revision
kubectl rollout undo deployment/backend -n ml-platform --to-revision=2

# Monitor rollback progress
kubectl rollout status deployment/backend -n ml-platform
```

#### Pause and Resume Rollout

**When to Use**: During problematic deployments to prevent further damage

```bash
# Pause rollout
kubectl rollout pause deployment/backend -n ml-platform

# Investigate issues
kubectl logs -n ml-platform -l app=backend --tail=50

# Resume if safe, or rollback if not
kubectl rollout resume deployment/backend -n ml-platform
# OR
kubectl rollout undo deployment/backend -n ml-platform
```

### Database Migration Rollback

#### Downgrade Database Schema

**Procedure**:

```bash
# Get backend pod name
BACKEND_POD=$(kubectl get pods -n ml-platform -l app=backend -o jsonpath='{.items[0].metadata.name}')

# Check current migration version
kubectl exec -n ml-platform $BACKEND_POD -- alembic current

# View migration history
kubectl exec -n ml-platform $BACKEND_POD -- alembic history

# Downgrade to previous version
kubectl exec -n ml-platform $BACKEND_POD -- alembic downgrade -1

# Or downgrade to specific version
kubectl exec -n ml-platform $BACKEND_POD -- alembic downgrade abc123

# Verify downgrade
kubectl exec -n ml-platform $BACKEND_POD -- alembic current
```

**Important**: Always backup database before downgrading migrations!

### Automated Rollback (CI/CD)

#### GitHub Actions Automatic Rollback

The CI/CD pipeline includes automatic rollback on deployment failure:

```yaml
# Excerpt from .github/workflows/cd-production.yml
- name: Deploy with Helm
  id: deploy
  run: |
    helm upgrade ml-platform ./helm \
      --namespace ml-platform \
      --values helm/values-prod.yaml \
      --wait \
      --timeout 10m

- name: Health Check
  id: health_check
  run: |
    # Wait for pods to be ready
    kubectl wait --for=condition=ready pod -l app=backend -n ml-platform --timeout=300s
    
    # Test health endpoint
    curl -f https://api.mlplatform.example.com/health || exit 1

- name: Rollback on Failure
  if: failure()
  run: |
    echo "Deployment failed, rolling back..."
    helm rollback ml-platform -n ml-platform
    kubectl wait --for=condition=ready pod -l app=backend -n ml-platform --timeout=300s
```

---

## Incident Response Guide

### High Error Rate Incident

#### Severity: Critical

**Detection**:
- Alert: "HighErrorRate" triggered
- Error rate > 5% for 5 minutes
- Multiple 5xx responses

**Immediate Actions** (within 5 minutes):

1. **Acknowledge Alert**
   ```bash
   # Silence alert in Alertmanager if investigating
   amtool alert add alertname=HighErrorRate --comment="Investigating" --duration=30m
   ```

2. **Check Service Health**
   ```bash
   # Check pod status
   kubectl get pods -n ml-platform
   
   # Check recent events
   kubectl get events -n ml-platform --sort-by='.lastTimestamp' | head -20
   ```

3. **Review Error Logs**
   ```bash
   # Check backend logs
   kubectl logs -n ml-platform -l app=backend --tail=100 | grep -i error
   
   # Check BentoML logs
   kubectl logs -n ml-platform -l app=bentoml --tail=100 | grep -i error
   ```

4. **Identify Root Cause**
   - Database connection issues?
   - External service failures?
   - Resource exhaustion?
   - Bad deployment?

**Resolution Steps**:

**If Bad Deployment**:
```bash
# Immediate rollback
helm rollback ml-platform -n ml-platform
kubectl rollout status deployment/backend -n ml-platform
```

**If Database Issues**:
```bash
# Check database connectivity
kubectl exec -it <backend-pod> -n ml-platform -- nc -zv postgresql 5432

# Check database logs
kubectl logs -n ml-platform -l app=postgresql --tail=100

# Restart database if needed (last resort)
kubectl rollout restart statefulset/postgresql -n ml-platform
```

**If Resource Exhaustion**:
```bash
# Scale up immediately
kubectl scale deployment backend -n ml-platform --replicas=10

# Check resource usage
kubectl top pods -n ml-platform
kubectl top nodes
```

**Post-Incident**:
1. Document root cause
2. Update runbook if needed
3. Create post-mortem
4. Implement preventive measures

### High Latency Incident

#### Severity: High

**Detection**:
- Alert: "HighLatency" triggered
- P95 latency > 500ms for 5 minutes

**Investigation Steps**:

1. **Check System Metrics**
   ```bash
   # View Grafana dashboard
   # URL: https://grafana.mlplatform.example.com
   
   # Or query Prometheus directly
   kubectl port-forward -n ml-platform svc/prometheus 9090:9090
   # Open http://localhost:9090
   ```

2. **Identify Slow Endpoints**
   ```bash
   # Query logs for slow requests
   kubectl logs -n ml-platform -l app=backend --tail=1000 | \
     jq 'select(.latency_ms > 500) | {endpoint, latency_ms, timestamp}' | \
     head -20
   ```

3. **Check Database Performance**
   ```bash
   # Connect to database
   kubectl exec -it postgresql-0 -n ml-platform -- psql -U mlserving
   
   # Check slow queries
   SELECT pid, now() - query_start as duration, query 
   FROM pg_stat_activity 
   WHERE state = 'active' AND now() - query_start > interval '1 second'
   ORDER BY duration DESC;
   
   # Check connection count
   SELECT count(*) FROM pg_stat_activity;
   ```

4. **Check Model Inference Performance**
   ```bash
   # Check BentoML metrics
   kubectl logs -n ml-platform -l app=bentoml --tail=100 | grep latency
   
   # Check GPU utilization (if applicable)
   kubectl exec -it <bentoml-pod> -n ml-platform -- nvidia-smi
   ```

**Resolution Steps**:

**If Database Slow**:
```bash
# Increase connection pool
kubectl set env deployment/backend -n ml-platform DB_POOL_SIZE=50

# Add read replicas (if using cloud database)
# AWS RDS example:
aws rds create-db-instance-read-replica \
  --db-instance-identifier ml-platform-db-replica \
  --source-db-instance-identifier ml-platform-db
```

**If Model Inference Slow**:
```bash
# Scale BentoML service
kubectl scale deployment bentoml-service -n ml-platform --replicas=10

# Enable model caching
kubectl set env deployment/bentoml-service -n ml-platform \
  MODEL_CACHE_ENABLED=true \
  MODEL_CACHE_SIZE=5
```

**If Network Issues**:
```bash
# Check network policies
kubectl get networkpolicies -n ml-platform

# Test connectivity between services
kubectl exec -it <backend-pod> -n ml-platform -- curl http://bentoml-service:3000/health
```

### Service Outage Incident

#### Severity: Critical

**Detection**:
- Service completely unavailable
- All health checks failing
- 100% error rate

**Immediate Actions**:

1. **Declare Incident**
   - Notify on-call team
   - Update status page
   - Start incident channel

2. **Check Infrastructure**
   ```bash
   # Check cluster health
   kubectl get nodes
   kubectl get componentstatuses
   
   # Check all pods
   kubectl get pods -n ml-platform
   
   # Check ingress
   kubectl get ingress -n ml-platform
   kubectl describe ingress ml-platform-ingress -n ml-platform
   ```

3. **Emergency Rollback**
   ```bash
   # Rollback to last known good version
   helm rollback ml-platform -n ml-platform
   
   # Monitor recovery
   kubectl get pods -n ml-platform -w
   ```

4. **Restore from Backup** (if data corruption)
   - See [Database Backup and Restore](#database-backup-and-restore)

**Communication Template**:

```
INCIDENT: ML Platform Service Outage
STATUS: Investigating / Identified / Monitoring / Resolved
IMPACT: [Describe user impact]
START TIME: [Timestamp]
CURRENT ACTIONS: [What we're doing]
NEXT UPDATE: [Time]
```

### Memory Leak Incident

#### Severity: Medium

**Detection**:
- Pods being OOMKilled repeatedly
- Memory usage steadily increasing
- Performance degradation over time

**Investigation**:

```bash
# Monitor memory usage
kubectl top pods -n ml-platform -l app=backend --watch

# Check OOMKilled events
kubectl get events -n ml-platform | grep OOMKilled

# Get memory profile
kubectl exec -it <backend-pod> -n ml-platform -- python -m memory_profiler app/main.py
```

**Mitigation**:

```bash
# Increase memory limits temporarily
kubectl set resources deployment backend -n ml-platform \
  --limits=memory=8Gi \
  --requests=memory=4Gi

# Restart pods to clear memory
kubectl rollout restart deployment/backend -n ml-platform

# Schedule regular restarts (temporary fix)
# Add to deployment spec:
# spec:
#   template:
#     spec:
#       containers:
#       - name: backend
#         lifecycle:
#           preStop:
#             exec:
#               command: ["/bin/sh", "-c", "sleep 15"]
```

**Long-term Fix**:
- Profile application to find leak
- Fix code and deploy patch
- Add memory monitoring alerts

---

## Secret Rotation Procedures

### JWT Secret Rotation

**When to Rotate**:
- Scheduled rotation (every 90 days)
- Security incident
- Key compromise suspected

**Procedure**:

1. **Generate New Secret**
   ```bash
   # Generate new JWT secret
   NEW_JWT_SECRET=$(openssl rand -base64 32)
   echo $NEW_JWT_SECRET
   ```

2. **Update Secret in Kubernetes**
   ```bash
   # Update secret
   kubectl create secret generic ml-platform-secrets \
     --from-literal=jwt-secret=$NEW_JWT_SECRET \
     --dry-run=client -o yaml | kubectl apply -n ml-platform -f -
   ```

3. **Rolling Restart Backend**
   ```bash
   # Restart backend pods to pick up new secret
   kubectl rollout restart deployment/backend -n ml-platform
   
   # Monitor rollout
   kubectl rollout status deployment/backend -n ml-platform
   ```

4. **Verify**
   ```bash
   # Test login with new secret
   curl -X POST https://api.mlplatform.example.com/api/auth/login \
     -H "Content-Type: application/json" \
     -d '{"username":"admin","password":"password"}'
   ```

**Note**: Old tokens will be invalidated. Users will need to re-authenticate.

### Database Password Rotation

**Procedure**:

1. **Create New Password**
   ```bash
   NEW_DB_PASSWORD=$(openssl rand -base64 24)
   ```

2. **Update Database User Password**
   
   **For PostgreSQL in Kubernetes**:
   ```bash
   kubectl exec -it postgresql-0 -n ml-platform -- psql -U postgres
   
   # In psql:
   ALTER USER mlserving WITH PASSWORD 'NEW_PASSWORD';
   \q
   ```
   
   **For AWS RDS**:
   ```bash
   aws rds modify-db-instance \
     --db-instance-identifier ml-platform-db \
     --master-user-password $NEW_DB_PASSWORD \
     --apply-immediately
   ```

3. **Update Application Secret**
   ```bash
   # Update connection string
   NEW_DATABASE_URL="postgresql://mlserving:$NEW_DB_PASSWORD@postgresql:5432/mlserving"
   
   kubectl create secret generic ml-platform-secrets \
     --from-literal=database-url=$NEW_DATABASE_URL \
     --dry-run=client -o yaml | kubectl apply -n ml-platform -f -
   ```

4. **Rolling Restart**
   ```bash
   kubectl rollout restart deployment/backend -n ml-platform
   kubectl rollout status deployment/backend -n ml-platform
   ```

5. **Verify Connectivity**
   ```bash
   kubectl exec -it <backend-pod> -n ml-platform -- \
     python -c "from app.database import engine; print(engine.connect())"
   ```

### OAuth Client Secret Rotation

**Procedure**:

1. **Generate New Secret in OAuth Provider**
   - Login to OAuth provider (Google, GitHub, Okta)
   - Navigate to application settings
   - Generate new client secret
   - Keep old secret active temporarily

2. **Update Kubernetes Secret**
   ```bash
   kubectl create secret generic ml-platform-secrets \
     --from-literal=oauth-client-secret=$NEW_OAUTH_SECRET \
     --dry-run=client -o yaml | kubectl apply -n ml-platform -f -
   ```

3. **Rolling Restart**
   ```bash
   kubectl rollout restart deployment/backend -n ml-platform
   ```

4. **Test OAuth Flow**
   ```bash
   # Test login via OAuth
   curl https://api.mlplatform.example.com/auth/login
   ```

5. **Deactivate Old Secret**
   - After verifying new secret works
   - Deactivate old secret in OAuth provider

### AWS Secrets Manager Rotation

**For Production Deployments Using AWS Secrets Manager**:

1. **Enable Automatic Rotation**
   ```bash
   aws secretsmanager rotate-secret \
     --secret-id prod/mlplatform/database \
     --rotation-lambda-arn arn:aws:lambda:us-east-1:ACCOUNT:function:SecretsManagerRotation \
     --rotation-rules AutomaticallyAfterDays=90
   ```

2. **Manual Rotation**
   ```bash
   # Trigger rotation
   aws secretsmanager rotate-secret \
     --secret-id prod/mlplatform/database
   
   # Check rotation status
   aws secretsmanager describe-secret \
     --secret-id prod/mlplatform/database
   ```

3. **Application Restart**
   ```bash
   # Application should automatically pick up new secret
   # If not, restart pods
   kubectl rollout restart deployment/backend -n ml-platform
   ```

---

## Database Backup and Restore

### Automated Backups

#### PostgreSQL in Kubernetes

**Configure Automated Backups**:

```yaml
# Add to postgresql StatefulSet
apiVersion: batch/v1
kind: CronJob
metadata:
  name: postgresql-backup
  namespace: ml-platform
spec:
  schedule: "0 2 * * *"  # Daily at 2 AM
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: backup
            image: postgres:15
            env:
            - name: PGPASSWORD
              valueFrom:
                secretKeyRef:
                  name: ml-platform-secrets
                  key: database-password
            command:
            - /bin/sh
            - -c
            - |
              BACKUP_FILE="/backups/backup-$(date +%Y%m%d-%H%M%S).sql.gz"
              pg_dump -h postgresql -U mlserving mlserving | gzip > $BACKUP_FILE
              echo "Backup completed: $BACKUP_FILE"
              
              # Upload to S3
              aws s3 cp $BACKUP_FILE s3://ml-platform-backups/database/
              
              # Cleanup old local backups (keep last 7 days)
              find /backups -name "backup-*.sql.gz" -mtime +7 -delete
            volumeMounts:
            - name: backups
              mountPath: /backups
          volumes:
          - name: backups
            persistentVolumeClaim:
              claimName: postgresql-backups
          restartPolicy: OnFailure
```

Apply the CronJob:
```bash
kubectl apply -f postgresql-backup-cronjob.yaml
```

#### AWS RDS Automated Backups

```bash
# Enable automated backups
aws rds modify-db-instance \
  --db-instance-identifier ml-platform-db \
  --backup-retention-period 30 \
  --preferred-backup-window "03:00-04:00" \
  --apply-immediately

# Create manual snapshot
aws rds create-db-snapshot \
  --db-instance-identifier ml-platform-db \
  --db-snapshot-identifier ml-platform-manual-$(date +%Y%m%d)
```

### Manual Backup

#### Create Backup

**PostgreSQL in Kubernetes**:

```bash
# Get database pod name
DB_POD=$(kubectl get pods -n ml-platform -l app=postgresql -o jsonpath='{.items[0].metadata.name}')

# Create backup
kubectl exec -n ml-platform $DB_POD -- pg_dump -U mlserving mlserving > backup-$(date +%Y%m%d).sql

# Create compressed backup
kubectl exec -n ml-platform $DB_POD -- pg_dump -U mlserving mlserving | gzip > backup-$(date +%Y%m%d).sql.gz

# Verify backup
ls -lh backup-*.sql.gz
```

**Copy Backup to S3**:

```bash
# Upload to S3
aws s3 cp backup-$(date +%Y%m%d).sql.gz s3://ml-platform-backups/database/

# Verify upload
aws s3 ls s3://ml-platform-backups/database/
```

#### Backup Verification

```bash
# Test backup integrity
gunzip -t backup-$(date +%Y%m%d).sql.gz

# Check backup size
ls -lh backup-$(date +%Y%m%d).sql.gz

# Verify backup content (first 100 lines)
gunzip -c backup-$(date +%Y%m%d).sql.gz | head -100
```

### Restore from Backup

#### Restore PostgreSQL Database

**Procedure**:

1. **Download Backup**
   ```bash
   # From S3
   aws s3 cp s3://ml-platform-backups/database/backup-20251111.sql.gz .
   
   # Decompress
   gunzip backup-20251111.sql.gz
   ```

2. **Stop Application**
   ```bash
   # Scale down backend to prevent writes
   kubectl scale deployment backend -n ml-platform --replicas=0
   
   # Verify no connections
   kubectl exec -n ml-platform $DB_POD -- psql -U postgres -c \
     "SELECT count(*) FROM pg_stat_activity WHERE datname='mlserving';"
   ```

3. **Drop and Recreate Database**
   ```bash
   kubectl exec -n ml-platform $DB_POD -- psql -U postgres <<EOF
   DROP DATABASE mlserving;
   CREATE DATABASE mlserving;
   GRANT ALL PRIVILEGES ON DATABASE mlserving TO mlserving;
   EOF
   ```

4. **Restore Backup**
   ```bash
   # Copy backup to pod
   kubectl cp backup-20251111.sql ml-platform/$DB_POD:/tmp/backup.sql
   
   # Restore
   kubectl exec -n ml-platform $DB_POD -- psql -U mlserving mlserving < /tmp/backup.sql
   ```

5. **Verify Restore**
   ```bash
   # Check table count
   kubectl exec -n ml-platform $DB_POD -- psql -U mlserving mlserving -c "\dt"
   
   # Check record counts
   kubectl exec -n ml-platform $DB_POD -- psql -U mlserving mlserving -c \
     "SELECT 'models' as table, count(*) FROM models 
      UNION ALL 
      SELECT 'users', count(*) FROM users;"
   ```

6. **Restart Application**
   ```bash
   # Scale backend back up
   kubectl scale deployment backend -n ml-platform --replicas=3
   
   # Verify application health
   kubectl get pods -n ml-platform -l app=backend
   ```

#### Restore AWS RDS from Snapshot

```bash
# List available snapshots
aws rds describe-db-snapshots \
  --db-instance-identifier ml-platform-db

# Restore from snapshot
aws rds restore-db-instance-from-db-snapshot \
  --db-instance-identifier ml-platform-db-restored \
  --db-snapshot-identifier ml-platform-manual-20251111

# Wait for restore to complete
aws rds wait db-instance-available \
  --db-instance-identifier ml-platform-db-restored

# Update application to use restored database
# Update DATABASE_URL in secrets
```

### Point-in-Time Recovery (PITR)

**AWS RDS PITR**:

```bash
# Restore to specific time
aws rds restore-db-instance-to-point-in-time \
  --source-db-instance-identifier ml-platform-db \
  --target-db-instance-identifier ml-platform-db-pitr \
  --restore-time 2025-11-11T14:30:00Z

# Or restore to latest restorable time
aws rds restore-db-instance-to-point-in-time \
  --source-db-instance-identifier ml-platform-db \
  --target-db-instance-identifier ml-platform-db-pitr \
  --use-latest-restorable-time
```

### Backup Retention Policy

**Recommended Retention**:
- Daily backups: 30 days
- Weekly backups: 12 weeks
- Monthly backups: 12 months
- Pre-deployment backups: 90 days

**Implement Retention**:

```bash
# S3 lifecycle policy
aws s3api put-bucket-lifecycle-configuration \
  --bucket ml-platform-backups \
  --lifecycle-configuration file://lifecycle.json
```

`lifecycle.json`:
```json
{
  "Rules": [
    {
      "Id": "DeleteOldBackups",
      "Status": "Enabled",
      "Prefix": "database/",
      "Expiration": {
        "Days": 30
      }
    },
    {
      "Id": "TransitionToGlacier",
      "Status": "Enabled",
      "Prefix": "database/monthly/",
      "Transitions": [
        {
          "Days": 90,
          "StorageClass": "GLACIER"
        }
      ]
    }
  ]
}
```

### Disaster Recovery Testing

**Schedule**: Quarterly

**Procedure**:

1. **Create Test Environment**
   ```bash
   kubectl create namespace ml-platform-dr-test
   ```

2. **Restore Latest Backup**
   - Follow restore procedure above
   - Use test namespace

3. **Verify Data Integrity**
   ```bash
   # Run data validation queries
   # Compare record counts with production
   # Test application functionality
   ```

4. **Document Results**
   - Time to restore
   - Data completeness
   - Issues encountered
   - Improvements needed

5. **Cleanup**
   ```bash
   kubectl delete namespace ml-platform-dr-test
   ```

---

## Emergency Contacts

**On-Call Rotation**:
- Primary: [PagerDuty/Slack]
- Secondary: [PagerDuty/Slack]
- Manager: [Contact Info]

**Escalation Path**:
1. On-call engineer (0-15 minutes)
2. Team lead (15-30 minutes)
3. Engineering manager (30-60 minutes)
4. VP Engineering (60+ minutes)

**External Contacts**:
- Cloud Provider Support: [Support Portal]
- Database Support: [Contact]
- Security Team: [Contact]

---

## Runbook Maintenance

This runbook should be reviewed and updated:
- After each incident
- Quarterly during DR testing
- When infrastructure changes
- When new services are added

**Last Updated**: 2025-11-12
**Next Review**: 2026-02-12
