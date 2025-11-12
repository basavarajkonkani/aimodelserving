# AI Model Serving System

A comprehensive platform for deploying, managing, and serving machine learning models with a web-based dashboard. Built with FastAPI, React, and BentoML.

## Features

- 🚀 **Easy Model Deployment**: Upload and deploy ML models with a few clicks
- 🔄 **Version Management**: Manage multiple versions of models with A/B testing support
- 🎯 **Multi-Framework Support**: TensorFlow, PyTorch, and Scikit-learn
- 🔐 **Role-Based Access Control**: Admin, Developer, and Viewer roles
- 📊 **Real-Time Monitoring**: Track performance metrics and logs
- 🌐 **RESTful API**: Auto-generated inference endpoints
- 🐳 **Docker Ready**: Easy deployment with Docker Compose
- ☁️ **Cloud Compatible**: Deploy to AWS, GCP, or Azure

## Quick Start

### Prerequisites

- Docker 20.10+
- Docker Compose 2.0+

### Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd ai-model-serving-system
   ```

2. Run the deployment script:
   ```bash
   ./deploy.sh
   ```

3. Access the application:
   - Dashboard: http://localhost:3000
   - API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

4. Login with default credentials:
   - Username: `admin`
   - Password: `admin123`

## Architecture

```
┌─────────────────┐
│  React Frontend │
│  (Dashboard)    │
└────────┬────────┘
         │
         │ HTTPS/JWT
         ▼
┌─────────────────┐
│  FastAPI        │
│  (API Gateway)  │
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
┌────────┐ ┌──────────┐
│BentoML │ │PostgreSQL│
│Services│ │  Redis   │
└────────┘ └──────────┘
```

## Technology Stack

### Backend
- **FastAPI**: Modern Python web framework
- **SQLAlchemy**: ORM for database operations
- **BentoML**: ML model serving framework
- **PostgreSQL**: Primary database
- **Redis**: Caching and rate limiting
- **Prometheus**: Metrics collection

### Frontend
- **React 18**: UI framework
- **TypeScript**: Type-safe JavaScript
- **Tailwind CSS**: Utility-first CSS
- **Recharts**: Data visualization
- **Axios**: HTTP client

## Documentation

- [Deployment Guide](DEPLOYMENT.md) - Comprehensive deployment instructions
- [API Documentation](http://localhost:8000/docs) - Interactive API docs (when running)
- [Performance Testing Guide](backend/tests/PERFORMANCE_TESTING.md) - Load testing and performance validation
- [Architecture Design](.kiro/specs/ai-model-serving/design.md) - System design document
- [Requirements](.kiro/specs/ai-model-serving/requirements.md) - Feature requirements

## Usage

### Uploading a Model

1. Navigate to the Models page
2. Click "Upload Model"
3. Fill in model details:
   - Name
   - Framework (TensorFlow/PyTorch/Scikit-learn)
   - Version
   - Description
   - Input schema
4. Select model file
5. Click "Upload"

### Testing a Model

1. Go to Model Detail page
2. Use the API Tester panel
3. Enter test input data
4. Click "Test Prediction"
5. View results

### Making API Calls

```bash
# Login to get JWT token
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}'

# Make prediction
curl -X POST http://localhost:8000/api/v1/models/my-model/predict \
  -H "Authorization: Bearer <your-token>" \
  -H "Content-Type: application/json" \
  -d '{"inputs": {"feature1": 1.0, "feature2": 2.0}}'
```

## Configuration

### Environment Variables

Create a `.env` file from the template:

```bash
cp .env.example .env
```

Key configuration options:

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/mlserving

# Storage (local or s3)
STORAGE_TYPE=local
LOCAL_STORAGE_PATH=/data/models

# Security
JWT_SECRET=your-secret-key-change-in-production

# Limits
MAX_MODEL_SIZE_GB=5
```

See [DEPLOYMENT.md](DEPLOYMENT.md) for complete configuration options.

## Development

### Backend Development

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend Development

```bash
cd frontend
npm install
npm run dev
```

### Running Tests

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test

# Performance/Load tests
cd backend
./tests/run_load_tests.sh smoke  # Quick smoke test
./tests/run_load_tests.sh all    # Run all performance tests
```

See [Performance Testing Guide](backend/tests/PERFORMANCE_TESTING.md) for detailed information.

## API Endpoints

### Authentication
- `POST /api/auth/login` - Login and get JWT token
- `POST /api/auth/refresh` - Refresh token
- `GET /api/auth/me` - Get current user

### Models
- `GET /api/models` - List all models
- `POST /api/models` - Upload new model
- `GET /api/models/{id}` - Get model details
- `PUT /api/models/{id}` - Update model
- `DELETE /api/models/{id}` - Delete model

### Inference
- `POST /api/v1/models/{name}/predict` - Single prediction
- `POST /api/v1/models/{name}/predict/batch` - Batch prediction

### Monitoring
- `GET /api/metrics/models/{id}` - Model metrics
- `GET /api/metrics/system` - System metrics
- `GET /api/logs` - Query logs

## Monitoring

### Prometheus Metrics

Access Prometheus at http://localhost:9090

Key metrics:
- Request latency
- Request count per model
- Error rates
- Active model instances

### Logs

View logs with Docker Compose:

```bash
# All services
docker-compose logs -f

# Specific service
docker logs -f mlserving_backend
```

## Deployment

### Local Development
```bash
./deploy.sh
```

### Production
See [DEPLOYMENT.md](DEPLOYMENT.md) for:
- Docker Compose production setup
- AWS deployment guide
- Security best practices
- Backup and restore procedures

## Troubleshooting

### Common Issues

**Database connection failed**
```bash
docker exec mlserving_db pg_isready -U user -d mlserving
```

**Backend not starting**
```bash
docker logs mlserving_backend
```

**Frontend cannot connect**
- Check `VITE_API_URL` in frontend environment
- Verify backend is running at http://localhost:8000

See [DEPLOYMENT.md](DEPLOYMENT.md#troubleshooting) for more solutions.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## Security

- Change default passwords immediately
- Use strong JWT secrets in production
- Enable HTTPS for all external communication
- Regularly update dependencies
- Follow security best practices in [DEPLOYMENT.md](DEPLOYMENT.md#security-considerations)

## License

[Your License Here]

## Support

For issues and questions:
- Check [DEPLOYMENT.md](DEPLOYMENT.md#troubleshooting)
- Review API docs at `/docs`
- Open an issue on GitHub

## Acknowledgments

- Built with [FastAPI](https://fastapi.tiangolo.com/)
- Model serving by [BentoML](https://www.bentoml.com/)
- UI powered by [React](https://react.dev/)
