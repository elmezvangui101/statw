"""Monitoring and metrics collection for async processing."""
import logging
import time
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from collections import defaultdict, deque
from app.core.redis import redis_client
from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class TaskMetrics:
    """Task execution metrics."""
    task_id: str
    task_name: str
    start_time: float
    end_time: Optional[float] = None
    status: str = "RUNNING"
    progress: int = 0
    memory_usage: Optional[int] = None
    cpu_time: Optional[float] = None
    error_message: Optional[str] = None
    retry_count: int = 0


@dataclass
class SystemMetrics:
    """System-level metrics."""
    timestamp: float
    active_tasks: int
    completed_tasks: int
    failed_tasks: int
    queued_tasks: int
    worker_count: int
    memory_usage_mb: float
    cpu_usage_percent: float
    cache_hit_rate: float
    queue_lengths: Dict[str, int]


class MetricsCollector:
    """Collects and stores performance metrics."""
    
    def __init__(self, max_history: int = 1000):
        self.max_history = max_history
        self.task_metrics_history: Dict[str, deque] = defaultdict(
            lambda: deque(maxlen=max_history)
        )
        self.system_metrics_history: deque = deque(maxlen=max_history)
        self.alerts: List[Dict[str, Any]] = []
        self.thresholds = {
            "task_duration_warning": 300,  # 5 minutes
            "task_duration_critical": 600,  # 10 minutes
            "memory_usage_warning": 500,  # MB
            "memory_usage_critical": 1000,  # MB
            "cache_hit_rate_warning": 70,  # %
            "queue_length_warning": 100,
            "error_rate_warning": 10,  # %
        }
    
    def start_task(self, task_id: str, task_name: str, **kwargs) -> None:
        """Record task start."""
        metrics = TaskMetrics(
            task_id=task_id,
            task_name=task_name,
            start_time=time.time(),
            **kwargs
        )
        
        self.task_metrics_history[task_name].append(metrics)
        logger.info(f"Started tracking task {task_id} ({task_name})")
    
    def update_task_progress(self, task_id: str, task_name: str, progress: int, **kwargs) -> None:
        """Update task progress."""
        # Find the latest metrics for this task
        task_metrics = self.task_metrics_history[task_name]
        for metrics in reversed(task_metrics):
            if metrics.task_id == task_id:
                metrics.progress = progress
                for key, value in kwargs.items():
                    setattr(metrics, key, value)
                break
    
    def complete_task(self, task_id: str, task_name: str, status: str = "SUCCESS", **kwargs) -> None:
        """Record task completion."""
        task_metrics = self.task_metrics_history[task_name]
        for metrics in reversed(task_metrics):
            if metrics.task_id == task_id:
                metrics.end_time = time.time()
                metrics.status = status
                for key, value in kwargs.items():
                    setattr(metrics, key, value)
                
                # Check for performance issues
                self._check_task_performance(metrics)
                break
        
        logger.info(f"Completed task {task_id} ({task_name}) with status: {status}")
    
    def record_system_metrics(self) -> SystemMetrics:
        """Record system-level metrics."""
        metrics = SystemMetrics(
            timestamp=time.time(),
            active_tasks=self._get_active_task_count(),
            completed_tasks=self._get_completed_task_count(),
            failed_tasks=self._get_failed_task_count(),
            queued_tasks=self._get_queued_task_count(),
            worker_count=self._get_worker_count(),
            memory_usage_mb=self._get_memory_usage(),
            cpu_usage_percent=self._get_cpu_usage(),
            cache_hit_rate=self._get_cache_hit_rate(),
            queue_lengths=self._get_queue_lengths()
        )
        
        self.system_metrics_history.append(metrics)
        
        # Check for system alerts
        self._check_system_health(metrics)
        
        return metrics
    
    def _get_active_task_count(self) -> int:
        """Get count of active tasks."""
        count = 0
        for task_deque in self.task_metrics_history.values():
            for metrics in task_deque:
                if metrics.status == "RUNNING":
                    count += 1
        return count
    
    def _get_completed_task_count(self) -> int:
        """Get count of completed tasks."""
        count = 0
        for task_deque in self.task_metrics_history.values():
            for metrics in task_deque:
                if metrics.status == "SUCCESS":
                    count += 1
        return count
    
    def _get_failed_task_count(self) -> int:
        """Get count of failed tasks."""
        count = 0
        for task_deque in self.task_metrics_history.values():
            for metrics in task_deque:
                if metrics.status == "FAILURE":
                    count += 1
        return count
    
    def _get_queued_task_count(self) -> int:
        """Get count of queued tasks."""
        # This would query Celery for queued tasks
        return 0
    
    def _get_worker_count(self) -> int:
        """Get number of active workers."""
        # This would query Celery for worker count
        return 2  # Mock value
    
    def _get_memory_usage(self) -> float:
        """Get current memory usage in MB."""
        # This would get actual system memory usage
        import psutil
        return psutil.virtual_memory().used / (1024 * 1024)
    
    def _get_cpu_usage(self) -> float:
        """Get current CPU usage percentage."""
        import psutil
        return psutil.cpu_percent(interval=1)
    
    def _get_cache_hit_rate(self) -> float:
        """Get Redis cache hit rate."""
        try:
            redis_info = redis_client.redis.info()
            hits = redis_info.get("keyspace_hits", 0)
            misses = redis_info.get("keyspace_misses", 0)
            total = hits + misses
            return (hits / total * 100) if total > 0 else 0
        except Exception:
            return 0
    
    def _get_queue_lengths(self) -> Dict[str, int]:
        """Get lengths of different queues."""
        # This would query Celery for queue lengths
        return {"default": 0, "high": 0, "low": 0}
    
    def _check_task_performance(self, metrics: TaskMetrics) -> None:
        """Check task performance and generate alerts."""
        if metrics.end_time and metrics.start_time:
            duration = metrics.end_time - metrics.start_time
            
            if duration > self.thresholds["task_duration_critical"]:
                self._create_alert(
                    "task_duration_critical",
                    f"Task {metrics.task_name} took {duration:.1f}s (critical threshold)",
                    {"task_id": metrics.task_id, "duration": duration}
                )
            elif duration > self.thresholds["task_duration_warning"]:
                self._create_alert(
                    "task_duration_warning",
                    f"Task {metrics.task_name} took {duration:.1f}s (warning threshold)",
                    {"task_id": metrics.task_id, "duration": duration}
                )
    
    def _check_system_health(self, metrics: SystemMetrics) -> None:
        """Check system health and generate alerts."""
        if metrics.memory_usage_mb > self.thresholds["memory_usage_critical"]:
            self._create_alert(
                "memory_usage_critical",
                f"Memory usage critical: {metrics.memory_usage_mb:.1f}MB",
                {"memory_usage": metrics.memory_usage_mb}
            )
        elif metrics.memory_usage_mb > self.thresholds["memory_usage_warning"]:
            self._create_alert(
                "memory_usage_warning",
                f"Memory usage high: {metrics.memory_usage_mb:.1f}MB",
                {"memory_usage": metrics.memory_usage_mb}
            )
        
        if metrics.cache_hit_rate < self.thresholds["cache_hit_rate_warning"]:
            self._create_alert(
                "cache_hit_rate_warning",
                f"Cache hit rate low: {metrics.cache_hit_rate:.1f}%",
                {"hit_rate": metrics.cache_hit_rate}
            )
        
        if metrics.failed_tasks > 0:
            total_tasks = metrics.completed_tasks + metrics.failed_tasks
            error_rate = (metrics.failed_tasks / total_tasks * 100) if total_tasks > 0 else 0
            
            if error_rate > self.thresholds["error_rate_warning"]:
                self._create_alert(
                    "high_error_rate",
                    f"High error rate: {error_rate:.1f}%",
                    {"error_rate": error_rate, "failed_tasks": metrics.failed_tasks}
                )
    
    def _create_alert(self, alert_type: str, message: str, data: Dict[str, Any]) -> None:
        """Create and store an alert."""
        alert = {
            "id": f"{alert_type}_{int(time.time())}",
            "type": alert_type,
            "message": message,
            "data": data,
            "timestamp": time.time(),
            "acknowledged": False
        }
        
        self.alerts.append(alert)
        logger.warning(f"ALERT: {message}")
    
    def get_task_metrics(self, task_name: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get task metrics for a specific task type."""
        task_metrics = self.task_metrics_history[task_name]
        return [asdict(metrics) for metrics in list(task_metrics)[-limit:]]
    
    def get_system_metrics(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent system metrics."""
        return [asdict(metrics) for metrics in list(self.system_metrics_history)[-limit:]]
    
    def get_alerts(self, acknowledged: Optional[bool] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Get alerts."""
        alerts = self.alerts
        if acknowledged is not None:
            alerts = [a for a in alerts if a["acknowledged"] == acknowledged]
        return alerts[-limit:]
    
    def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge an alert."""
        for alert in self.alerts:
            if alert["id"] == alert_id:
                alert["acknowledged"] = True
                return True
        return False
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary."""
        recent_metrics = list(self.system_metrics_history)[-10:]  # Last 10 entries
        
        if not recent_metrics:
            return {"status": "no_data"}
        
        latest = recent_metrics[-1]
        summary = {
            "timestamp": datetime.fromtimestamp(latest.timestamp).isoformat(),
            "active_tasks": latest.active_tasks,
            "completed_tasks": latest.completed_tasks,
            "failed_tasks": latest.failed_tasks,
            "memory_usage_mb": latest.memory_usage_mb,
            "cpu_usage_percent": latest.cpu_usage_percent,
            "cache_hit_rate": latest.cache_hit_rate,
            "worker_count": latest.worker_count,
            "alerts": {
                "total": len(self.alerts),
                "unacknowledged": len([a for a in self.alerts if not a["acknowledged"]])
            }
        }
        
        # Calculate trends
        if len(recent_metrics) >= 2:
            first = recent_metrics[0]
            summary["trends"] = {
                "memory_usage_change": latest.memory_usage_mb - first.memory_usage_mb,
                "cpu_usage_change": latest.cpu_usage_percent - first.cpu_usage_percent,
                "cache_hit_rate_change": latest.cache_hit_rate - first.cache_hit_rate
            }
        
        return summary


class MetricsExporter:
    """Exports metrics to external monitoring systems."""
    
    def __init__(self, collector: MetricsCollector):
        self.collector = collector
    
    async def export_to_redis(self) -> None:
        """Export metrics to Redis for external access."""
        try:
            # Export system metrics
            system_metrics = self.collector.get_system_metrics(limit=1)
            if system_metrics:
                await redis_client.set(
                    "metrics:system:latest",
                    system_metrics[-1],
                    ttl=300
                )
            
            # Export performance summary
            summary = self.collector.get_performance_summary()
            await redis_client.set(
                "metrics:summary",
                summary,
                ttl=300
            )
            
            # Export recent alerts
            alerts = self.collector.get_alerts(limit=10)
            await redis_client.set(
                "metrics:alerts",
                alerts,
                ttl=300
            )
            
        except Exception as e:
            logger.error(f"Failed to export metrics to Redis: {e}")
    
    def export_to_prometheus(self) -> Dict[str, str]:
        """Export metrics in Prometheus format."""
        prometheus_metrics = []
        
        # Add system metrics
        system_metrics = self.collector.get_system_metrics(limit=1)
        if system_metrics:
            metrics = system_metrics[-1]
            
            prometheus_metrics.extend([
                f'statw_active_tasks {metrics["active_tasks"]}',
                f'statw_completed_tasks {metrics["completed_tasks"]}',
                f'statw_failed_tasks {metrics["failed_tasks"]}',
                f'statw_memory_usage_mb {metrics["memory_usage_mb"]:.2f}',
                f'statw_cpu_usage_percent {metrics["cpu_usage_percent"]:.2f}',
                f'statw_cache_hit_rate {metrics["cache_hit_rate"]:.2f}',
                f'statw_worker_count {metrics["worker_count"]}'
            ])
        
        return {
            "content": "\n".join(prometheus_metrics),
            "content_type": "text/plain"
        }


# Global metrics collector instance
metrics_collector = MetricsCollector()
metrics_exporter = MetricsExporter(metrics_collector)


async def record_task_start(task_id: str, task_name: str, **kwargs) -> None:
    """Convenience function to record task start."""
    metrics_collector.start_task(task_id, task_name, **kwargs)


async def record_task_progress(task_id: str, task_name: str, progress: int, **kwargs) -> None:
    """Convenience function to record task progress."""
    metrics_collector.update_task_progress(task_id, task_name, progress, **kwargs)


async def record_task_completion(task_id: str, task_name: str, status: str = "SUCCESS", **kwargs) -> None:
    """Convenience function to record task completion."""
    metrics_collector.complete_task(task_id, task_name, status, **kwargs)


async def record_system_metrics() -> SystemMetrics:
    """Convenience function to record system metrics."""
    return metrics_collector.record_system_metrics()


async def get_performance_summary() -> Dict[str, Any]:
    """Convenience function to get performance summary."""
    return metrics_collector.get_performance_summary()


async def export_metrics() -> None:
    """Convenience function to export metrics."""
    await metrics_exporter.export_to_redis()