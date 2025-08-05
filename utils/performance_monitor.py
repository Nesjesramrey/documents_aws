"""
Performance monitoring utilities for the document processing application.
"""
import time
import psutil
import threading
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict, deque
import logging

from config.settings import settings
from utils.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class PerformanceMetric:
    """Individual performance metric."""
    name: str
    value: float
    unit: str
    timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class OperationStats:
    """Statistics for a specific operation."""
    operation_name: str
    total_calls: int = 0
    total_time: float = 0.0
    min_time: float = float('inf')
    max_time: float = 0.0
    avg_time: float = 0.0
    success_count: int = 0
    error_count: int = 0
    last_execution: Optional[datetime] = None
    recent_times: deque = field(default_factory=lambda: deque(maxlen=100))
    
    def add_execution(self, execution_time: float, success: bool = True):
        """Add execution data."""
        self.total_calls += 1
        self.total_time += execution_time
        self.min_time = min(self.min_time, execution_time)
        self.max_time = max(self.max_time, execution_time)
        self.avg_time = self.total_time / self.total_calls
        self.last_execution = datetime.now()
        self.recent_times.append(execution_time)
        
        if success:
            self.success_count += 1
        else:
            self.error_count += 1
    
    def get_recent_avg(self, count: int = 10) -> float:
        """Get average of recent executions."""
        if not self.recent_times:
            return 0.0
        
        recent = list(self.recent_times)[-count:]
        return sum(recent) / len(recent) if recent else 0.0
    
    def get_success_rate(self) -> float:
        """Get success rate as percentage."""
        if self.total_calls == 0:
            return 0.0
        return (self.success_count / self.total_calls) * 100


