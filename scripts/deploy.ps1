# Document Processing App Deployment Script (PowerShell)
# This script handles deployment of the application in different environments

param(
    [Parameter(Position=0)]
    [ValidateSet("deploy", "build", "start", "stop", "restart", "status", "logs", "cleanup", "validate", "help")]
    [string]$Command = "help",
    
    [Parameter(Position=1)]
    [ValidateSet("development", "production")]
    [string]$Environment = "development"
)

# Configuration
$APP_NAME = "document-processing-app"
$DOCKER_IMAGE = "${APP_NAME}:latest"
$COMPOSE_FILE = "docker-compose.yml"
$ENV_FILE = ".env"

# Logging functions
function Write-Info {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Blue
}

function Write-Success {
    param([string]$Message)
    Write-Host "[SUCCESS] $Message" -ForegroundColor Green
}

function Write-Warning {
    param([string]$Message)
    Write-Host "[WARNING] $Message" -ForegroundColor Yellow
}

function Write-Error {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

# Function to check prerequisites
function Test-Prerequisites {
    Write-Info "Checking prerequisites..."
    
    # Check if Docker is installed and running
    try {
        $null = Get-Command docker -ErrorAction Stop
    }
    catch {
        Write-Error "Docker is not installed. Please install Docker Desktop first."
        exit 1
    }
    
    try {
        $null = docker info 2>$null
    }
    catch {
        Write-Error "Docker is not running. Please start Docker Desktop first."
        exit 1
    }
    
    # Check if Docker Compose is available
    $script:ComposeCmd = $null
    try {
        $null = Get-Command docker-compose -ErrorAction Stop
        $script:ComposeCmd = "docker-compose"
    }
    catch {
        try {
            $null = docker compose version 2>$null
            $script:ComposeCmd = "docker compose"
        }
        catch {
            Write-Error "Docker Compose is not available. Please install Docker Compose."
            exit 1
        }
    }
    
    Write-Success "Prerequisites check passed"
}

# Function to validate environment
function Test-Environment {
    Write-Info "Validating environment configuration..."
    
    # Check if .env file exists
    if (-not (Test-Path $ENV_FILE)) {
        Write-Warning ".env file not found. Creating from template..."
        if (Test-Path ".env.example") {
            Copy-Item ".env.example" ".env"
            Write-Warning "Please edit .env file with your actual configuration values"
            Write-Warning "Especially set your OPENAI_API_KEY"
            Read-Host "Press Enter to continue after editing .env file"
        }
        else {
            Write-Error ".env.example file not found. Cannot create .env file."
            exit 1
        }
    }
    
    # Validate configuration using Python script
    if (Get-Command python -ErrorAction SilentlyContinue) {
        Write-Info "Running configuration validation..."
        $result = python config/validation.py
        if ($LASTEXITCODE -eq 0) {
            Write-Success "Configuration validation passed"
        }
        else {
            Write-Error "Configuration validation failed. Please fix the issues above."
            exit 1
        }
    }
    elseif (Get-Command python3 -ErrorAction SilentlyContinue) {
        Write-Info "Running configuration validation..."
        $result = python3 config/validation.py
        if ($LASTEXITCODE -eq 0) {
            Write-Success "Configuration validation passed"
        }
        else {
            Write-Error "Configuration validation failed. Please fix the issues above."
            exit 1
        }
    }
    else {
        Write-Warning "Python not available. Skipping configuration validation."
    }
}

# Function to build the application
function Build-App {
    Write-Info "Building application..."
    
    # Build Docker image
    $result = docker build -t $DOCKER_IMAGE .
    if ($LASTEXITCODE -eq 0) {
        Write-Success "Docker image built successfully"
    }
    else {
        Write-Error "Failed to build Docker image"
        exit 1
    }
}

# Function to deploy the application
function Deploy-App {
    param([string]$Env = "development")
    
    Write-Info "Deploying application in $Env mode..."
    
    # Stop existing containers
    Write-Info "Stopping existing containers..."
    if ($script:ComposeCmd -eq "docker-compose") {
        docker-compose down --remove-orphans 2>$null
    }
    else {
        docker compose down --remove-orphans 2>$null
    }
    
    # Start the application
    if ($Env -eq "production") {
        Write-Info "Starting application with production profile..."
        if ($script:ComposeCmd -eq "docker-compose") {
            docker-compose --profile production up -d
        }
        else {
            docker compose --profile production up -d
        }
    }
    else {
        Write-Info "Starting application in development mode..."
        if ($script:ComposeCmd -eq "docker-compose") {
            docker-compose up -d
        }
        else {
            docker compose up -d
        }
    }
    
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to start application"
        exit 1
    }
    
    # Wait for application to be ready
    Write-Info "Waiting for application to be ready..."
    Start-Sleep -Seconds 10
    
    # Check if application is running
    if ($script:ComposeCmd -eq "docker-compose") {
        $status = docker-compose ps
    }
    else {
        $status = docker compose ps
    }
    
    if ($status -match "Up") {
        Write-Success "Application deployed successfully"
        
        # Show running containers
        Write-Info "Running containers:"
        Write-Host $status
        
        # Show application URL
        $portMatch = Select-String -Path "docker-compose.yml" -Pattern '^\s*-\s*"?(\d+):8501'
        if ($portMatch) {
            $port = $portMatch.Matches[0].Groups[1].Value
        }
        else {
            $port = "8501"
        }
        Write-Success "Application is available at: http://localhost:$port"
    }
    else {
        Write-Error "Application failed to start"
        Write-Info "Container logs:"
        if ($script:ComposeCmd -eq "docker-compose") {
            docker-compose logs
        }
        else {
            docker compose logs
        }
        exit 1
    }
}

