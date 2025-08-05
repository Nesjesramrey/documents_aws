"""
Configuration validation and startup checks.
"""

import os
import sys
import logging
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import importlib.util

from .settings import settings


class ConfigurationValidator:
    """Validates application configuration and dependencies."""
    
    def __init__(self):
        """Initialize the configuration validator."""
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.logger = logging.getLogger(__name__)
    
    def validate_all(self) -> Tuple[bool, List[str], List[str]]:
        """
        Perform comprehensive configuration validation.
        
        Returns:
            Tuple of (is_valid, errors, warnings)
        """
        self.errors.clear()
        self.warnings.clear()
        
        # Validate environment variables
        self._validate_environment_variables()
        
        # Validate API configuration
        self._validate_api_configuration()
        
        # Validate file system setup
        self._validate_file_system()
        
        # Validate dependencies
        self._validate_dependencies()
        
        # Validate settings
        self._validate_settings()
        
        # Validate directories
        self._validate_directories()
        
        is_valid = len(self.errors) == 0
        return is_valid, self.errors.copy(), self.warnings.copy()
    
    def _validate_environment_variables(self) -> None:
        """Validate required environment variables."""
        required_vars = [
            'OPENAI_API_KEY'
        ]
        
        for var in required_vars:
            value = os.getenv(var)
            if not value:
                self.errors.append(f"Required environment variable '{var}' is not set")
            elif var == 'OPENAI_API_KEY':
                if value == 'your_openai_api_key_here':
                    self.errors.append("OPENAI_API_KEY is set to placeholder value")
                elif not value.startswith('sk-'):
                    self.warnings.append("OPENAI_API_KEY doesn't follow expected format (should start with 'sk-')")
    
    def _validate_api_configuration(self) -> None:
        """Validate API-related configuration."""
        # Validate model name
        model_name = settings.MODEL_NAME or settings.DEFAULT_MODEL
        if not model_name:
            self.errors.append("No AI model specified (MODEL_NAME or DEFAULT_MODEL)")
        
        # Validate API timeout
        if settings.API_TIMEOUT <= 0:
            self.errors.append("API_TIMEOUT must be positive")
        elif settings.API_TIMEOUT < 10:
            self.warnings.append("API_TIMEOUT is very low (< 10 seconds), may cause timeouts")
        
        # Validate max retries
        if settings.MAX_RETRIES < 0:
            self.errors.append("MAX_RETRIES cannot be negative")
        elif settings.MAX_RETRIES > 10:
            self.warnings.append("MAX_RETRIES is very high (> 10), may cause long delays")
        
        # Validate temperature
        if not (0.0 <= settings.TEMPERATURE <= 2.0):
            self.errors.append("TEMPERATURE must be between 0.0 and 2.0")
        
        # Validate max tokens
        if settings.MAX_TOKENS <= 0:
            self.errors.append("MAX_TOKENS must be positive")
        elif settings.MAX_TOKENS > 32000:
            self.warnings.append("MAX_TOKENS is very high, may cause high API costs")
    
    def _validate_file_system(self) -> None:
        """Validate file system configuration."""
        # Validate file size limit
        if settings.MAX_FILE_SIZE_MB <= 0:
            self.errors.append("MAX_FILE_SIZE_MB must be positive")
        elif settings.MAX_FILE_SIZE_MB > 100:
            self.warnings.append("MAX_FILE_SIZE_MB is very high (> 100MB), may cause memory issues")
        
        # Validate supported formats
        if not settings.SUPPORTED_FORMATS:
            self.errors.append("SUPPORTED_FORMATS cannot be empty")
        else:
            valid_formats = ['.pdf', '.docx', '.txt', '.doc', '.rtf']
            for fmt in settings.SUPPORTED_FORMATS:
                if not fmt.startswith('.'):
                    self.warnings.append(f"File format '{fmt}' should start with '.'")
                if fmt.lower() not in [f.lower() for f in valid_formats]:
                    self.warnings.append(f"File format '{fmt}' may not be supported")
        
        # Validate content length limits
        if settings.MAX_CONTENT_LENGTH <= 0:
            self.errors.append("MAX_CONTENT_LENGTH must be positive")
        elif settings.MAX_CONTENT_LENGTH > 1000000:  # 1MB of text
            self.warnings.append("MAX_CONTENT_LENGTH is very high, may cause performance issues")
    
    def _validate_dependencies(self) -> None:
        """Validate required Python dependencies."""
        required_packages = [
            'streamlit',
            'langchain',
            'langchain_openai',
            'PyPDF2',
            'python-docx',
            'pandas',
            'numpy'
        ]
        
        for package in required_packages:
            try:
                importlib.import_module(package.replace('-', '_'))
            except ImportError:
                self.errors.append(f"Required package '{package}' is not installed")
    
    def _validate_settings(self) -> None:
        """Validate application settings."""
        try:
            # Test settings validation
            settings.validate()
        except ValueError as e:
            self.errors.append(f"Settings validation failed: {str(e)}")
        
        # Validate cache settings
        if settings.CACHE_ENABLED:
            if settings.CACHE_TTL <= 0:
                self.errors.append("CACHE_TTL must be positive when caching is enabled")
            elif settings.CACHE_TTL < 60:
                self.warnings.append("CACHE_TTL is very low (< 60 seconds), caching may be ineffective")
        
        # Validate logging level
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if settings.LOG_LEVEL.upper() not in valid_levels:
            self.errors.append(f"LOG_LEVEL must be one of {valid_levels}")
        
        # Validate performance settings
        if settings.MAX_CONCURRENT_REQUESTS <= 0:
            self.errors.append("MAX_CONCURRENT_REQUESTS must be positive")
        elif settings.MAX_CONCURRENT_REQUESTS > 20:
            self.warnings.append("MAX_CONCURRENT_REQUESTS is very high, may overwhelm API")
        
        if settings.REQUEST_TIMEOUT <= 0:
            self.errors.append("REQUEST_TIMEOUT must be positive")
        elif settings.REQUEST_TIMEOUT < 30:
            self.warnings.append("REQUEST_TIMEOUT is low, may cause timeouts for large documents")
    
    def _validate_directories(self) -> None:
        """Validate and create necessary directories."""
        directories = [
            settings.UPLOAD_DIR,
            settings.CACHE_DIR,
            settings.LOG_DIR
        ]
        
        for directory in directories:
            dir_path = Path(directory)
            
            try:
                # Try to create directory
                dir_path.mkdir(parents=True, exist_ok=True)
                
                # Test write permissions
                test_file = dir_path / '.test_write'
                try:
                    test_file.write_text('test')
                    test_file.unlink()
                except (PermissionError, OSError) as e:
                    self.errors.append(f"Cannot write to directory '{directory}': {str(e)}")
                    
            except (PermissionError, OSError) as e:
                self.errors.append(f"Cannot create directory '{directory}': {str(e)}")
    
    def get_system_info(self) -> Dict[str, Any]:
        """Get system information for diagnostics."""
        return {
            'python_version': sys.version,
            'platform': sys.platform,
            'working_directory': os.getcwd(),
            'environment_variables': {
                key: '***' if 'key' in key.lower() or 'token' in key.lower() or 'secret' in key.lower() 
                else value
                for key, value in os.environ.items()
                if key.startswith(('OPENAI_', 'MODEL_', 'MAX_', 'CACHE_', 'LOG_', 'STREAMLIT_'))
            },
            'settings': {
                key: '***' if 'key' in key.lower() or 'token' in key.lower() 
                else str(value)
                for key, value in settings.to_dict().items()
            }
        }


