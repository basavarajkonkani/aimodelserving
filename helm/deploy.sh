#!/bin/bash

# ML Platform Helm Deployment Script
# This script helps deploy and manage the ML Platform Helm chart

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Default values
NAMESPACE="ml-platform"
RELEASE_NAME="ml-platform"
ENVIRONMENT="staging"

# Function to print colored output
print_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check prerequisites
check_prerequisites() {
    print_info "Checking prerequisites..."
    
    if ! command -v kubectl &> /dev/null; then
        print_error "kubectl not found. Please install kubectl."
        exit 1
    fi
    
    if ! command -v helm &> /dev/null; then
        print_error "helm not found. Please install Helm 3.8+."
        exit 1
    fi
    
    # Check kubectl connection
    if ! kubectl cluster-info &> /dev/null; then
        print_error "Cannot connect to Kubernetes cluster. Check your kubeconfig."
        exit 1
    fi
    
    print_info "Prerequisites check passed!"
}

# Function to add Helm repositories
add_helm_repos() {
    print_info "Adding Helm repositories..."
    helm repo add bitnami https://charts.bitnami.com/bitnami || true
    helm repo update
    print_info "Helm repositories updated!"
}

# Function to create namespace
create_namespace() {
    if kubectl get namespace "$NAMESPACE" &> /dev/null; then
        print_info "Namespace $NAMESPACE already exists."
    else
        print_info "Creating namespace $NAMESPACE..."
        kubectl create namespace "$NAMESPACE"
    fi
}

# Function to create secrets
create_secrets() {
    print_warn "Creating secrets..."
    print_warn "IMPORTANT: You should update these with secure values!"
    
    read -p "Do you want to create/update secrets? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        print_info "Skipping secret creation."
        return
    fi
    
    # Prompt for passwords
    read -sp "Enter PostgreSQL password: " POSTGRES_PASSWORD
    echo
    read -sp "Enter Redis password: " REDIS_PASSWORD
    echo
    read -sp "Enter JWT secret (32+ characters): " JWT_SECRET
    echo
    read -p "Enter S3 bucket name (optional): " S3_BUCKET
    read -p "Enter AWS Access Key ID (optional): " AWS_ACCESS_KEY
    read -sp "Enter AWS Secret Access Key (optional): " AWS_SECRET_KEY
    echo
    
    kubectl create secret generic "${RELEASE_NAME}-secrets" \
        --namespace "$NAMESPACE" \
        --from-literal=postgres-password="$POSTGRES_PASSWORD" \
        --from-literal=redis-password="$REDIS_PASSWORD" \
        --from-literal=jwt-secret="$JWT_SECRET" \
        --from-literal=s3-bucket-name="${S3_BUCKET:-ml-models}" \
        --from-literal=aws-access-key-id="${AWS_ACCESS_KEY:-}" \
        --from-literal=aws-secret-access-key="${AWS_SECRET_KEY:-}" \
        --from-literal=oauth-client-id="" \
        --from-literal=oauth-client-secret="" \
        --dry-run=client -o yaml | kubectl apply -f -
    
    print_info "Secrets created/updated!"
}

# Function to install/upgrade chart
install_chart() {
    local values_file="values-${ENVIRONMENT}.yaml"
    
    if [ ! -f "$values_file" ]; then
        print_warn "Values file $values_file not found, using values.yaml"
        values_file="values.yaml"
    fi
    
    print_info "Installing/upgrading chart with $values_file..."
    
    helm upgrade --install "$RELEASE_NAME" . \
        --namespace "$NAMESPACE" \
        --values "$values_file" \
        --wait \
        --timeout 10m
    
    print_info "Chart installed/upgraded successfully!"
}

# Function to check deployment status
check_status() {
    print_info "Checking deployment status..."
    
    echo ""
    print_info "Pods:"
    kubectl get pods -n "$NAMESPACE"
    
    echo ""
    print_info "Services:"
    kubectl get svc -n "$NAMESPACE"
    
    echo ""
    print_info "Ingress:"
    kubectl get ingress -n "$NAMESPACE"
    
    echo ""
    print_info "HPA:"
    kubectl get hpa -n "$NAMESPACE"
}

