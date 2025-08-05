#!/bin/bash

# Document Processing App Deployment Script
# This script handles deployment of the application in different environments

set -e  # Exit on any error

# Configuration
APP_NAME="document-processing-app"
DOCKER_IMAGE="$APP_NAME:latest"
COMPOSE_FILE="docker-compose.yml"
ENV_FILE=".env"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check if Docker is installed and running
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    if ! docker info &> /dev/null; then
        log_error "Docker is not running. Please start Docker first."
        exit 1
    fi
    
    # Check if Docker Compose is available
    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        log_error "Docker Compose is not available. Please install Docker Compose."
        exit 1
    fi
    
    # Determine compose command
    if command -v docker-compose &> /dev/null; then
        COMPOSE_CMD="docker-compose"
    else
        COMPOSE_CMD="docker compose"
    fi
    
    log_success "Prerequisites check passed"
}

# Function to validate environment
validate_environment() {
    log_info "Validating environment configuration..."
    
    # Check if .env file exists
    if [ ! -f "$ENV_FILE" ]; then
        log_warning ".env file not found. Creating from template..."
        if [ -f ".env.example" ]; then
            cp .env.example .env
            log_warning "Please edit .env file with your actual configuration values"
            log_warning "Especially set your OPENAI_API_KEY"
            read -p "Press Enter to continue after editing .env file..."
        else
            log_error ".env.example file not found. Cannot create .env file."
            exit 1
        fi
    fi
    
    # Validate configuration using Python script
    if command -v python3 &> /dev/null; then
        log_info "Running configuration validation..."
        if python3 config/validation.py; then
            log_success "Configuration validation passed"
        else
            log_error "Configuration validation failed. Please fix the issues above."
            exit 1
        fi
    else
        log_warning "Python3 not available. Skipping configuration validation."
    fi
}

# Function to build the application
build_app() {
    log_info "Building application..."
    
    # Build Docker image
    if docker build -t "$DOCKER_IMAGE" .; then
        log_success "Docker image built successfully"
    else
        log_error "Failed to build Docker image"
        exit 1
    fi
}

# Function to deploy the application
deploy_app() {
    local environment=${1:-development}
    
    log_info "Deploying application in $environment mode..."
    
    # Stop existing containers
    log_info "Stopping existing containers..."
    $COMPOSE_CMD down --remove-orphans || true
    
    # Start the application
    if [ "$environment" = "production" ]; then
        log_info "Starting application with production profile..."
        $COMPOSE_CMD --profile production up -d
    else
        log_info "Starting application in development mode..."
        $COMPOSE_CMD up -d
    fi
    
    # Wait for application to be ready
    log_info "Waiting for application to be ready..."
    sleep 10
    
    # Check if application is running
    if $COMPOSE_CMD ps | grep -q "Up"; then
        log_success "Application deployed successfully"
        
        # Show running containers
        log_info "Running containers:"
        $COMPOSE_CMD ps
        
        # Show application URL
        local port=$(grep -E "^\s*-\s*\"?8501:" docker-compose.yml | sed 's/.*"\?\([0-9]*\):8501.*/\1/' || echo "8501")
        log_success "Application is available at: http://localhost:$port"
        
    else
        log_error "Application failed to start"
        log_info "Container logs:"
        $COMPOSE_CMD logs
        exit 1
    fi
}

# Function to show application status
show_status() {
    log_info "Application status:"
    $COMPOSE_CMD ps
    
    log_info "Application logs (last 20 lines):"
    $COMPOSE_CMD logs --tail=20
}

# Function to stop the application
stop_app() {
    log_info "Stopping application..."
    $COMPOSE_CMD down
    log_success "Application stopped"
}

# Function to clean up
cleanup() {
    log_info "Cleaning up..."
    
    # Stop containers
    $COMPOSE_CMD down --remove-orphans
    
    # Remove Docker image
    if docker images | grep -q "$DOCKER_IMAGE"; then
        docker rmi "$DOCKER_IMAGE" || true
    fi
    
    # Clean up volumes (optional)
    read -p "Do you want to remove persistent data (uploads, cache, logs)? [y/N]: " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        $COMPOSE_CMD down -v
        log_warning "Persistent data removed"
    fi
    
    log_success "Cleanup completed"
}

# Function to show help
show_help() {
    echo "Document Processing App Deployment Script"
    echo ""
    echo "Usage: $0 [COMMAND] [OPTIONS]"
    echo ""
    echo "Commands:"
    echo "  deploy [env]    Deploy the application (env: development|production, default: development)"
    echo "  build           Build the Docker image"
    echo "  start [env]     Start the application (env: development|production, default: development)"
    echo "  stop            Stop the application"
    echo "  restart [env]   Restart the application"
    echo "  status          Show application status and logs"
    echo "  logs            Show application logs"
    echo "  cleanup         Stop application and clean up resources"
    echo "  validate        Validate configuration"
    echo "  help            Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 deploy                    # Deploy in development mode"
    echo "  $0 deploy production         # Deploy in production mode"
    echo "  $0 build                     # Build Docker image"
    echo "  $0 status                    # Show status"
    echo "  $0 cleanup                   # Clean up everything"
}

# Main script logic
main() {
    local command=${1:-help}
    local environment=${2:-development}
    
    case $command in
        "deploy")
            check_prerequisites
            validate_environment
            build_app
            deploy_app "$environment"
            ;;
        "build")
            check_prerequisites
            build_app
            ;;
        "start")
            check_prerequisites
            deploy_app "$environment"
            ;;
        "stop")
            check_prerequisites
            stop_app
            ;;
        "restart")
            check_prerequisites
            stop_app
            sleep 2
            deploy_app "$environment"
            ;;
        "status")
            check_prerequisites
            show_status
            ;;
        "logs")
            check_prerequisites
            $COMPOSE_CMD logs -f
            ;;
        "cleanup")
            check_prerequisites
            cleanup
            ;;
        "validate")
            validate_environment
            ;;
        "help"|*)
            show_help
            ;;
    esac
}

# Run main function with all arguments
main "$@"