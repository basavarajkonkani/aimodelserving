/**
 * K6 Load Testing Script for AI Model Serving System
 * 
 * This script provides an alternative to Locust for load testing.
 * K6 is a modern load testing tool with better performance for high-load scenarios.
 * 
 * Installation:
 *   brew install k6  (macOS)
 *   or download from https://k6.io/docs/getting-started/installation/
 * 
 * Usage:
 *   k6 run tests/k6_load_test.js
 *   k6 run --vus 50 --duration 120s tests/k6_load_test.js
 */

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend, Counter } from 'k6/metrics';

// Custom metrics
const errorRate = new Rate('errors');
const inferenceLatency = new Trend('inference_latency');
const batchInferenceLatency = new Trend('batch_inference_latency');
const requestCounter = new Counter('requests_total');

// Configuration
const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const TEST_USERNAME = __ENV.TEST_USERNAME || 'admin';
const TEST_PASSWORD = __ENV.TEST_PASSWORD || 'admin123';

// Test scenarios
export const options = {
    scenarios: {
        // Throughput test: 50 req/s target
        throughput_test: {
            executor: 'constant-arrival-rate',
            rate: 50,  // 50 requests per second
            timeUnit: '1s',
            duration: '120s',
            preAllocatedVUs: 50,
            maxVUs: 100,
            exec: 'inferenceTest',
        },
        
        // Latency measurement test
        latency_test: {
            executor: 'ramping-vus',
            startVUs: 0,
            stages: [
                { duration: '30s', target: 10 },
                { duration: '60s', target: 30 },
                { duration: '120s', target: 30 },
                { duration: '30s', target: 0 },
            ],
            exec: 'latencyMeasurement',
        },
        
        // Concurrent model management
        concurrent_management: {
            executor: 'shared-iterations',
            vus: 20,
            iterations: 200,
            maxDuration: '180s',
            exec: 'modelManagement',
        },
    },
    
    thresholds: {
        // Performance targets from requirements
        'http_req_duration{scenario:throughput_test}': ['p(95)<5000'],  // p95 < 5s
        'http_reqs': ['rate>=50'],  // 50 req/s minimum
        'errors': ['rate<0.01'],  // Error rate < 1%
        'http_req_failed': ['rate<0.01'],  // Failed requests < 1%
    },
};

// Global state
let authToken = null;
let modelNames = [];

// Setup function - runs once before tests
export function setup() {
    console.log('Setting up test environment...');
    
    // Authenticate
    const loginRes = http.post(`${BASE_URL}/api/auth/login`, JSON.stringify({
        username: TEST_USERNAME,
        password: TEST_PASSWORD,
    }), {
        headers: { 'Content-Type': 'application/json' },
    });
    
    if (loginRes.status === 200) {
        const token = loginRes.json('access_token');
        console.log('✓ Authentication successful');
        
        // Get available models
        const modelsRes = http.get(`${BASE_URL}/api/models`, {
            headers: { 'Authorization': `Bearer ${token}` },
        });
        
        if (modelsRes.status === 200) {
            const models = modelsRes.json('models') || [];
            const activeModels = models.filter(m => m.is_active).map(m => m.name);
            console.log(`✓ Found ${activeModels.length} active models`);
            
            return {
                token: token,
                modelNames: activeModels,
            };
        }
    }
    
    console.log('✗ Setup failed - tests may not work correctly');
    return { token: null, modelNames: [] };
}

// Inference test scenario
export function inferenceTest(data) {
    if (!data.token || data.modelNames.length === 0) {
        return;
    }
    
    const modelName = data.modelNames[Math.floor(Math.random() * data.modelNames.length)];
    const inferenceData = {
        inputs: {
            text: 'This is a test message for inference',
        },
    };
    
    const params = {
        headers: {
            'Authorization': `Bearer ${data.token}`,
            'Content-Type': 'application/json',
        },
        tags: { name: 'predict_single' },
    };
    
    const res = http.post(
        `${BASE_URL}/api/v1/models/${modelName}/predict`,
        JSON.stringify(inferenceData),
        params
    );
    
    requestCounter.add(1);
    inferenceLatency.add(res.timings.duration);
    
    const success = check(res, {
        'status is 200': (r) => r.status === 200,
        'has predictions': (r) => r.json('predictions') !== undefined,
        'latency < 5s': (r) => r.timings.duration < 5000,
    });
    
    errorRate.add(!success);
    
    sleep(Math.random() * 0.5);  // Random sleep 0-0.5s
}

