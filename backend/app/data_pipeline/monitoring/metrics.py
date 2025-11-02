"""
Metrics Collection System

This module provides comprehensive metrics collection and tracking capabilities
for monitoring data pipeline performance, quality, and health.
"""

import time
import asyncio
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Callable
from dataclasses import dataclass, field
from enum import Enum
import json
import logging
from collections import defaultdict, deque
import statistics
import numpy as np


logger = logging.getLogger(__name__)


class MetricType(Enum):
    """Types of metrics."""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    TIMER = "timer"
    PERCENTILE = "percentile"


@dataclass
class MetricPoint:
    """Individual metric data point."""
    timestamp: datetime
    value: Union[int, float, str]
    labels: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TimeSeriesData:
    """Time series metric data."""
    metric_name: str
    metric_type: MetricType
    points: deque = field(default_factory=lambda: deque(maxlen=10000))
    labels: Dict[str, str] = field(default_factory=dict)

    def add_point(self, value: Union[int, float], labels: Optional[Dict[str, str]] = None):
        """Add a data point."""
        point = MetricPoint(
            timestamp=datetime.now(),
            value=value,
            labels=labels or {}
        )
        self.points.append(point)

    def get_latest(self, count: int = 1) -> List[MetricPoint]:
        """Get the most recent data points."""
        return list(self.points)[-count:]

    def get_range(self, start_time: datetime, end_time: datetime) -> List[MetricPoint]:
        """Get data points in a time range."""
        return [p for p in self.points if start_time <= p.timestamp <= end_time]

    def calculate_statistics(self, count: Optional[int] = None) -> Dict[str, float]:
        """Calculate statistics for recent data points."""
        points = self.get_latest(count) if count else list(self.points)
        values = [p.value for p in points if isinstance(p.value, (int, float))]

        if not values:
            return {}

        return {
            "count": len(values),
            "min": min(values),
            "max": max(values),
            "mean": statistics.mean(values),
            "median": statistics.median(values),
            "std_dev": statistics.stdev(values) if len(values) > 1 else 0.0,
            "p95": np.percentile(values, 95) if len(values) >= 20 else max(values),
            "p99": np.percentile(values, 99) if len(values) >= 20 else max(values)
        }