def perform_startup_checks() -> bool:
    """
    Perform startup configuration checks.
    
    Returns:
        True if all checks pass, False otherwise
    """
    validator = ConfigurationValidator()
    is_valid, errors, warnings = validator.validate_all()
    
    # Log results
    logger = logging.getLogger(__name__)
    
    if warnings:
        logger.warning("Configuration warnings found:")
        for warning in warnings:
            logger.warning(f"  - {warning}")
    
    if errors:
        logger.error("Configuration errors found:")
        for error in errors:
            logger.error(f"  - {error}")
        
        logger.error("Application cannot start due to configuration errors")
        return False
    
    if is_valid and not warnings:
        logger.info("All configuration checks passed")
    elif is_valid:
        logger.info("Configuration checks passed with warnings")
    
    return is_valid


def validate_environment_file(env_file_path: str = '.env') -> Tuple[bool, List[str]]:
    """
    Validate environment file exists and has required variables.
    
    Args:
        env_file_path: Path to environment file
        
    Returns:
        Tuple of (is_valid, missing_variables)
    """
    env_path = Path(env_file_path)
    missing_vars = []
    
    if not env_path.exists():
        return False, ['Environment file not found']
    
    # Read environment file
    try:
        with open(env_path, 'r') as f:
            content = f.read()
        
        required_vars = ['OPENAI_API_KEY']
        
        for var in required_vars:
            if f'{var}=' not in content:
                missing_vars.append(var)
            elif f'{var}=your_' in content or f'{var}=placeholder' in content:
                missing_vars.append(f'{var} (placeholder value)')
        
        return len(missing_vars) == 0, missing_vars
        
    except Exception as e:
        return False, [f'Error reading environment file: {str(e)}']


if __name__ == '__main__':
    """Run configuration validation as standalone script."""
    print("Running configuration validation...")
    
    validator = ConfigurationValidator()
    is_valid, errors, warnings = validator.validate_all()
    
    print(f"\nValidation Results:")
    print(f"Valid: {is_valid}")
    print(f"Errors: {len(errors)}")
    print(f"Warnings: {len(warnings)}")
    
    if warnings:
        print("\nWarnings:")
        for warning in warnings:
            print(f"  ⚠️  {warning}")
    
    if errors:
        print("\nErrors:")
        for error in errors:
            print(f"  ❌ {error}")
    
    if is_valid:
        print("\n✅ Configuration is valid!")
    else:
        print("\n❌ Configuration has errors that must be fixed.")
        sys.exit(1)