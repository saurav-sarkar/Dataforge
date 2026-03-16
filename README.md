# DataForge AI - DASM Module
## Data Acquisition & Structuring Module

[![Python Version](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109.0-green.svg)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18.1-blue.svg)](https://www.postgresql.org/)
[![License](https://img.shields.io/badge/license-Proprietary-red.svg)](LICENSE)

**Transform raw CSV/Excel files into governed, structured datasets ready for ERP migration.**

---

## 🎯 Overview

DASM is the foundational module of DataForge AI that converts unstructured, multi-source data files into clean, governed, canonical datasets. It handles the chaos of ERP data conversion with deterministic rules, AI-assisted intelligence, and complete audit trails.

### Key Features

- ✅ **Multi-source ingestion**: CSV, Excel with automatic schema detection
- ✅ **Smart transformations**: 8 operation types (split, merge, swap, shift, etc.)
- ✅ **Row-level precision**: Fix delimiter breaks and column shifts
- ✅ **Quality gates**: Automated readiness checks
- ✅ **Complete governance**: Full audit trail and lineage tracking
- ✅ **Reusable templates**: Apply approved transformations consistently
- ✅ **Async processing**: Celery-based materialization for 10K row datasets
- ✅ **Real-time monitoring**: Prometheus, Grafana, ELK stack integration

---

## 🚀 Quick Start

### Prerequisites
- Docker Desktop (Windows/Linux)
- Git
- Make (Windows: use Git Bash or WSL)
- 8GB RAM minimum
- 20GB disk space

### Installation

```bash
# 1. Clone repository
cd C:\MyWorkspace\DataForgeAI\dataforgeAI-repos
git clone <repository-url> df-DASM
cd df-DASM

# 2. Initialize environment
make init

# 3. Configure .env file
# Edit .env and update:
#   - AUTH0_DOMAIN
#   - AUTH0_API_IDENTIFIER
#   - All passwords

# 4. Start services
make dev

# 5. Initialize databases
make db-migrate
make minio-setup

# 6. Verify deployment
make health
```

### Access Points

| Service | URL | Credentials |
|---------|-----|-------------|
| API Documentation | http://localhost:8000/docs | - |
| Grafana Dashboard | http://localhost:3000 | admin/admin |
| Kibana Logs | http://localhost:5601 | - |
| Flower (Celery) | http://localhost:5555 | admin/flower_admin |
| MinIO Console | http://localhost:9001 | minioadmin/minioadmin123 |

---

## 📖 Documentation

| Document | Purpose |
|----------|---------|
| [DEPLOYMENT_COMPLETE_GUIDE.md](./DEPLOYMENT_COMPLETE_GUIDE.md) | Complete deployment instructions |
| [OpenAPI Specification](./DASM_Complete_OpenAPI_Spec.yaml) | Full API reference |
| [Worker Implementation](./DASM_Worker_Implementation_Guide.md) | Materialization algorithms |
| [Gap Analysis](./DASM_Gap_Analysis_and_Roadmap.md) | Implementation roadmap |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Client Layer                         │
│                  (Web UI / API Clients)                     │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                     Nginx (Reverse Proxy)                   │
└────────────────────────┬────────────────────────────────────┘
                         │
          ┌──────────────┴──────────────┐
          │                             │
          ▼                             ▼
┌──────────────────────┐      ┌──────────────────────┐
│  FastAPI Application │      │   Celery Workers     │
│  - REST API          │      │  - Materialization   │
│  - Auth0 Integration │      │  - Profiling         │
│  - Validation        │      │  - Anomaly Detection │
└─────────┬────────────┘      └──────────┬───────────┘
          │                              │
          │         ┌────────────────────┘
          │         │
          ▼         ▼
┌─────────────────────────────────────────────────────────────┐
│                     Data Layer                              │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ PostgreSQL  │  │ PostgreSQL   │  │     MinIO        │  │
│  │ (Platform)  │  │ (Client Data)│  │ (Object Storage) │  │
│  └─────────────┘  └──────────────┘  └──────────────────┘  │
└─────────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────┐
│                   Monitoring & Logging                      │
│  ┌─────────────┐  ┌──────────┐  ┌────────────────────────┐│
│  │ Prometheus  │  │ Grafana  │  │  ELK Stack             ││
│  │ (Metrics)   │  │(Dashboard)│ │ (Logs & Analytics)    ││
│  └─────────────┘  └──────────┘  └────────────────────────┘│
└─────────────────────────────────────────────────────────────┘
```

### Technology Stack

**Backend**
- FastAPI 0.109.0
- Python 3.11
- Celery 5.3.6
- SQLAlchemy 2.0.25

**Databases**
- PostgreSQL 18.1 (Platform & Client Data)
- Redis 7.2 (Cache & Queue)

**Storage**
- MinIO (Object Storage)

**Monitoring**
- Prometheus + Grafana
- ELK Stack (Elasticsearch, Logstash, Kibana)
- Structlog

**Authentication**
- Auth0 (OAuth 2.0 / JWT)

---

## 🛠️ Development

### Project Structure

```
df-DASM/
├── src/
│   ├── api/          # FastAPI routes & schemas
│   ├── core/         # Core configuration
│   ├── models/       # SQLAlchemy models
│   ├── services/     # Business logic
│   ├── workers/      # Celery workers
│   └── utils/        # Utilities
├── tests/            # Pytest tests
├── migrations/       # Alembic migrations
├── docker/           # Dockerfiles
├── deploy/           # Deployment scripts
├── config/           # Configuration files
└── third-party/      # External dependencies
```

### Common Commands

```bash
# Development
make dev              # Start development environment
make dev-logs         # View logs
make dev-stop         # Stop services
make restart          # Restart all services

# Database
make db-migrate       # Run migrations
make db-shell         # Connect to database
make db-backup        # Backup databases

# Testing
make test             # Run all tests
make test-unit        # Unit tests only
make test-integration # Integration tests
make test-coverage    # Generate coverage report

# Code Quality
make lint             # Run linters
make format           # Format code
make security         # Security checks

# Deployment
make deploy           # Deploy to production
make deploy-staging   # Deploy to staging
make rollback         # Rollback deployment

# Utilities
make shell-api        # API container shell
make python-shell     # Python shell with context
make clean            # Clean temporary files
```

---

## 🧪 Testing

```bash
# Run all tests
make test

# Run specific test types
make test-unit
make test-integration
make test-e2e

# Generate coverage report
make test-coverage
# Opens: htmlcov/index.html

# Test specific file
docker-compose exec api pytest tests/unit/test_operations.py -v
```

### Test Coverage Goals
- Unit Tests: >90%
- Integration Tests: >80%
- Overall: >80%

---

## 📊 Monitoring

### Prometheus Metrics
- Request rate, latency, errors
- Worker queue depth
- Database connection pool
- MinIO storage usage
- Custom business metrics

### Grafana Dashboards
Access: http://localhost:3000
- API Performance Dashboard
- Worker Performance Dashboard
- System Resources Dashboard
- Business Metrics Dashboard

### Logs (ELK Stack)
Access: http://localhost:5601
- Structured JSON logs
- Real-time log streaming
- Advanced filtering and search
- Alert configuration

---

## 🔒 Security

### Authentication
- Auth0 OAuth 2.0 / JWT
- Access token: 15 minutes (configurable)
- Refresh token: 24 hours (configurable)
- HTTPS required in production

### Data Isolation
- Separate database for client data
- Row-level security
- Encrypted at rest and in transit
- Audit logging for all access

### Security Checks
```bash
make security
```

Runs:
- Bandit (security linter)
- Safety (dependency vulnerabilities)
- Automated security scans

---

## 📦 Deployment

### Development Deployment
```bash
make dev
```

### Production Deployment
```bash
# 1. Update production .env
# 2. Run deployment
make deploy

# 3. Verify
make health
```

### Deployment Checklist
- [ ] Update .env for production
- [ ] Change all default passwords
- [ ] Configure Auth0 production tenant
- [ ] Set up SSL certificates (Nginx)
- [ ] Configure backup schedule
- [ ] Set up monitoring alerts
- [ ] Test disaster recovery
- [ ] Document runbooks

---

## 🐛 Troubleshooting

### Services won't start
```bash
# Check logs
make logs

# Check individual service
docker-compose logs api
docker-compose logs worker
docker-compose logs postgres

# Restart specific service
docker-compose restart api
```

### Database migration fails
```bash
# Check database connection
make db-shell

# Rollback migration
docker-compose exec api alembic downgrade -1

# Re-run migration
make db-migrate
```

### Worker not processing jobs
```bash
# Check worker status
docker-compose exec worker celery -A src.workers.celery_app inspect active

# Check Flower dashboard
# Visit: http://localhost:5555

# Restart worker
docker-compose restart worker
```

### Out of memory
```bash
# Check resource usage
docker stats

# Increase Docker memory limit
# Docker Desktop → Settings → Resources → Memory
# Recommended: 8GB minimum

# Reduce worker concurrency in .env
WORKER_CONCURRENCY=2
```

---

## 🤝 Contributing

### Development Workflow

1. **Create feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make changes and test**
   ```bash
   make format    # Format code
   make lint      # Check code quality
   make test      # Run tests
   ```

3. **Commit changes**
   ```bash
   git add .
   git commit -m "feat: your feature description"
   ```

4. **Push and create PR**
   ```bash
   git push origin feature/your-feature-name
   ```

### Code Standards
- Follow PEP 8
- Use type hints
- Write docstrings
- Maintain >80% test coverage
- Update documentation

---

## 📝 API Usage Examples

### Upload File
```python
import requests

# Upload CSV file
with open('customers.csv', 'rb') as f:
    files = {'file': f}
    data = {
        'dataset_code': 'CUSTOMERS_MASTER',
        'dataset_name': 'Customer Master Data'
    }
    response = requests.post(
        'http://localhost:8000/api/v1/dasm/batches/{batch_id}/files',
        files=files,
        data=data,
        headers={'Authorization': f'Bearer {access_token}'}
    )

print(response.json())
```

### Create Transform Set
```python
# Create transform set
response = requests.post(
    'http://localhost:8000/api/v1/dasm/versions/{version_id}/transform-sets',
    json={
        'name': 'Address standardization',
        'notes': 'Split full address into components'
    },
    headers={'Authorization': f'Bearer {access_token}'}
)

transform_set_id = response.json()['transform_set_id']
```

### Add Operations
```python
# Split address column
response = requests.post(
    f'http://localhost:8000/api/v1/dasm/transform-sets/{transform_set_id}/operations',
    json={
        'op_type': 'SPLIT_COLUMN',
        'scope': 'DATASET',
        'input_columns': ['full_address'],
        'output_columns': ['street', 'city', 'state_zip'],
        'parameters': {
            'strategy': 'delimiter',
            'delimiter': ',',
            'strict': False
        }
    },
    headers={'Authorization': f'Bearer {access_token}'}
)
```

### Materialize Transform
```python
# Execute transform set
response = requests.post(
    f'http://localhost:8000/api/v1/dasm/transform-sets/{transform_set_id}/materialize',
    json={'run_readiness_checks': True},
    headers={'Authorization': f'Bearer {access_token}'}
)

job_id = response.json()['job_id']

# Poll for completion
while True:
    status = requests.get(
        f'http://localhost:8000/api/v1/dasm/jobs/{job_id}',
        headers={'Authorization': f'Bearer {access_token}'}
    ).json()
    
    if status['status'] == 'COMPLETED':
        print(f"New version: {status['result']['version_id']}")
        break
    elif status['status'] == 'FAILED':
        print(f"Error: {status['error']}")
        break
    
    time.sleep(2)
```

---

## 📞 Support

### Documentation
- **Deployment Guide**: See DEPLOYMENT_COMPLETE_GUIDE.md
- **API Reference**: http://localhost:8000/docs
- **Architecture**: See Architecture section above

### Logs
```bash
# View all logs
make logs

# View specific service
make logs-api
make logs-worker
make logs-db
```

### Monitoring
- **Grafana**: http://localhost:3000
- **Kibana**: http://localhost:5601
- **Flower**: http://localhost:5555

---

## 📄 License

Proprietary - DataForge AI

Copyright © 2025 DataForge AI. All rights reserved.

---

## 🗺️ Roadmap

### v1.1.0 (Q2 2025)
- [ ] Advanced anomaly detection with ML
- [ ] Real-time collaboration on transforms
- [ ] Enhanced template marketplace
- [ ] Auto-scaling workers

### v1.2.0 (Q3 2025)
- [ ] MCP (Model Context Protocol) integration
- [ ] AI-assisted column mapping
- [ ] Natural language transform queries
- [ ] Advanced data quality scoring

### v2.0.0 (Q4 2025)
- [ ] Multi-tenant support
- [ ] Advanced RBAC with fine-grained permissions
- [ ] Integration with AddrAI module
- [ ] Cloud-native deployment (Kubernetes)

---

## 🙏 Acknowledgments

Built with:
- [FastAPI](https://fastapi.tiangolo.com/)
- [PostgreSQL](https://www.postgresql.org/)
- [Celery](https://docs.celeryproject.org/)
- [MinIO](https://min.io/)
- [Prometheus](https://prometheus.io/)
- [Grafana](https://grafana.com/)

---

**Made with ❤️ by the DataForge AI Team**

For questions or support, contact: support@dataforge.ai