# Function to show application status
function Show-Status {
    Write-Info "Application status:"
    if ($script:ComposeCmd -eq "docker-compose") {
        docker-compose ps
        Write-Info "Application logs (last 20 lines):"
        docker-compose logs --tail=20
    }
    else {
        docker compose ps
        Write-Info "Application logs (last 20 lines):"
        docker compose logs --tail=20
    }
}

# Function to stop the application
function Stop-App {
    Write-Info "Stopping application..."
    if ($script:ComposeCmd -eq "docker-compose") {
        docker-compose down
    }
    else {
        docker compose down
    }
    Write-Success "Application stopped"
}

# Function to clean up
function Remove-App {
    Write-Info "Cleaning up..."
    
    # Stop containers
    if ($script:ComposeCmd -eq "docker-compose") {
        docker-compose down --remove-orphans
    }
    else {
        docker compose down --remove-orphans
    }
    
    # Remove Docker image
    $images = docker images --format "{{.Repository}}:{{.Tag}}" | Where-Object { $_ -eq $DOCKER_IMAGE }
    if ($images) {
        docker rmi $DOCKER_IMAGE 2>$null
    }
    
    # Clean up volumes (optional)
    $response = Read-Host "Do you want to remove persistent data (uploads, cache, logs)? [y/N]"
    if ($response -match "^[Yy]$") {
        if ($script:ComposeCmd -eq "docker-compose") {
            docker-compose down -v
        }
        else {
            docker compose down -v
        }
        Write-Warning "Persistent data removed"
    }
    
    Write-Success "Cleanup completed"
}

# Function to show help
function Show-Help {
    Write-Host "Document Processing App Deployment Script (PowerShell)"
    Write-Host ""
    Write-Host "Usage: .\scripts\deploy.ps1 [COMMAND] [ENVIRONMENT]"
    Write-Host ""
    Write-Host "Commands:"
    Write-Host "  deploy [env]    Deploy the application (env: development|production, default: development)"
    Write-Host "  build           Build the Docker image"
    Write-Host "  start [env]     Start the application (env: development|production, default: development)"
    Write-Host "  stop            Stop the application"
    Write-Host "  restart [env]   Restart the application"
    Write-Host "  status          Show application status and logs"
    Write-Host "  logs            Show application logs"
    Write-Host "  cleanup         Stop application and clean up resources"
    Write-Host "  validate        Validate configuration"
    Write-Host "  help            Show this help message"
    Write-Host ""
    Write-Host "Examples:"
    Write-Host "  .\scripts\deploy.ps1 deploy                    # Deploy in development mode"
    Write-Host "  .\scripts\deploy.ps1 deploy production         # Deploy in production mode"
    Write-Host "  .\scripts\deploy.ps1 build                     # Build Docker image"
    Write-Host "  .\scripts\deploy.ps1 status                    # Show status"
    Write-Host "  .\scripts\deploy.ps1 cleanup                   # Clean up everything"
}

# Main script logic
switch ($Command) {
    "deploy" {
        Test-Prerequisites
        Test-Environment
        Build-App
        Deploy-App $Environment
    }
    "build" {
        Test-Prerequisites
        Build-App
    }
    "start" {
        Test-Prerequisites
        Deploy-App $Environment
    }
    "stop" {
        Test-Prerequisites
        Stop-App
    }
    "restart" {
        Test-Prerequisites
        Stop-App
        Start-Sleep -Seconds 2
        Deploy-App $Environment
    }
    "status" {
        Test-Prerequisites
        Show-Status
    }
    "logs" {
        Test-Prerequisites
        if ($script:ComposeCmd -eq "docker-compose") {
            docker-compose logs -f
        }
        else {
            docker compose logs -f
        }
    }
    "cleanup" {
        Test-Prerequisites
        Remove-App
    }
    "validate" {
        Test-Environment
    }
    default {
        Show-Help
    }
}