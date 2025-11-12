#!/bin/bash

# AI Model Serving System - Deployment Script
# This script initializes and starts the entire system

set -e

echo "========================================="
echo "AI Model Serving System - Deployment"
echo "========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to print colored output
print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    print_error "Docker is not installed. Please install Docker first."
    exit 1
fi
print_success "Docker is installed"

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    print_error "Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi
print_success "Docker Compose is installed"

# Check if .env file exists, if not copy from .env.example
if [ ! -f .env ]; then
    print_warning ".env file not found. Creating from .env.example..."
    cp .env.example .env
    print_warning "Please update .env file with your configuration before proceeding."
    echo ""
    read -p "Press Enter to continue after updating .env file..."
fi
print_success ".env file exists"

# Stop any running containers
echo ""
echo "Stopping any running containers..."
docker-compose down

# Build and start services
echo ""
echo "Building and starting services..."
docker-compose up -d --build

# Wait for database to be ready
echo ""
echo "Waiting for database to be ready..."
sleep 10

# Check if database is healthy
if docker exec mlserving_db pg_isready -U user -d mlserving > /dev/null 2>&1; then
    print_success "Database is ready"
else
    print_error "Database is not ready. Please check logs with: docker logs mlserving_db"
    exit 1
fi

# Run database migrations
echo ""
echo "Running database migrations..."
docker exec mlserving_backend alembic upgrade head
print_success "Database migrations completed"

# Create admin user
echo ""
echo "Creating admin user..."
echo "Default credentials:"
echo "  Username: admin"
echo "  Password: admin123"
echo "  Email: admin@example.com"
echo ""
read -p "Do you want to create the default admin user? (y/n): " create_admin

if [ "$create_admin" = "y" ] || [ "$create_admin" = "Y" ]; then
    docker exec -it mlserving_backend python create_admin.py
    print_success "Admin user creation completed"
else
    print_warning "Skipped admin user creation"
fi

# Display service status
echo ""
echo "========================================="
echo "Deployment Complete!"
echo "========================================="
echo ""
echo "Services are running:"
echo "  Frontend:    http://localhost:3000"
echo "  Backend API: http://localhost:8000"
echo "  API Docs:    http://localhost:8000/docs"
echo "  Prometheus:  http://localhost:9090"
echo ""
echo "Database:"
echo "  PostgreSQL:  localhost:5432"
echo "  Redis:       localhost:6379"
echo ""
echo "To view logs:"
echo "  docker-compose logs -f"
echo ""
echo "To stop services:"
echo "  docker-compose down"
echo ""
print_success "System is ready!"
