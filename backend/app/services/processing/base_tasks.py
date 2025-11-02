"""Base task classes with progress tracking, error handling, and monitoring."""
import logging
import time
import traceback
from typing import Any, Dict, Optional
from celery import Task
from celery.exceptions import Retry, Reject
from app.core.redis import redis_client

logger = logging.getLogger(__name__)


class BaseTask(Task):
    """Base task class with common functionality."""
    
    def __init__(self):
        self.start_time = None
        self.end_time = None
        self.progress = 0
        self.total_steps = 100
        self.current_step = 0
        self.result = None
        self.error = None
    
    def update_progress(self, progress: int, message: str = "") -> None:
        """Update task progress."""
        self.progress = max(0, min(100, progress))
        self.current_step = int((progress / 100) * self.total_steps)
        
        # Update progress in Redis for monitoring
        if hasattr(self, "request") and self.request.id:
            self._update_redis_progress(progress, message)
        
        logger.info(f"Task {self.name} progress: {self.progress}% - {message}")
    
    def _update_redis_progress(self, progress: int, message: str) -> None:
        """Update progress information in Redis."""
        try:
            task_progress = {
                "task_id": self.request.id,
                "task_name": self.name,
                "progress": progress,
                "message": message,
                "start_time": self.start_time,
                "current_time": time.time(),
            }
            redis_client.set(
                f"task_progress:{self.request.id}",
                task_progress,
                ttl=3600  # 1 hour
            )
        except Exception as e:
            logger.error(f"Failed to update Redis progress: {e}")
    
    def set_total_steps(self, total_steps: int) -> None:
        """Set the total number of steps for progress tracking."""
        self.total_steps = max(1, total_steps)
    
    def before_start(self, task_id, args, kwargs):
        """Called before task execution."""
        self.start_time = time.time()
        logger.info(f"Starting task {task_id}: {self.name}")
        
        # Initialize task status in Redis
        try:
            task_info = {
                "task_id": task_id,
                "task_name": self.name,
                "status": "STARTED",
                "start_time": self.start_time,
                "progress": 0,
            }
            redis_client.set(f"task_status:{task_id}", task_info, ttl=3600)
        except Exception as e:
            logger.error(f"Failed to initialize task status: {e}")
    
    def after_return(self, status, retval, task_id, args, kwargs, einfo):
        """Called after task completion (success or failure)."""
        self.end_time = time.time()
        execution_time = self.end_time - self.start_time if self.start_time else 0
        
        logger.info(f"Task {task_id} completed: {status} in {execution_time:.2f}s")
        
        # Update final task status in Redis
        try:
            task_info = {
                "task_id": task_id,
                "task_name": self.name,
                "status": status.upper(),
                "start_time": self.start_time,
                "end_time": self.end_time,
                "execution_time": execution_time,
                "progress": 100 if status == "SUCCESS" else self.progress,
                "result": retval if status == "SUCCESS" else None,
                "error": getattr(self, "error", None),
            }
            redis_client.set(f"task_status:{task_id}", task_info, ttl=3600)
        except Exception as e:
            logger.error(f"Failed to update task status: {e}")
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Called when task fails."""
        self.error = str(exc)
        logger.error(f"Task {task_id} failed: {exc}")
        logger.error(traceback.format_exception(exc.__class__, exc, exc.__traceback__))
    
    def on_retry(self, exc, task_id, args, kwargs, einfo):
        """Called when task is retried."""
        logger.warning(f"Task {task_id} retrying: {exc}")


class ProgressTrackingTask(BaseTask):
    """Task class with detailed progress tracking."""
    
    def __init__(self):
        super().__init__()
        self.progress_callbacks = []
    
    def add_progress_callback(self, callback):
        """Add a callback function for progress updates."""
        self.progress_callbacks.append(callback)
    
    def update_progress(self, progress: int, message: str = "") -> None:
        """Update progress and notify callbacks."""
        super().update_progress(progress, message)
        
        # Notify progress callbacks
        for callback in self.progress_callbacks:
            try:
                callback(progress, message)
            except Exception as e:
                logger.error(f"Progress callback failed: {e}")


class MonitoringTask(BaseTask):
    """Task class with performance monitoring."""
    
    def __init__(self):
        super().__init__()
        self.metrics = {}
    
    def start_timer(self, metric_name: str) -> None:
        """Start timing a metric."""
        self.metrics[metric_name] = {"start": time.time()}
    
    def end_timer(self, metric_name: str) -> float:
        """End timing a metric and return duration."""
        if metric_name not in self.metrics:
            return 0
        
        duration = time.time() - self.metrics[metric_name]["start"]
        self.metrics[metric_name]["duration"] = duration
        return duration
    
    def record_metric(self, metric_name: str, value: Any) -> None:
        """Record a metric value."""
        if metric_name not in self.metrics:
            self.metrics[metric_name] = {}
        self.metrics[metric_name]["value"] = value
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get all recorded metrics."""
        return self.metrics.copy()
    
    def log_metrics(self) -> None:
        """Log all recorded metrics."""
        for metric_name, metric_data in self.metrics.items():
            duration = metric_data.get("duration")
            value = metric_data.get("value")
            
            if duration:
                logger.info(f"{metric_name} took {duration:.2f}s")
            if value is not None:
                logger.info(f"{metric_name}: {value}")


class ResilientTask(ProgressTrackingTask, MonitoringTask):
    """Task class with automatic retry and error handling."""
    
    max_retries = 3
    default_retry_delay = 60  # seconds
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Handle task failure with retry logic."""
        # Don't retry on certain exceptions
        if self.should_reject_exc(exc):
            logger.error(f"Rejecting task {task_id} permanently: {exc}")
            raise Reject(exc, requeue=False)
        
        # Retry on retryable exceptions
        if self.request.retries < self.max_retries:
            logger.info(f"Retrying task {task_id} (attempt {self.request.retries + 1}/{self.max_retries})")
            raise self.retry(
                exc=exc,
                countdown=self.calculate_retry_delay(self.request.retries),
                max_retries=self.max_retries
            )
        
        # Max retries exceeded
        logger.error(f"Task {task_id} failed after {self.max_retries} retries: {exc}")
        super().on_failure(exc, task_id, args, kwargs, einfo)
    
    def should_reject_exc(self, exc) -> bool:
        """Determine if an exception should reject the task permanently."""
        reject_exceptions = (
            MemoryError,
            KeyboardInterrupt,
            SystemExit,
            NotImplementedError,
        )
        return isinstance(exc, reject_exceptions)
    
    def calculate_retry_delay(self, attempt: int) -> int:
        """Calculate retry delay with exponential backoff."""
        return self.default_retry_delay * (2 ** attempt)