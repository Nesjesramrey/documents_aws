# Document Processing App Makefile
# Provides common development and deployment commands

.PHONY: help install dev build deploy start stop restart status logs clean test lint format check health

# Default target
help:
	@echo "Document Processing App - Available Commands:"
	@echo ""
	@echo "Development:"
	@echo "  install     Install Python dependencies"
	@echo "  dev         Run application in development mode"
	@echo "  test        Run tests"
	@echo "  lint        Run code linting"
	@echo "  format      Format code with black"
	@echo "  check       Run all checks (lint, test, validate)"
	@echo ""
	@echo "Docker Deployment:"
	@echo "  build       Build Docker image"
	@echo "  deploy      Deploy with Docker Compose"
	@echo "  start       Start containers"
	@echo "  stop        Stop containers"
	@echo "  restart     Restart containers"
	@echo "  status      Show container status"
	@echo "  logs        Show container logs"
	@echo ""
	@echo "Utilities:"
	@echo "  health      Check application health"
	@echo "  validate    Validate configuration"
	@echo "  clean       Clean up containers and images"
	@echo "  setup       Initial setup (copy .env, create dirs)"

# Development commands
install:
	@echo "Installing Python dependencies..."
	pip install -r requirements.txt

dev:
	@echo "Starting development server..."
	python startup.py

test:
	@echo "Running tests..."
	pytest tests/ -v --cov=. --cov-report=html

lint:
	@echo "Running linting..."
	flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
	flake8 . --count --exit-zero --max-complexity=10 --max-line-length=127 --statistics

format:
	@echo "Formatting code..."
	black . --line-length=127

check: lint test validate
	@echo "All checks completed!"

# Docker commands
build:
	@echo "Building Docker image..."
	docker build -t document-processing-app:latest .

deploy: build
	@echo "Deploying with Docker Compose..."
	docker-compose up -d

start:
	@echo "Starting containers..."
	docker-compose up -d

stop:
	@echo "Stopping containers..."
	docker-compose down

restart: stop start
	@echo "Containers restarted!"

status:
	@echo "Container status:"
	docker-compose ps
	@echo ""
	@echo "Recent logs:"
	docker-compose logs --tail=10

logs:
	@echo "Following container logs..."
	docker-compose logs -f

# Utility commands
health:
	@echo "Checking application health..."
	python utils/health_check.py

validate:
	@echo "Validating configuration..."
	python config/validation.py

clean:
	@echo "Cleaning up Docker resources..."
	docker-compose down --remove-orphans
	docker image prune -f
	@echo "Cleaning up Python cache..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true

setup:
	@echo "Setting up development environment..."
	@if [ ! -f .env ]; then \
		echo "Creating .env from template..."; \
		cp .env.example .env; \
		echo "Please edit .env file with your configuration"; \
	else \
		echo ".env file already exists"; \
	fi
	@echo "Creating directories..."
	mkdir -p uploads cache logs
	@echo "Setup complete!"

# Production deployment
deploy-prod:
	@echo "Deploying to production..."
	docker-compose --profile production up -d

# Quick development setup
quick-start: setup install
	@echo "Quick start setup complete!"
	@echo "Next steps:"
	@echo "1. Edit .env file with your OPENAI_API_KEY"
	@echo "2. Run 'make dev' to start development server"
	@echo "3. Or run 'make deploy' for Docker deployment"

# Backup
backup:
	@echo "Creating backup..."
	@DATE=$$(date +%Y%m%d_%H%M%S); \
	tar -czf "backup_$$DATE.tar.gz" .env uploads/ cache/ logs/ --exclude-vcs; \
	echo "Backup created: backup_$$DATE.tar.gz"

# Update dependencies
update-deps:
	@echo "Updating dependencies..."
	pip install --upgrade -r requirements.txt
	pip freeze > requirements.txt

# Security scan
security-scan:
	@echo "Running security scan..."
	pip install safety
	safety check

# Performance test
perf-test:
	@echo "Running performance tests..."
	pytest tests/performance/ -v

# Integration test
integration-test:
	@echo "Running integration tests..."
	pytest tests/integration/ -v