// Latency measurement scenario
export function latencyMeasurement(data) {
    if (!data.token || data.modelNames.length === 0) {
        return;
    }
    
    const modelName = data.modelNames[Math.floor(Math.random() * data.modelNames.length)];
    
    // Test single inference
    const singleRes = http.post(
        `${BASE_URL}/api/v1/models/${modelName}/predict`,
        JSON.stringify({
            inputs: { text: 'Latency test message' },
        }),
        {
            headers: {
                'Authorization': `Bearer ${data.token}`,
                'Content-Type': 'application/json',
            },
            tags: { name: 'latency_single' },
        }
    );
    
    inferenceLatency.add(singleRes.timings.duration);
    
    check(singleRes, {
        'single inference successful': (r) => r.status === 200,
    });
    
    // Test batch inference
    const batchSize = Math.floor(Math.random() * 40) + 10;  // 10-50 samples
    const batchData = {
        inputs: Array(batchSize).fill({ text: 'Batch test message' }),
    };
    
    const batchRes = http.post(
        `${BASE_URL}/api/v1/models/${modelName}/predict/batch`,
        JSON.stringify(batchData),
        {
            headers: {
                'Authorization': `Bearer ${data.token}`,
                'Content-Type': 'application/json',
            },
            tags: { name: 'latency_batch' },
        }
    );
    
    batchInferenceLatency.add(batchRes.timings.duration);
    
    check(batchRes, {
        'batch inference successful': (r) => r.status === 200,
        'batch latency reasonable': (r) => r.timings.duration < 10000,
    });
    
    sleep(1);
}

// Model management scenario
export function modelManagement(data) {
    if (!data.token) {
        return;
    }
    
    const params = {
        headers: { 'Authorization': `Bearer ${data.token}` },
        tags: { name: 'model_management' },
    };
    
    // List models
    const listRes = http.get(`${BASE_URL}/api/models?skip=0&limit=20`, params);
    check(listRes, {
        'list models successful': (r) => r.status === 200,
    });
    
    // Search models
    const searchTerms = ['classifier', 'regression', 'pytorch', 'tensorflow'];
    const searchTerm = searchTerms[Math.floor(Math.random() * searchTerms.length)];
    const searchRes = http.get(`${BASE_URL}/api/models?search=${searchTerm}`, params);
    check(searchRes, {
        'search models successful': (r) => r.status === 200,
    });
    
    // Get system metrics
    const metricsRes = http.get(`${BASE_URL}/api/metrics/system`, params);
    check(metricsRes, {
        'get metrics successful': (r) => r.status === 200,
    });
    
    // Get logs
    const logsRes = http.get(`${BASE_URL}/api/logs?skip=0&limit=50`, params);
    check(logsRes, {
        'get logs successful': (r) => r.status === 200,
    });
    
    sleep(Math.random() * 3 + 2);  // Random sleep 2-5s
}

// Teardown function - runs once after tests
export function teardown(data) {
    console.log('\n' + '='.repeat(60));
    console.log('K6 LOAD TEST SUMMARY');
    console.log('='.repeat(60));
}

// Default function for simple runs
export default function(data) {
    inferenceTest(data);
}

/**
 * Example commands:
 * 
 * # Run with default settings
 * k6 run tests/k6_load_test.js
 * 
 * # Run throughput test only
 * k6 run --scenarios throughput_test tests/k6_load_test.js
 * 
 * # Run with custom VUs and duration
 * k6 run --vus 50 --duration 120s tests/k6_load_test.js
 * 
 * # Run with custom base URL
 * k6 run -e BASE_URL=https://api.example.com tests/k6_load_test.js
 * 
 * # Output results to JSON
 * k6 run --out json=results.json tests/k6_load_test.js
 * 
 * # Run with cloud output (requires k6 cloud account)
 * k6 run --out cloud tests/k6_load_test.js
 */
