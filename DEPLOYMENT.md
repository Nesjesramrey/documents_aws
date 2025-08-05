# Deployment Guide

This guide covers how to deploy the Document Processing Application in different environments.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Deployment Methods](#deployment-methods)
- [Production Deployment](#production-deployment)
- [Troubleshooting](#troubleshooting)
- [Monitoring](#monitoring)

## Prerequisites

### System Requirements

- **Docker**: Version 20.10 or higher
- **Docker Compose**: Version 2.0 or higher (or docker-compose v1.29+)
- **Python**: Version 3.11 or higher (for local development)
- **Memory**: Minimum 2GB RAM, recommended 4GB+
- **Storage**: At least 1GB free space

### AWS Requirements

- **AWS Account**: Required for AWS AI services (Textract, Bedrock, Comprehend)
- **AWS Credentials**: IAM user with appropriate permissions
- **Internet Connection**: Required for AWS API access

## Quick Start

### 1. Clone and Setup

```bash
# Clone the repository
git clone <repository-url>
cd document-processing-app

# Create .env file with AWS configuration
# See AWS_SETUP.md for detailed setup instructions
# At minimum, set your AWS credentials
```

### 2. Deploy with Docker (Recommended)

#### Linux/macOS:
```bash
# Make deployment script executable
chmod +x scripts/deploy.sh

# Deploy the application
./scripts/deploy.sh deploy
```

#### Windows (PowerShell):
```powershell
# Deploy the application
.\scripts\deploy.ps1 deploy
```

### 3. Access the Application

Once deployed, the application will be available at:
- **Development**: http://localhost:8501
- **Production**: http://localhost (port 80)

## Configuration

### Environment Variables

Create a `.env` file with AWS configuration:

```bash
# Required AWS Credentials
AWS_ACCESS_KEY_ID=your_access_key_here
AWS_SECRET_ACCESS_KEY=your_secret_key_here
AWS_REGION=us-east-1

# AWS Services (defaults shown)
USE_AWS_TEXTRACT=true
USE_AWS_BEDROCK=true
USE_AWS_COMPREHEND=true
AWS_BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0

# Optional Application Settings
MAX_FILE_SIZE_MB=10
CACHE_ENABLED=true
LOG_LEVEL=INFO
```

### Configuration Validation

Validate your configuration before deployment:

```bash
# Using Python
python config/validation.py

# Using deployment script
./scripts/deploy.sh validate
```

## Deployment Methods

### Method 1: Docker Compose (Recommended)

This is the easiest and most reliable deployment method.

```bash
# Build and start
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

### Method 2: Docker Only

```bash
# Build image
docker build -t document-processing-app .

# Run container
docker run -d \
  --name document-processing-app \
  -p 8501:8501 \
  --env-file .env \
  -v $(pwd)/uploads:/app/uploads \
  -v $(pwd)/cache:/app/cache \
  -v $(pwd)/logs:/app/logs \
  document-processing-app
```

### Method 3: Local Python

For development only:

```bash
# Install dependencies
pip install -r requirements.txt

# Run with validation
python startup.py

# Or run directly
streamlit run app.py
```

## Production Deployment

### 1. Production Configuration

Create a production `.env` file:

```bash
# Production settings
ENVIRONMENT=production
DEBUG_MODE=false
LOG_LEVEL=WARNING

# Security settings
STREAMLIT_SERVER_HEADLESS=true
STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

# Performance settings
MAX_CONCURRENT_REQUESTS=10
CACHE_TTL=7200
```

### 2. Deploy with Nginx (Recommended)

```bash
# Deploy with production profile
./scripts/deploy.sh deploy production
```

This will start:
- Application container on port 8501
- Nginx reverse proxy on port 80/443

### 3. SSL/HTTPS Setup

For production with SSL:

1. Obtain SSL certificates
2. Place certificates in `ssl/` directory:
   - `ssl/cert.pem`
   - `ssl/key.pem`
3. Uncomment HTTPS server block in `nginx.conf`
4. Update your domain name in the configuration

### 4. Environment-Specific Configurations

#### Development
```bash
ENVIRONMENT=development
DEBUG_MODE=true
LOG_LEVEL=DEBUG
```

#### Staging
```bash
ENVIRONMENT=staging
DEBUG_MODE=false
LOG_LEVEL=INFO
```

#### Production
```bash
ENVIRONMENT=production
DEBUG_MODE=false
LOG_LEVEL=WARNING
```

## Deployment Scripts

### Linux/macOS Script (`scripts/deploy.sh`)

```bash
# Deploy application
./scripts/deploy.sh deploy [development|production]

# Other commands
./scripts/deploy.sh build          # Build Docker image
./scripts/deploy.sh start          # Start application
./scripts/deploy.sh stop           # Stop application
./scripts/deploy.sh restart        # Restart application
./scripts/deploy.sh status         # Show status
./scripts/deploy.sh logs           # Show logs
./scripts/deploy.sh cleanup        # Clean up resources
./scripts/deploy.sh validate       # Validate configuration
```

### Windows PowerShell Script (`scripts/deploy.ps1`)

```powershell
# Deploy application
.\scripts\deploy.ps1 deploy [development|production]

# Other commands available (same as Linux script)
```

## Monitoring

### Health Checks

The application includes built-in health checks:

- **Docker**: `http://localhost:8501/_stcore/health`
- **Nginx**: `http://localhost/health`

### Logs

View application logs:

```bash
# Docker Compose
docker-compose logs -f

# Docker
docker logs -f document-processing-app

# Local files
tail -f logs/app.log
tail -f logs/errors.log
```

### Performance Monitoring

Monitor resource usage:

```bash
# Container stats
docker stats document-processing-app

# System resources
docker-compose exec document-processing-app python -c "
from utils.performance_monitor import performance_monitor
print(performance_monitor.get_system_stats())
"
```

## Troubleshooting

### Common Issues

#### 1. Application Won't Start

**Symptoms**: Container exits immediately or fails to start

**Solutions**:
```bash
# Check configuration
python config/validation.py

# Check logs
docker-compose logs

# Validate environment
./scripts/deploy.sh validate
```

#### 2. API Key Issues

**Symptoms**: AI features don't work, API errors

**Solutions**:
- Verify `OPENAI_API_KEY` is set correctly
- Check API key has sufficient credits
- Ensure API key format starts with `sk-`

#### 3. File Upload Issues

**Symptoms**: Cannot upload files, size errors

**Solutions**:
- Check `MAX_FILE_SIZE_MB` setting
- Verify upload directory permissions
- Check available disk space

#### 4. Performance Issues

**Symptoms**: Slow responses, timeouts

**Solutions**:
- Increase `API_TIMEOUT` and `REQUEST_TIMEOUT`
- Enable caching with `CACHE_ENABLED=True`
- Reduce `MAX_CONCURRENT_REQUESTS`
- Check system resources

### Debug Mode

Enable debug mode for detailed troubleshooting:

```bash
# In .env file
DEBUG_MODE=true
LOG_LEVEL=DEBUG

# Restart application
./scripts/deploy.sh restart
```

### Getting Help

1. **Check logs**: Always check application logs first
2. **Validate configuration**: Run configuration validation
3. **Check system resources**: Ensure adequate memory/disk
4. **Review environment**: Verify all required variables are set

### Recovery Procedures

#### Complete Reset
```bash
# Stop and clean everything
./scripts/deploy.sh cleanup

# Remove all data (optional)
rm -rf uploads/* cache/* logs/*

# Redeploy
./scripts/deploy.sh deploy
```

#### Partial Reset
```bash
# Clear only cache
rm -rf cache/*

# Restart application
./scripts/deploy.sh restart
```

## Security Considerations

### Production Security

1. **Environment Variables**: Never commit `.env` files
2. **API Keys**: Use secure key management in production
3. **Network**: Use HTTPS in production
4. **Access**: Implement proper access controls
5. **Updates**: Keep dependencies updated

### File Upload Security

- File type validation is enforced
- File size limits are configured
- Uploaded files are processed in isolated environment

## Backup and Recovery

### Data to Backup

- Configuration files (`.env`, custom settings)
- Uploaded documents (`uploads/` directory)
- Application logs (`logs/` directory)
- Cache data (`cache/` directory) - optional

### Backup Script Example

```bash
#!/bin/bash
# Simple backup script
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="backup_$DATE"

mkdir -p "$BACKUP_DIR"
cp .env "$BACKUP_DIR/"
cp -r uploads "$BACKUP_DIR/"
cp -r logs "$BACKUP_DIR/"

tar -czf "${BACKUP_DIR}.tar.gz" "$BACKUP_DIR"
rm -rf "$BACKUP_DIR"

echo "Backup created: ${BACKUP_DIR}.tar.gz"
```

## Performance Tuning

### Resource Optimization

```bash
# In .env file
MAX_CONCURRENT_REQUESTS=5    # Adjust based on system capacity
CACHE_TTL=3600              # Increase for better caching
MAX_FILE_SIZE_MB=10         # Adjust based on needs
```

### Docker Optimization

```yaml
# In docker-compose.yml
services:
  document-processing-app:
    deploy:
      resources:
        limits:
          memory: 2G
          cpus: '1.0'
        reservations:
          memory: 1G
          cpus: '0.5'
```

This deployment guide should help you successfully deploy the Document Processing Application in any environment. For additional support, check the application logs and configuration validation output.