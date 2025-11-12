# HTTPS Setup and Configuration Guide

This document describes how to configure HTTPS/TLS for the AI Model Serving System.

## Overview

The system enforces HTTPS connections in production through multiple layers:

1. **Application-level**: HTTPS redirect middleware
2. **Ingress-level**: NGINX SSL redirect annotations
3. **Security headers**: HSTS (HTTP Strict Transport Security)

## Local Development

For local development, HTTPS is typically not required. The system runs on HTTP by default.

If you need HTTPS for local testing:

### Using Self-Signed Certificates

1. Generate a self-signed certificate:

```bash
openssl req -x509 -newkey rsa:4096 -nodes \
  -keyout key.pem -out cert.pem -days 365 \
  -subj "/CN=localhost"
```

2. Run uvicorn with SSL:

```bash
uvicorn app.main:app \
  --host 0.0.0.0 \
  --port 8443 \
  --ssl-keyfile key.pem \
  --ssl-certfile cert.pem
```

3. Enable HTTPS enforcement:

```bash
export HTTPS_ONLY=true
```

## Production Deployment with Kubernetes

### Prerequisites

- Kubernetes cluster (EKS, GKE, AKS, or self-managed)
- NGINX Ingress Controller installed
- cert-manager installed for automatic certificate management
- Domain name with DNS configured

### Installing cert-manager

```bash
# Add the Jetstack Helm repository
helm repo add jetstack https://charts.jetstack.io
helm repo update

# Install cert-manager
kubectl create namespace cert-manager
helm install cert-manager jetstack/cert-manager \
  --namespace cert-manager \
  --version v1.13.0 \
  --set installCRDs=true
```

### Configuring Let's Encrypt

Create a ClusterIssuer for Let's Encrypt:

```yaml
# letsencrypt-prod.yaml
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-prod
spec:
  acme:
    # Production Let's Encrypt server
    server: https://acme-v02.api.letsencrypt.org/directory
    email: admin@yourdomain.com
    privateKeySecretRef:
      name: letsencrypt-prod
    solvers:
    - http01:
        ingress:
          class: nginx
```

Apply the ClusterIssuer:

```bash
kubectl apply -f letsencrypt-prod.yaml
```

For staging/testing, use the Let's Encrypt staging server:

```yaml
# letsencrypt-staging.yaml
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-staging
spec:
  acme:
    # Staging Let's Encrypt server (higher rate limits)
    server: https://acme-staging-v02.api.letsencrypt.org/directory
    email: admin@yourdomain.com
    privateKeySecretRef:
      name: letsencrypt-staging
    solvers:
    - http01:
        ingress:
          class: nginx
```

### Configuring Ingress with TLS

Update your `values.yaml`:

```yaml
ingress:
  enabled: true
  className: nginx
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-prod
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    nginx.ingress.kubernetes.io/force-ssl-redirect: "true"
  hosts:
    - host: api.yourdomain.com
      paths:
        - path: /api
          pathType: Prefix
          service: backend
        - path: /
          pathType: Prefix
          service: frontend
  tls:
    - secretName: ml-platform-tls
      hosts:
        - api.yourdomain.com
```

Deploy with Helm:

```bash
helm upgrade --install ml-platform ./helm \
  --set ingress.enabled=true \
  --set ingress.hosts[0].host=api.yourdomain.com \
  --set ingress.tls[0].secretName=ml-platform-tls \
  --set ingress.tls[0].hosts[0]=api.yourdomain.com
```

### Enabling HTTPS Enforcement in Application

Set the environment variable in your deployment:

```yaml
# In values.yaml
backend:
  env:
    HTTPS_ONLY: "true"
```

Or via Helm:

```bash
helm upgrade ml-platform ./helm \
  --set backend.env.HTTPS_ONLY=true
```

## Certificate Management

### Viewing Certificate Status

```bash
# Check certificate status
kubectl get certificate -n default

# Describe certificate for details
kubectl describe certificate ml-platform-tls

# Check certificate request
kubectl get certificaterequest -n default

# View cert-manager logs
kubectl logs -n cert-manager deployment/cert-manager
```

### Certificate Renewal

cert-manager automatically renews certificates before they expire (typically 30 days before expiration).

To manually trigger renewal:

```bash
# Delete the secret to force renewal
kubectl delete secret ml-platform-tls

# cert-manager will automatically recreate it
```