class MetricsStore(ABC):
    """Abstract base class for metrics storage backends."""

    @abstractmethod
    async def store_metric(self, metric_name: str, metric_type: MetricType, point: MetricPoint):
        """Store a metric point."""
        pass

    @abstractmethod
    async def get_metrics(
        self,
        metric_name: str,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[MetricPoint]:
        """Retrieve metrics for a given name and time range."""
        pass

    @abstractmethod
    async def query_metrics(
        self,
        query: str,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> Dict[str, List[MetricPoint]]:
        """Query metrics using a query string."""
        pass


class InMemoryMetricsStore(MetricsStore):
    """In-memory metrics storage for development and testing."""

    def __init__(self):
        self.metrics: Dict[str, TimeSeriesData] = {}
        self.lock = asyncio.Lock()

    async def store_metric(self, metric_name: str, metric_type: MetricType, point: MetricPoint):
        """Store a metric point in memory."""
        async with self.lock:
            if metric_name not in self.metrics:
                self.metrics[metric_name] = TimeSeriesData(
                    metric_name=metric_name,
                    metric_type=metric_type
                )

            self.metrics[metric_name].points.append(point)

    async def get_metrics(
        self,
        metric_name: str,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[MetricPoint]:
        """Retrieve metrics from memory."""
        if metric_name not in self.metrics:
            return []

        ts_data = self.metrics[metric_name]
        points = list(ts_data.points)

        if start_time or end_time:
            filtered_points = []
            for point in points:
                if start_time and point.timestamp < start_time:
                    continue
                if end_time and point.timestamp > end_time:
                    continue
                filtered_points.append(point)
            points = filtered_points

        return sorted(points, key=lambda p => p.timestamp)

    async def query_metrics(
        self,
        query: str,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> Dict[str, List[MetricPoint]]:
        """Query metrics (simple implementation for now)."""
        # For now, just return all metrics
        result = {}
        for metric_name in self.metrics:
            result[metric_name] = await self.get_metrics(metric_name, start_time, end_time)
        return result


@dataclass
class PerformanceMetrics:
    """Performance monitoring metrics."""
    response_time_ms: float = 0.0
    throughput_per_second: float = 0.0
    error_rate: float = 0.0
    cpu_usage_percent: float = 0.0
    memory_usage_mb: float = 0.0
    disk_usage_percent: float = 0.0
    network_latency_ms: float = 0.0
    active_connections: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "response_time_ms": self.response_time_ms,
            "throughput_per_second": self.throughput_per_second,
            "error_rate": self.error_rate,
            "cpu_usage_percent": self.cpu_usage_percent,
            "memory_usage_mb": self.memory_usage_mb,
            "disk_usage_percent": self.disk_usage_percent,
            "network_latency_ms": self.network_latency_ms,
            "active_connections": self.active_connections
        }


@dataclass
class QualityMetrics:
    """Data quality metrics."""
    completeness_score: float = 0.0
    accuracy_score: float = 0.0
    consistency_score: float = 0.0
    timeliness_score: float = 0.0
    validity_score: float = 0.0
    uniqueness_score: float = 0.0
    overall_score: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "completeness_score": self.completeness_score,
            "accuracy_score": self.accuracy_score,
            "consistency_score": self.consistency_score,
            "timeliness_score": self.timeliness_score,
            "validity_score": self.validity_score,
            "uniqueness_score": self.uniqueness_score,
            "overall_score": self.overall_score
        }


class MetricsCollector:
    """Main metrics collection and management system."""

    def __init__(self, store: Optional[MetricsStore] = None):
        self.store = store or InMemoryMetricsStore()
        self.callbacks: Dict[str, Callable] = {}
        self.active_timers: Dict[str, float] = {}
        self.counters: Dict[str, Union[int, float]] = defaultdict(float)
        self.gauges: Dict[str, Union[int, float]] = {}

    async def increment_counter(
        self,
        name: str,
        value: float = 1.0,
        labels: Optional[Dict[str, str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Increment a counter metric."""
        try:
            self.counters[name] += value

            point = MetricPoint(
                timestamp=datetime.now(),
                value=self.counters[name],
                labels=labels or {},
                metadata=metadata or {}
            )

            await self.store.store_metric(name, MetricType.COUNTER, point)
            logger.debug(f"Counter incremented: {name} = {self.counters[name]}")

        except Exception as e:
            logger.error(f"Error incrementing counter {name}: {e}")

    async def set_gauge(
        self,
        name: str,
        value: Union[int, float],
        labels: Optional[Dict[str, str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Set a gauge metric."""
        try:
            self.gauges[name] = value

            point = MetricPoint(
                timestamp=datetime.now(),
                value=value,
                labels=labels or {},
                metadata=metadata or {}
            )

            await self.store.store_metric(name, MetricType.GAUGE, point)
            logger.debug(f"Gauge set: {name} = {value}")

        except Exception as e:
            logger.error(f"Error setting gauge {name}: {e}")

    async def record_histogram(
        self,
        name: str,
        value: Union[int, float],
        labels: Optional[Dict[str, str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Record a histogram metric."""
        try:
            point = MetricPoint(
                timestamp=datetime.now(),
                value=value,
                labels=labels or {},
                metadata=metadata or {}
            )

            await self.store.store_metric(name, MetricType.HISTOGRAM, point)
            logger.debug(f"Histogram recorded: {name} = {value}")

        except Exception as e:
            logger.error(f"Error recording histogram {name}: {e}")

    async def time_function(self, metric_name: str):
        """Context manager for timing function execution."""
        return TimerContext(self, metric_name)

    async def record_timer(self, name: str, duration_ms: float, labels: Optional[Dict[str, str]] = None):
        """Record a timer metric."""
        try:
            point = MetricPoint(
                timestamp=datetime.now(),
                value=duration_ms,
                labels=labels or {},
                metadata={}
            )

            await self.store.store_metric(name, MetricType.TIMER, point)
            logger.debug(f"Timer recorded: {name} = {duration_ms}ms")

        except Exception as e:
            logger.error(f"Error recording timer {name}: {e}")

    async def collect_system_metrics(self):
        """Collect system performance metrics."""
        try:
            import psutil

            performance = PerformanceMetrics(
                cpu_usage_percent=psutil.cpu_percent(interval=1),
                memory_usage_mb=psutil.virtual_memory().used / (1024 * 1024),
                disk_usage_percent=psutil.disk_usage('/').percent,
                active_connections=len(psutil.net_connections())
            )

            await self.set_gauge("system.cpu_usage_percent", performance.cpu_usage_percent)
            await self.set_gauge("system.memory_usage_mb", performance.memory_usage_mb)
            await self.set_gauge("system.disk_usage_percent", performance.disk_usage_percent)
            await self.set_gauge("system.active_connections", performance.active_connections)

        except ImportError:
            logger.warning("psutil not available, system metrics collection disabled")
        except Exception as e:
            logger.error(f"Error collecting system metrics: {e}")

    async def collect_pipeline_metrics(self, pipeline_stats: Dict[str, Any]):
        """Collect pipeline-specific metrics."""
        try:
            # Processing metrics
            await self.set_gauge(
                "pipeline.records_processed",
                pipeline_stats.get("records_processed", 0)
            )

            await self.set_gauge(
                "pipeline.records_per_second",
                pipeline_stats.get("records_per_second", 0)
            )

            await self.set_gauge(
                "pipeline.processing_latency_ms",
                pipeline_stats.get("processing_latency_ms", 0)
            )

            await self.increment_counter(
                "pipeline.processing_errors",
                pipeline_stats.get("errors", 0)
            )

            # Data quality metrics
            quality_data = pipeline_stats.get("quality_metrics", {})
            quality = QualityMetrics(
                completeness_score=quality_data.get("completeness_score", 0.0),
                accuracy_score=quality_data.get("accuracy_score", 0.0),
                consistency_score=quality_data.get("consistency_score", 0.0),
                timeliness_score=quality_data.get("timeliness_score", 0.0),
                validity_score=quality_data.get("validity_score", 0.0),
                uniqueness_score=quality_data.get("uniqueness_score", 0.0),
                overall_score=quality_data.get("overall_score", 0.0)
            )

            await self.set_gauge("pipeline.overall_quality_score", quality.overall_score)
            await self.set_gauge("pipeline.completeness_score", quality.completeness_score)
            await self.set_gauge("pipeline.accuracy_score", quality.accuracy_score)

        except Exception as e:
            logger.error(f"Error collecting pipeline metrics: {e}")

    async def get_metric_statistics(
        self,
        metric_name: str,
        hours: int = 24
    ) -> Dict[str, Any]:
        """Get statistics for a metric over a time period."""
        try:
            end_time = datetime.now()
            start_time = end_time - timedelta(hours=hours)

            points = await self.store.get_metrics(metric_name, start_time, end_time)
            values = [p.value for p in points if isinstance(p.value, (int, float))]

            if not values:
                return {"count": 0}

            return {
                "count": len(values),
                "min": min(values),
                "max": max(values),
                "mean": statistics.mean(values),
                "median": statistics.median(values),
                "std_dev": statistics.stdev(values) if len(values) > 1 else 0.0,
                "p95": np.percentile(values, 95) if len(values) >= 20 else max(values),
                "p99": np.percentile(values, 99) if len(values) >= 20 else max(values),
                "latest": values[-1] if values else 0
            }

        except Exception as e:
            logger.error(f"Error getting metric statistics for {metric_name}: {e}")
            return {"count": 0, "error": str(e)}

    async def export_metrics_json(self, hours: int = 24) -> str:
        """Export metrics as JSON."""
        try:
            end_time = datetime.now()
            start_time = end_time - timedelta(hours=hours)

            # Get all metric names from store
            all_metrics = await self.store.query_metrics("*", start_time, end_time)

            export_data = {
                "export_timestamp": datetime.now().isoformat(),
                "time_range": {
                    "start": start_time.isoformat(),
                    "end": end_time.isoformat()
                },
                "metrics": {}
            }

            for metric_name, points in all_metrics.items():
                # Group points by labels
                labeled_points = defaultdict(list)
                for point in points:
                    label_key = json.dumps(point.labels, sort_keys=True)
                    labeled_points[label_key].append({
                        "timestamp": point.timestamp.isoformat(),
                        "value": point.value,
                        "metadata": point.metadata
                    })

                export_data["metrics"][metric_name] = {
                    "points": dict(labeled_points),
                    "count": len(points)
                }

            return json.dumps(export_data, indent=2)

        except Exception as e:
            logger.error(f"Error exporting metrics: {e}")
            return json.dumps({"error": str(e)})

    def register_callback(self, name: str, callback: Callable):
        """Register a metrics collection callback."""
        self.callbacks[name] = callback
        logger.info(f"Registered metrics callback: {name}")

    async def run_callbacks(self):
        """Run all registered metrics collection callbacks."""
        for name, callback in self.callbacks.items():
            try:
                await callback()
            except Exception as e:
                logger.error(f"Error running callback {name}: {e}")


class TimerContext:
    """Context manager for timing operations."""

    def __init__(self, collector: MetricsCollector, metric_name: str):
        self.collector = collector
        self.metric_name = metric_name
        self.start_time = None

    async def __aenter__(self):
        self.start_time = time.time()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            duration_ms = (time.time() - self.start_time) * 1000
            await self.collector.record_timer(self.metric_name, duration_ms)


# Utility functions for common metrics
def create_quality_metric_decorator(collector: MetricsCollector, metric_name: str):
    """Decorator to automatically collect metrics for quality checks."""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            async with collector.time_function(metric_name):
                try:
                    result = await func(*args, **kwargs)
                    await collector.increment_counter(f"{metric_name}.success")
                    return result
                except Exception as e:
                    await collector.increment_counter(f"{metric_name}.errors")
                    raise
        return wrapper
    return decorator


def create_performance_metric_decorator(collector: MetricsCollector, metric_name: str):
    """Decorator to automatically collect performance metrics."""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                await collector.increment_counter(f"{metric_name}.success")
                return result
            except Exception as e:
                await collector.increment_counter(f"{metric_name}.errors")
                raise
            finally:
                execution_time = time.time() - start_time
                await collector.record_timer(f"{metric_name}.execution_time", execution_time * 1000)
        return wrapper
    return decorator
