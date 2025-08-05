"""
Health check utilities for monitoring application status.
"""

import time
import psutil
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from pathlib import Path

from config.settings import settings


class HealthChecker:
    """Application health checker."""
    
    def __init__(self):
        """Initialize health checker."""
        self.logger = logging.getLogger(__name__)
        self.start_time = datetime.now()
    
    def get_health_status(self) -> Dict[str, Any]:
        """
        Get comprehensive health status.
        
        Returns:
            Dictionary containing health status information
        """
        try:
            return {
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'uptime': self._get_uptime(),
                'system': self._get_system_health(),
                'application': self._get_application_health(),
                'dependencies': self._get_dependencies_health(),
                'storage': self._get_storage_health()
            }
        except Exception as e:
            self.logger.error(f"Health check failed: {str(e)}")
            return {
                'status': 'unhealthy',
                'timestamp': datetime.now().isoformat(),
                'error': str(e)
            }
    
    def _get_uptime(self) -> Dict[str, Any]:
        """Get application uptime information."""
        uptime_delta = datetime.now() - self.start_time
        
        return {
            'started_at': self.start_time.isoformat(),
            'uptime_seconds': int(uptime_delta.total_seconds()),
            'uptime_human': str(uptime_delta).split('.')[0]  # Remove microseconds
        }
    
    def _get_system_health(self) -> Dict[str, Any]:
        """Get system resource health."""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Memory usage
            memory = psutil.virtual_memory()
            
            # Disk usage
            disk = psutil.disk_usage('/')
            
            return {
                'cpu_percent': cpu_percent,
                'memory': {
                    'total_gb': round(memory.total / (1024**3), 2),
                    'available_gb': round(memory.available / (1024**3), 2),
                    'used_percent': memory.percent
                },
                'disk': {
                    'total_gb': round(disk.total / (1024**3), 2),
                    'free_gb': round(disk.free / (1024**3), 2),
                    'used_percent': round((disk.used / disk.total) * 100, 1)
                }
            }
        except Exception as e:
            self.logger.warning(f"Could not get system health: {str(e)}")
            return {'error': 'system_health_unavailable'}
    
    def _get_application_health(self) -> Dict[str, Any]:
        """Get application-specific health."""
        try:
            health = {
                'configuration': 'ok',
                'directories': 'ok',
                'environment': settings.ENVIRONMENT,
                'debug_mode': settings.DEBUG_MODE
            }
            
            # Check configuration
            try:
                settings.validate()
            except Exception as e:
                health['configuration'] = f'error: {str(e)}'
            
            # Check required directories
            required_dirs = [
                settings.UPLOAD_DIR,
                settings.CACHE_DIR,
                settings.LOG_DIR
            ]
            
            for directory in required_dirs:
                dir_path = Path(directory)
                if not dir_path.exists():
                    health['directories'] = f'missing: {directory}'
                    break
                elif not dir_path.is_dir():
                    health['directories'] = f'not_directory: {directory}'
                    break
            
            return health
            
        except Exception as e:
            return {'error': f'application_health_error: {str(e)}'}
    
    def _get_dependencies_health(self) -> Dict[str, Any]:
        """Check health of external dependencies."""
        dependencies = {}
        
        # Check OpenAI API key
        if settings.OPENAI_API_KEY:
            if settings.OPENAI_API_KEY.startswith('sk-'):
                dependencies['openai_api_key'] = 'configured'
            else:
                dependencies['openai_api_key'] = 'invalid_format'
        else:
            dependencies['openai_api_key'] = 'missing'
        
        # Check AI service availability
        try:
            from services.ai_service import AIService
            ai_service = AIService()
            ai_status = ai_service.get_service_status()
            dependencies['ai_service'] = 'available' if ai_status.get('available') else 'unavailable'
        except Exception as e:
            dependencies['ai_service'] = f'error: {str(e)}'
        
        return dependencies
    
    def _get_storage_health(self) -> Dict[str, Any]:
        """Check storage health."""
        storage = {}
        
        # Check directory sizes
        directories = {
            'uploads': settings.UPLOAD_DIR,
            'cache': settings.CACHE_DIR,
            'logs': settings.LOG_DIR
        }
        
        for name, path in directories.items():
            try:
                dir_path = Path(path)
                if dir_path.exists():
                    size = sum(f.stat().st_size for f in dir_path.rglob('*') if f.is_file())
                    storage[f'{name}_size_mb'] = round(size / (1024**2), 2)
                    
                    # Count files
                    file_count = len([f for f in dir_path.rglob('*') if f.is_file()])
                    storage[f'{name}_files'] = file_count
                else:
                    storage[f'{name}_size_mb'] = 0
                    storage[f'{name}_files'] = 0
            except Exception as e:
                storage[f'{name}_error'] = str(e)
        
        return storage
    
    def is_healthy(self) -> bool:
        """
        Quick health check.
        
        Returns:
            True if application is healthy, False otherwise
        """
        try:
            # Basic checks
            if not settings.OPENAI_API_KEY:
                return False
            
            # Check required directories exist
            required_dirs = [settings.UPLOAD_DIR, settings.CACHE_DIR, settings.LOG_DIR]
            for directory in required_dirs:
                if not Path(directory).exists():
                    return False
            
            # Check system resources
            memory = psutil.virtual_memory()
            if memory.percent > 95:  # Less than 5% memory available
                return False
            
            disk = psutil.disk_usage('/')
            if (disk.free / disk.total) < 0.05:  # Less than 5% disk space
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Health check failed: {str(e)}")
            return False
    
    def get_readiness_status(self) -> Dict[str, Any]:
        """
        Get readiness status for container orchestration.
        
        Returns:
            Dictionary with readiness information
        """
        try:
            # Check if application is ready to serve requests
            ready = True
            checks = {}
            
            # Configuration check
            try:
                settings.validate()
                checks['configuration'] = 'ready'
            except Exception as e:
                checks['configuration'] = f'not_ready: {str(e)}'
                ready = False
            
            # Dependencies check
            if not settings.OPENAI_API_KEY:
                checks['api_key'] = 'not_ready: missing'
                ready = False
            else:
                checks['api_key'] = 'ready'
            
            # Storage check
            required_dirs = [settings.UPLOAD_DIR, settings.CACHE_DIR, settings.LOG_DIR]
            for directory in required_dirs:
                if not Path(directory).exists():
                    checks['storage'] = f'not_ready: missing {directory}'
                    ready = False
                    break
            else:
                checks['storage'] = 'ready'
            
            return {
                'ready': ready,
                'timestamp': datetime.now().isoformat(),
                'checks': checks
            }
            
        except Exception as e:
            return {
                'ready': False,
                'timestamp': datetime.now().isoformat(),
                'error': str(e)
            }


# Global health checker instance
health_checker = HealthChecker()


def get_health_status() -> Dict[str, Any]:
    """Get current health status."""
    return health_checker.get_health_status()


def is_healthy() -> bool:
    """Quick health check."""
    return health_checker.is_healthy()


def get_readiness_status() -> Dict[str, Any]:
    """Get readiness status."""
    return health_checker.get_readiness_status()


if __name__ == '__main__':
    """Run health check as standalone script."""
    import json
    
    print("Health Check Report")
    print("=" * 50)
    
    status = get_health_status()
    print(json.dumps(status, indent=2))
    
    print("\n" + "=" * 50)
    print(f"Overall Status: {'HEALTHY' if is_healthy() else 'UNHEALTHY'}")