# Function to create admin user
create_admin() {
    print_info "Creating admin user..."
    
    local backend_pod=$(kubectl get pods -n "$NAMESPACE" -l app.kubernetes.io/component=backend -o jsonpath='{.items[0].metadata.name}')
    
    if [ -z "$backend_pod" ]; then
        print_error "Backend pod not found!"
        exit 1
    fi
    
    kubectl exec -it -n "$NAMESPACE" "$backend_pod" -- python create_admin.py
    print_info "Admin user created!"
}

# Function to show logs
show_logs() {
    local component=${1:-backend}
    print_info "Showing logs for $component..."
    kubectl logs -n "$NAMESPACE" -l "app.kubernetes.io/component=$component" --tail=100 -f
}

# Function to port forward
port_forward() {
    print_info "Setting up port forwarding..."
    print_info "Frontend will be available at http://localhost:3000"
    print_info "Backend will be available at http://localhost:8000"
    print_info "Press Ctrl+C to stop"
    
    kubectl port-forward -n "$NAMESPACE" svc/"${RELEASE_NAME}-frontend" 3000:80 &
    PF_FRONTEND_PID=$!
    
    kubectl port-forward -n "$NAMESPACE" svc/"${RELEASE_NAME}-backend" 8000:8000 &
    PF_BACKEND_PID=$!
    
    # Wait for Ctrl+C
    trap "kill $PF_FRONTEND_PID $PF_BACKEND_PID 2>/dev/null" EXIT
    wait
}

# Function to uninstall
uninstall() {
    print_warn "This will uninstall the release and optionally delete PVCs."
    read -p "Are you sure? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        print_info "Uninstall cancelled."
        return
    fi
    
    print_info "Uninstalling release..."
    helm uninstall "$RELEASE_NAME" -n "$NAMESPACE"
    
    read -p "Delete PVCs? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        kubectl delete pvc -n "$NAMESPACE" --all
        print_info "PVCs deleted."
    fi
    
    print_info "Uninstall complete!"
}

# Function to show help
show_help() {
    cat << EOF
ML Platform Helm Deployment Script

Usage: $0 [COMMAND] [OPTIONS]

Commands:
    install         Install/upgrade the chart (default)
    status          Check deployment status
    admin           Create admin user
    logs [COMPONENT] Show logs (default: backend)
    forward         Set up port forwarding
    uninstall       Uninstall the release
    help            Show this help message

Options:
    -n, --namespace NAMESPACE    Kubernetes namespace (default: ml-platform)
    -r, --release RELEASE        Helm release name (default: ml-platform)
    -e, --environment ENV        Environment: staging or prod (default: staging)

Examples:
    $0 install -e prod
    $0 status
    $0 logs frontend
    $0 forward
    $0 admin
    $0 uninstall

EOF
}

# Parse command line arguments
COMMAND="install"
while [[ $# -gt 0 ]]; do
    case $1 in
        install|status|admin|logs|forward|uninstall|help)
            COMMAND=$1
            shift
            ;;
        -n|--namespace)
            NAMESPACE="$2"
            shift 2
            ;;
        -r|--release)
            RELEASE_NAME="$2"
            shift 2
            ;;
        -e|--environment)
            ENVIRONMENT="$2"
            shift 2
            ;;
        *)
            LOG_COMPONENT="$1"
            shift
            ;;
    esac
done

# Main execution
case $COMMAND in
    install)
        check_prerequisites
        add_helm_repos
        create_namespace
        create_secrets
        install_chart
        check_status
        print_info "Deployment complete!"
        print_info "Run '$0 admin' to create an admin user."
        print_info "Run '$0 forward' to access the application locally."
        ;;
    status)
        check_status
        ;;
    admin)
        create_admin
        ;;
    logs)
        show_logs "${LOG_COMPONENT:-backend}"
        ;;
    forward)
        port_forward
        ;;
    uninstall)
        uninstall
        ;;
    help)
        show_help
        ;;
    *)
        print_error "Unknown command: $COMMAND"
        show_help
        exit 1
        ;;
esac
