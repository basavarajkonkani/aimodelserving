#!/bin/bash

# Load Testing Runner Script
# Provides convenient commands for running different load test scenarios

set -e

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Default values
HOST="${HOST:-http://localhost:8000}"
RESULTS_DIR="load_test_results"

# Create results directory
mkdir -p "$RESULTS_DIR"

print_header() {
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}$1${NC}"
    echo -e "${GREEN}========================================${NC}"
}

print_info() {
    echo -e "${YELLOW}ℹ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

# Check if backend is running
check_backend() {
    print_info "Checking if backend is running at $HOST..."
    if curl -s -f "$HOST/docs" > /dev/null 2>&1; then
        print_success "Backend is running"
        return 0
    else
        print_error "Backend is not running at $HOST"
        print_info "Start the backend with: docker-compose up -d"
        return 1
    fi
}

# Run throughput test (50 req/s target)
run_throughput_test() {
    print_header "Running Throughput Test (Target: 50 req/s)"
    print_info "Users: 50, Spawn rate: 10, Duration: 120s"
    
    locust -f tests/locustfile.py \
        --host="$HOST" \
        --users 50 \
        --spawn-rate 10 \
        --run-time 120s \
        --headless \
        --csv="$RESULTS_DIR/throughput_test" \
        --html="$RESULTS_DIR/throughput_test.html"
    
    print_success "Throughput test completed. Results saved to $RESULTS_DIR/"
}

# Run latency test
run_latency_test() {
    print_header "Running Latency Test (Target: p95 < 5s)"
    print_info "Users: 30, Spawn rate: 5, Duration: 300s"
    
    locust -f tests/locustfile.py \
        --host="$HOST" \
        --users 30 \
        --spawn-rate 5 \
        --run-time 300s \
        --headless \
        LatencyMeasurementUser \
        --csv="$RESULTS_DIR/latency_test" \
        --html="$RESULTS_DIR/latency_test.html"
    
    print_success "Latency test completed. Results saved to $RESULTS_DIR/"
}

# Run concurrent deployment test
run_concurrent_test() {
    print_header "Running Concurrent Model Management Test"
    print_info "Users: 20, Spawn rate: 5, Duration: 180s"
    
    locust -f tests/locustfile.py \
        --host="$HOST" \
        --users 20 \
        --spawn-rate 5 \
        --run-time 180s \
        --headless \
        ModelManagementUser \
        --csv="$RESULTS_DIR/concurrent_test" \
        --html="$RESULTS_DIR/concurrent_test.html"
    
    print_success "Concurrent test completed. Results saved to $RESULTS_DIR/"
}

# Run stress test
run_stress_test() {
    print_header "Running Stress Test"
    print_info "Users: 100, Spawn rate: 10, Duration: 300s"
    print_info "WARNING: This test will push the system to its limits"
    
    locust -f tests/locustfile.py \
        --host="$HOST" \
        --users 100 \
        --spawn-rate 10 \
        --run-time 300s \
        --headless \
        --csv="$RESULTS_DIR/stress_test" \
        --html="$RESULTS_DIR/stress_test.html"
    
    print_success "Stress test completed. Results saved to $RESULTS_DIR/"
}

# Run quick smoke test
run_smoke_test() {
    print_header "Running Quick Smoke Test"
    print_info "Users: 10, Spawn rate: 2, Duration: 30s"
    
    locust -f tests/locustfile.py \
        --host="$HOST" \
        --users 10 \
        --spawn-rate 2 \
        --run-time 30s \
        --headless \
        --csv="$RESULTS_DIR/smoke_test" \
        --html="$RESULTS_DIR/smoke_test.html"
    
    print_success "Smoke test completed. Results saved to $RESULTS_DIR/"
}

# Run all tests
run_all_tests() {
    print_header "Running All Load Tests"
    
    run_smoke_test
    echo ""
    run_throughput_test
    echo ""
    run_latency_test
    echo ""
    run_concurrent_test
    
    print_success "All tests completed! Check $RESULTS_DIR/ for detailed results"
}

# Show usage
show_usage() {
    cat << EOF
Usage: $0 [command]

Commands:
    smoke       Run quick smoke test (10 users, 30s)
    throughput  Run throughput test (50 users, 120s) - Tests 50 req/s target
    latency     Run latency test (30 users, 300s) - Tests p95 latency
    concurrent  Run concurrent deployment test (20 users, 180s)
    stress      Run stress test (100 users, 300s)
    all         Run all tests sequentially
    help        Show this help message

Environment Variables:
    HOST        Backend URL (default: http://localhost:8000)

Examples:
    # Run throughput test
    $0 throughput

    # Run all tests against production
    HOST=https://api.example.com $0 all

    # Run smoke test
    $0 smoke

EOF
}

# Main script
main() {
    # Check if locust is installed
    if ! command -v locust &> /dev/null; then
        print_error "Locust is not installed"
        print_info "Install with: pip install locust==2.20.0"
        exit 1
    fi
    
    # Check backend
    if ! check_backend; then
        exit 1
    fi
    
    echo ""
    
    # Parse command
    case "${1:-help}" in
        smoke)
            run_smoke_test
            ;;
        throughput)
            run_throughput_test
            ;;
        latency)
            run_latency_test
            ;;
        concurrent)
            run_concurrent_test
            ;;
        stress)
            run_stress_test
            ;;
        all)
            run_all_tests
            ;;
        help|--help|-h)
            show_usage
            ;;
        *)
            print_error "Unknown command: $1"
            echo ""
            show_usage
            exit 1
            ;;
    esac
}

# Run main function
main "$@"