### Testing Certificate Renewal

1. Use Let's Encrypt staging for testing:

```bash
helm upgrade ml-platform ./helm \
  --set ingress.annotations."cert-manager\.io/cluster-issuer"=letsencrypt-staging
```

2. Monitor the certificate issuance:

```bash
kubectl get certificate -w
```

3. Check the certificate details:

```bash
kubectl get secret ml-platform-tls -o jsonpath='{.data.tls\.crt}' | base64 -d | openssl x509 -text -noout
```

4. Verify HTTPS is working:

```bash
curl -v https://api.yourdomain.com/health
```

## Troubleshooting

### Certificate Not Issued

**Symptoms**: Certificate remains in "Pending" state

**Check**:

```bash
kubectl describe certificate ml-platform-tls
kubectl describe certificaterequest
kubectl logs -n cert-manager deployment/cert-manager
```

**Common causes**:
- DNS not configured correctly
- Ingress not accessible from internet
- Rate limit exceeded (use staging for testing)
- HTTP-01 challenge failed

**Solution**:
```bash
# Verify DNS
nslookup api.yourdomain.com

# Verify ingress is accessible
curl http://api.yourdomain.com/.well-known/acme-challenge/test

# Check rate limits
# Use staging issuer for testing
```

### HTTPS Redirect Loop

**Symptoms**: Browser shows "too many redirects" error

**Cause**: Ingress is terminating SSL but application thinks it's HTTP

**Solution**: Ensure X-Forwarded-Proto header is set:

```yaml
# In ingress annotations
nginx.ingress.kubernetes.io/configuration-snippet: |
  proxy_set_header X-Forwarded-Proto $scheme;
```

### Mixed Content Warnings

**Symptoms**: Browser console shows mixed content warnings

**Cause**: Frontend is loading HTTP resources on HTTPS page

**Solution**: Update frontend to use relative URLs or HTTPS URLs:

```javascript
// Bad
const API_URL = 'http://api.yourdomain.com';

// Good
const API_URL = window.location.protocol + '//api.yourdomain.com';
// Or
const API_URL = 'https://api.yourdomain.com';
```

### Certificate Expired

**Symptoms**: Browser shows certificate expired error

**Cause**: cert-manager failed to renew certificate

**Solution**:

```bash
# Check cert-manager logs
kubectl logs -n cert-manager deployment/cert-manager

# Force renewal
kubectl delete secret ml-platform-tls

# Wait for new certificate
kubectl get certificate -w
```

## Security Best Practices

### HSTS Configuration

The application sets HSTS headers when `HTTPS_ONLY=true`:

```
Strict-Transport-Security: max-age=31536000; includeSubDomains; preload
```

- `max-age=31536000`: Browser remembers for 1 year
- `includeSubDomains`: Apply to all subdomains
- `preload`: Eligible for browser HSTS preload list

### HSTS Preload

To submit your domain to the HSTS preload list:

1. Ensure HSTS header is set with `preload` directive
2. Visit https://hstspreload.org/
3. Submit your domain
4. Wait for inclusion in browser preload lists

**Warning**: HSTS preload is difficult to undo. Test thoroughly before submitting.

### Certificate Pinning

For high-security applications, consider certificate pinning:

```python
# Example using requests library
import requests
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.ssl_ import create_urllib3_context

class PinnedHTTPAdapter(HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        context = create_urllib3_context()
        # Pin to specific certificate
        context.load_verify_locations('/path/to/cert.pem')
        kwargs['ssl_context'] = context
        return super().init_poolmanager(*args, **kwargs)
```

### Monitoring Certificate Expiration

Set up alerts for certificate expiration:

```yaml
# Prometheus alert rule
- alert: CertificateExpiringSoon
  expr: |
    (certmanager_certificate_expiration_timestamp_seconds - time()) / 86400 < 30
  for: 1h
  labels:
    severity: warning
  annotations:
    summary: "Certificate expiring soon"
    description: "Certificate {{ $labels.name }} expires in {{ $value }} days"
```

## References

- [cert-manager Documentation](https://cert-manager.io/docs/)
- [Let's Encrypt Documentation](https://letsencrypt.org/docs/)
- [NGINX Ingress Controller](https://kubernetes.github.io/ingress-nginx/)
- [HSTS Preload List](https://hstspreload.org/)
- [Mozilla SSL Configuration Generator](https://ssl-config.mozilla.org/)
