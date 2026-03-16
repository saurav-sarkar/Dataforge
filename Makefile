# ==========================================
# DataForge AI - DASM Module - Makefile
# ==========================================
# Main deployment and development commands
# All commands run from project root

.PHONY: help
.DEFAULT_GOAL := help

# Colors for output
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[1;33m
RED := \033[0;31m
NC := \033[0m # No Color

# ==========================================
# Help
# ==========================================
help: ## Show this help message
	@echo "$(BLUE)DataForge AI - DASM Module$(NC)"
	@echo "$(GREEN)Available commands:$(NC)"
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  $(YELLOW)%-20s$(NC) %s\n", $$1, $$2}' $(MAKEFILE_LIST)

# ==========================================
# Environment Setup
# ==========================================
.PHONY: init
init: ## Initialize project (first time setup)
	@echo "$(BLUE)Initializing DataForge AI - DASM...$(NC)"
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "$(GREEN)✓ Created .env file from template$(NC)"; \
		echo "$(YELLOW)⚠ Please edit .env with your configuration$(NC)"; \
	else \
		echo "$(YELLOW)⚠ .env file already exists, skipping$(NC)"; \
	fi
	@mkdir -p third-party/jars third-party/libs third-party/scripts
	@mkdir -p ../dfAI-staging
	@echo "$(GREEN)✓ Created required directories$(NC)"
	@echo "$(GREEN)✓ Initialization complete!$(NC)"

.PHONY: check-env
check-env: ## Verify environment configuration
	@echo "$(BLUE)Checking environment configuration...$(NC)"
	@if [ ! -f .env ]; then \
		echo "$(RED)✗ .env file not found!$(NC)"; \
		echo "$(YELLOW)Run 'make init' first$(NC)"; \
		exit 1; \
	fi
	@echo "$(GREEN)✓ Environment configuration OK$(NC)"

# ==========================================
# Development
# ==========================================
.PHONY: dev
dev: check-env ## Start development environment
	@echo "$(BLUE)Starting development environment...$(NC)"
	docker-compose -f docker-compose.yml -f docker-compose.dev.yml up -d
	@echo "$(GREEN)✓ Development environment started!$(NC)"
	@echo "$(YELLOW)API: http://localhost:8000$(NC)"
	@echo "$(YELLOW)Docs: http://localhost:8000/docs$(NC)"
	@echo "$(YELLOW)Flower: http://localhost:5555$(NC)"
	@echo "$(YELLOW)Grafana: http://localhost:3000$(NC)"
	@echo "$(YELLOW)Kibana: http://localhost:5601$(NC)"

.PHONY: dev-logs
dev-logs: ## Show development logs
	docker-compose -f docker-compose.yml -f docker-compose.dev.yml logs -f

.PHONY: dev-stop
dev-stop: ## Stop development environment
	@echo "$(BLUE)Stopping development environment...$(NC)"
	docker-compose -f docker-compose.yml -f docker-compose.dev.yml down
	@echo "$(GREEN)✓ Development environment stopped$(NC)"

# ==========================================
# Production
# ==========================================
.PHONY: prod
prod: check-env ## Start production environment
	@echo "$(BLUE)Starting production environment...$(NC)"
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
	@echo "$(GREEN)✓ Production environment started!$(NC)"

.PHONY: prod-logs
prod-logs: ## Show production logs
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml logs -f

.PHONY: prod-stop
prod-stop: ## Stop production environment
	@echo "$(BLUE)Stopping production environment...$(NC)"
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml down
	@echo "$(GREEN)✓ Production environment stopped$(NC)"

# ==========================================
# Database
# ==========================================
.PHONY: db-init
db-init: ## Initialize databases
	@echo "$(BLUE)Initializing databases...$(NC)"
	./deploy/setup-db.sh
	@echo "$(GREEN)✓ Databases initialized$(NC)"

.PHONY: db-migrate
db-migrate: ## Run database migrations
	@echo "$(BLUE)Running database migrations...$(NC)"
	docker-compose exec api alembic upgrade head
	@echo "$(GREEN)✓ Migrations complete$(NC)"

.PHONY: db-migrate-create
db-migrate-create: ## Create new migration (usage: make db-migrate-create MSG="description")
	@if [ -z "$(MSG)" ]; then \
		echo "$(RED)✗ Please provide migration message$(NC)"; \
		echo "$(YELLOW)Usage: make db-migrate-create MSG=\"your message\"$(NC)"; \
		exit 1; \
	fi
	docker-compose exec api alembic revision --autogenerate -m "$(MSG)"

.PHONY: db-shell
db-shell: ## Connect to PostgreSQL shell (platform db)
	docker-compose exec postgres psql -U dataforge -d dataforge_platform

.PHONY: db-shell-client
db-shell-client: ## Connect to PostgreSQL shell (client data db)
	docker-compose exec postgres-clientdata psql -U dataforge_client -d dataforge_clientdata

.PHONY: db-backup
db-backup: ## Backup both databases
	@echo "$(BLUE)Backing up databases...$(NC)"
	@mkdir -p ../dfAI-staging/backups
	@docker-compose exec -T postgres pg_dump -U dataforge dataforge_platform > ../dfAI-staging/backups/platform_$(shell date +%Y%m%d_%H%M%S).sql
	@docker-compose exec -T postgres-clientdata pg_dump -U dataforge_client dataforge_clientdata > ../dfAI-staging/backups/clientdata_$(shell date +%Y%m%d_%H%M%S).sql
	@echo "$(GREEN)✓ Backup complete: ../dfAI-staging/backups/$(NC)"

# ==========================================
# Build
# ==========================================
.PHONY: build
build: ## Build Docker images
	@echo "$(BLUE)Building Docker images...$(NC)"
	docker-compose build --no-cache
	@echo "$(GREEN)✓ Build complete$(NC)"

.PHONY: build-api
build-api: ## Build API image only
	@echo "$(BLUE)Building API image...$(NC)"
	docker-compose build api
	@echo "$(GREEN)✓ API image built$(NC)"

.PHONY: build-worker
build-worker: ## Build Worker image only
	@echo "$(BLUE)Building Worker image...$(NC)"
	docker-compose build worker
	@echo "$(GREEN)✓ Worker image built$(NC)"

# ==========================================
# Testing
# ==========================================
.PHONY: test
test: ## Run all tests
	@echo "$(BLUE)Running tests...$(NC)"
	docker-compose exec api pytest tests/ -v --cov=src --cov-report=term-missing
	@echo "$(GREEN)✓ Tests complete$(NC)"

.PHONY: test-unit
test-unit: ## Run unit tests only
	@echo "$(BLUE)Running unit tests...$(NC)"
	docker-compose exec api pytest tests/unit/ -v

.PHONY: test-integration
test-integration: ## Run integration tests only
	@echo "$(BLUE)Running integration tests...$(NC)"
	docker-compose exec api pytest tests/integration/ -v

.PHONY: test-e2e
test-e2e: ## Run end-to-end tests
	@echo "$(BLUE)Running end-to-end tests...$(NC)"
	docker-compose exec api pytest tests/e2e/ -v

.PHONY: test-coverage
test-coverage: ## Generate test coverage report
	@echo "$(BLUE)Generating coverage report...$(NC)"
	docker-compose exec api pytest tests/ --cov=src --cov-report=html --cov-report=term
	@echo "$(GREEN)✓ Coverage report: htmlcov/index.html$(NC)"

# ==========================================
# Code Quality
# ==========================================
.PHONY: lint
lint: ## Run linting checks
	@echo "$(BLUE)Running linting...$(NC)"
	docker-compose exec api black --check src/
	docker-compose exec api isort --check-only src/
	docker-compose exec api flake8 src/
	docker-compose exec api mypy src/
	@echo "$(GREEN)✓ Linting complete$(NC)"

.PHONY: format
format: ## Format code
	@echo "$(BLUE)Formatting code...$(NC)"
	docker-compose exec api black src/ tests/
	docker-compose exec api isort src/ tests/
	@echo "$(GREEN)✓ Code formatted$(NC)"

.PHONY: security
security: ## Run security checks
	@echo "$(BLUE)Running security checks...$(NC)"
	docker-compose exec api bandit -r src/
	docker-compose exec api safety check
	@echo "$(GREEN)✓ Security checks complete$(NC)"

# ==========================================
# Logs & Monitoring
# ==========================================
.PHONY: logs
logs: ## Show all logs
	docker-compose logs -f

.PHONY: logs-api
logs-api: ## Show API logs
	docker-compose logs -f api

.PHONY: logs-worker
logs-worker: ## Show worker logs
	docker-compose logs -f worker

.PHONY: logs-db
logs-db: ## Show database logs
	docker-compose logs -f postgres postgres-clientdata

.PHONY: status
status: ## Show service status
	@echo "$(BLUE)Service Status:$(NC)"
	@docker-compose ps

.PHONY: health
health: ## Check service health
	@echo "$(BLUE)Checking service health...$(NC)"
	@./deploy/health-check.sh

# ==========================================
# Cleanup
# ==========================================
.PHONY: clean
clean: ## Clean up temporary files and caches
	@echo "$(BLUE)Cleaning up...$(NC)"
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .mypy_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	rm -rf htmlcov/ .coverage
	@echo "$(GREEN)✓ Cleanup complete$(NC)"

.PHONY: clean-volumes
clean-volumes: ## Remove all Docker volumes (WARNING: deletes all data!)
	@echo "$(RED)WARNING: This will delete all data!$(NC)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		docker-compose down -v; \
		echo "$(GREEN)✓ Volumes removed$(NC)"; \
	else \
		echo "$(YELLOW)Cancelled$(NC)"; \
	fi

.PHONY: clean-all
clean-all: clean clean-volumes ## Complete cleanup (code + data)

# ==========================================
# Deployment
# ==========================================
.PHONY: deploy
deploy: ## Deploy to production (runs full deployment script)
	@echo "$(BLUE)Deploying to production...$(NC)"
	./deploy/deploy.sh
	@echo "$(GREEN)✓ Deployment complete$(NC)"

.PHONY: deploy-staging
deploy-staging: ## Deploy to staging environment
	@echo "$(BLUE)Deploying to staging...$(NC)"
	APP_ENV=staging ./deploy/deploy.sh
	@echo "$(GREEN)✓ Staging deployment complete$(NC)"

.PHONY: rollback
rollback: ## Rollback to previous version
	@echo "$(BLUE)Rolling back...$(NC)"
	./deploy/rollback.sh
	@echo "$(GREEN)✓ Rollback complete$(NC)"

# ==========================================
# Utilities
# ==========================================
.PHONY: shell-api
shell-api: ## Open shell in API container
	docker-compose exec api /bin/bash

.PHONY: shell-worker
shell-worker: ## Open shell in Worker container
	docker-compose exec worker /bin/bash

.PHONY: shell-db
shell-db: ## Open shell in PostgreSQL container
	docker-compose exec postgres /bin/bash

.PHONY: python-shell
python-shell: ## Open Python shell with app context
	docker-compose exec api python

.PHONY: reset
reset: clean-volumes init dev ## Complete reset and fresh start

.PHONY: docs
docs: ## Generate API documentation
	@echo "$(BLUE)Generating API documentation...$(NC)"
	@echo "$(YELLOW)API Docs: http://localhost:8000/docs$(NC)"
	@echo "$(YELLOW)ReDoc: http://localhost:8000/redoc$(NC)"

.PHONY: version
version: ## Show version information
	@echo "$(BLUE)DataForge AI - DASM Module$(NC)"
	@echo "Version: $(shell cat VERSION 2>/dev/null || echo '1.0.0')"
	@echo "Python: $(PYTHON_VERSION)"
	@docker-compose version

# ==========================================
# Development Helpers
# ==========================================
.PHONY: install-dev
install-dev: ## Install development dependencies
	@echo "$(BLUE)Installing development dependencies...$(NC)"
	pip install -r requirements-dev.txt
	@echo "$(GREEN)✓ Development dependencies installed$(NC)"

.PHONY: generate-openapi
generate-openapi: ## Generate OpenAPI spec from code
	docker-compose exec api python -c "from src.api.main import app; import json; print(json.dumps(app.openapi(), indent=2))" > openapi.json
	@echo "$(GREEN)✓ OpenAPI spec generated: openapi.json$(NC)"

.PHONY: seed-data
seed-data: ## Seed database with test data
	@echo "$(BLUE)Seeding database with test data...$(NC)"
	docker-compose exec api python -m src.utils.seed_data
	@echo "$(GREEN)✓ Database seeded$(NC)"

.PHONY: minio-setup
minio-setup: ## Setup MinIO buckets
	@echo "$(BLUE)Setting up MinIO...$(NC)"
	./deploy/setup-minio.sh
	@echo "$(GREEN)✓ MinIO setup complete$(NC)"

# ==========================================
# Quick Commands
# ==========================================
.PHONY: up
up: dev ## Alias for 'make dev'

.PHONY: down
down: dev-stop ## Alias for 'make dev-stop'

.PHONY: restart
restart: down up ## Restart development environment

.PHONY: ps
ps: status ## Alias for 'make status'