class PerformanceMonitor:
    """Performance monitoring system for the application."""
    
    def __init__(self, max_metrics: int = 10000):
        """
        Initialize performance monitor.
        
        Args:
            max_metrics: Maximum number of metrics to store.
        """
        self.max_metrics = max_metrics
        self.metrics: List[PerformanceMetric] = []
        self.operation_stats: Dict[str, OperationStats] = defaultdict(OperationStats)
        self.system_stats: Dict[str, Any] = {}
        self.lock = threading.Lock()
        self.start_time = datetime.now()
        
        # Start system monitoring thread
        self.monitoring_active = True
        self.monitor_thread = threading.Thread(target=self._monitor_system, daemon=True)
        self.monitor_thread.start()
        
        logger.info("PerformanceMonitor initialized")
    
    def record_metric(self, name: str, value: float, unit: str = "", metadata: Dict[str, Any] = None):
        """
        Record a performance metric.
        
        Args:
            name: Metric name.
            value: Metric value.
            unit: Unit of measurement.
            metadata: Additional metadata.
        """
        with self.lock:
            metric = PerformanceMetric(
                name=name,
                value=value,
                unit=unit,
                timestamp=datetime.now(),
                metadata=metadata or {}
            )
            
            self.metrics.append(metric)
            
            # Cleanup old metrics if over limit
            if len(self.metrics) > self.max_metrics:
                self.metrics = self.metrics[-self.max_metrics:]
    
    def time_operation(self, operation_name: str):
        """
        Decorator to time operations.
        
        Args:
            operation_name: Name of the operation.
        """
        def decorator(func: Callable):
            def wrapper(*args, **kwargs):
                start_time = time.time()
                success = True
                
                try:
                    result = func(*args, **kwargs)
                    return result
                except Exception as e:
                    success = False
                    raise
                finally:
                    execution_time = time.time() - start_time
                    
                    with self.lock:
                        if operation_name not in self.operation_stats:
                            self.operation_stats[operation_name] = OperationStats(operation_name)
                        
                        self.operation_stats[operation_name].add_execution(execution_time, success)
                    
                    # Record as metric
                    self.record_metric(
                        f"{operation_name}_execution_time",
                        execution_time,
                        "seconds",
                        {"success": success}
                    )
            
            return wrapper
        return decorator
    
    def start_operation(self, operation_name: str) -> 'OperationTimer':
        """
        Start timing an operation manually.
        
        Args:
            operation_name: Name of the operation.
            
        Returns:
            OperationTimer context manager.
        """
        return OperationTimer(self, operation_name)
    
    def get_operation_stats(self, operation_name: str = None) -> Dict[str, Any]:
        """
        Get operation statistics.
        
        Args:
            operation_name: Specific operation name, or None for all.
            
        Returns:
            Dictionary with operation statistics.
        """
        with self.lock:
            if operation_name:
                if operation_name in self.operation_stats:
                    stats = self.operation_stats[operation_name]
                    return {
                        "operation_name": stats.operation_name,
                        "total_calls": stats.total_calls,
                        "total_time": stats.total_time,
                        "avg_time": stats.avg_time,
                        "min_time": stats.min_time if stats.min_time != float('inf') else 0,
                        "max_time": stats.max_time,
                        "success_rate": stats.get_success_rate(),
                        "recent_avg": stats.get_recent_avg(),
                        "last_execution": stats.last_execution.isoformat() if stats.last_execution else None
                    }
                else:
                    return {"error": f"Operation '{operation_name}' not found"}
            else:
                return {
                    op_name: {
                        "operation_name": stats.operation_name,
                        "total_calls": stats.total_calls,
                        "avg_time": stats.avg_time,
                        "success_rate": stats.get_success_rate(),
                        "last_execution": stats.last_execution.isoformat() if stats.last_execution else None
                    }
                    for op_name, stats in self.operation_stats.items()
                }
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get current system statistics."""
        with self.lock:
            return self.system_stats.copy()
    
    def get_metrics_summary(self, hours: int = 1) -> Dict[str, Any]:
        """
        Get summary of metrics from the last N hours.
        
        Args:
            hours: Number of hours to look back.
            
        Returns:
            Metrics summary.
        """
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        with self.lock:
            recent_metrics = [
                metric for metric in self.metrics
                if metric.timestamp > cutoff_time
            ]
            
            if not recent_metrics:
                return {"message": "No metrics found in the specified time range"}
            
            # Group metrics by name
            metric_groups = defaultdict(list)
            for metric in recent_metrics:
                metric_groups[metric.name].append(metric.value)
            
            summary = {}
            for name, values in metric_groups.items():
                summary[name] = {
                    "count": len(values),
                    "avg": sum(values) / len(values),
                    "min": min(values),
                    "max": max(values),
                    "total": sum(values)
                }
            
            return {
                "time_range_hours": hours,
                "total_metrics": len(recent_metrics),
                "metric_types": len(metric_groups),
                "metrics": summary
            }
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Get comprehensive performance report."""
        uptime = datetime.now() - self.start_time
        
        return {
            "uptime": {
                "seconds": uptime.total_seconds(),
                "formatted": str(uptime)
            },
            "system_stats": self.get_system_stats(),
            "operation_stats": self.get_operation_stats(),
            "metrics_summary": self.get_metrics_summary(1),
            "top_operations": self._get_top_operations(),
            "performance_issues": self._detect_performance_issues()
        }
    
    def _get_top_operations(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get top operations by various metrics."""
        with self.lock:
            operations = list(self.operation_stats.values())
            
            # Sort by total time
            by_total_time = sorted(operations, key=lambda x: x.total_time, reverse=True)[:limit]
            
            # Sort by average time
            by_avg_time = sorted(operations, key=lambda x: x.avg_time, reverse=True)[:limit]
            
            # Sort by call count
            by_calls = sorted(operations, key=lambda x: x.total_calls, reverse=True)[:limit]
            
            return {
                "by_total_time": [
                    {"name": op.operation_name, "total_time": op.total_time, "calls": op.total_calls}
                    for op in by_total_time
                ],
                "by_avg_time": [
                    {"name": op.operation_name, "avg_time": op.avg_time, "calls": op.total_calls}
                    for op in by_avg_time
                ],
                "by_calls": [
                    {"name": op.operation_name, "calls": op.total_calls, "avg_time": op.avg_time}
                    for op in by_calls
                ]
            }
    
    def _detect_performance_issues(self) -> List[Dict[str, Any]]:
        """Detect potential performance issues."""
        issues = []
        
        with self.lock:
            # Check for slow operations
            for op_name, stats in self.operation_stats.items():
                if stats.avg_time > 10.0:  # Operations taking more than 10 seconds
                    issues.append({
                        "type": "slow_operation",
                        "operation": op_name,
                        "avg_time": stats.avg_time,
                        "description": f"Operation '{op_name}' has high average execution time"
                    })
                
                # Check for high error rates
                if stats.get_success_rate() < 90 and stats.total_calls > 5:
                    issues.append({
                        "type": "high_error_rate",
                        "operation": op_name,
                        "success_rate": stats.get_success_rate(),
                        "description": f"Operation '{op_name}' has low success rate"
                    })
            
            # Check system resources
            if self.system_stats.get("memory_percent", 0) > 80:
                issues.append({
                    "type": "high_memory_usage",
                    "memory_percent": self.system_stats.get("memory_percent"),
                    "description": "High memory usage detected"
                })
            
            if self.system_stats.get("cpu_percent", 0) > 80:
                issues.append({
                    "type": "high_cpu_usage",
                    "cpu_percent": self.system_stats.get("cpu_percent"),
                    "description": "High CPU usage detected"
                })
        
        return issues
    
    def _monitor_system(self):
        """Background thread to monitor system resources."""
        while self.monitoring_active:
            try:
                # Get system stats
                cpu_percent = psutil.cpu_percent(interval=1)
                memory = psutil.virtual_memory()
                disk = psutil.disk_usage('/')
                
                with self.lock:
                    self.system_stats = {
                        "cpu_percent": cpu_percent,
                        "memory_percent": memory.percent,
                        "memory_available_gb": memory.available / (1024**3),
                        "memory_used_gb": memory.used / (1024**3),
                        "disk_percent": disk.percent,
                        "disk_free_gb": disk.free / (1024**3),
                        "timestamp": datetime.now().isoformat()
                    }
                
                # Record as metrics
                self.record_metric("cpu_usage", cpu_percent, "percent")
                self.record_metric("memory_usage", memory.percent, "percent")
                self.record_metric("disk_usage", disk.percent, "percent")
                
                # Sleep for monitoring interval
                time.sleep(30)  # Monitor every 30 seconds
                
            except Exception as e:
                logger.error(f"Error in system monitoring: {str(e)}")
                time.sleep(60)  # Wait longer on error
    
    def cleanup(self):
        """Clean up monitoring resources."""
        self.monitoring_active = False
        if self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=5)
        
        logger.info("PerformanceMonitor cleaned up")


class OperationTimer:
    """Context manager for timing operations."""
    
    def __init__(self, monitor: PerformanceMonitor, operation_name: str):
        """
        Initialize operation timer.
        
        Args:
            monitor: Performance monitor instance.
            operation_name: Name of the operation.
        """
        self.monitor = monitor
        self.operation_name = operation_name
        self.start_time = None
        self.success = True
    
    def __enter__(self):
        """Start timing."""
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Stop timing and record results."""
        if self.start_time is not None:
            execution_time = time.time() - self.start_time
            self.success = exc_type is None
            
            with self.monitor.lock:
                if self.operation_name not in self.monitor.operation_stats:
                    self.monitor.operation_stats[self.operation_name] = OperationStats(self.operation_name)
                
                self.monitor.operation_stats[self.operation_name].add_execution(execution_time, self.success)
            
            # Record as metric
            self.monitor.record_metric(
                f"{self.operation_name}_execution_time",
                execution_time,
                "seconds",
                {"success": self.success}
            )


# Global performance monitor instance
performance_monitor = PerformanceMonitor()