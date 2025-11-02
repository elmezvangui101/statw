"""
Data Pipeline Monitoring Module

This module provides comprehensive data quality monitoring and health tracking
for the data pipeline system. It includes real-time monitoring, alerting,
metrics collection, and quality assessment capabilities.

Main Components:
- quality_monitor: Core monitoring functionality
- alerts: Alert management and notification system
- metrics: Metrics collection and tracking
"""

from .quality_monitor import (
    DataQualityMonitor,
    QualityMetrics,
    QualityThresholds,
    DataAnomaly,
    SourceHealth,
    ProcessingError,
    QualityReport
)

from .alerts import (
    AlertManager,
    AlertChannel,
    EmailAlert,
    SlackAlert,
    WebhookAlert,
    AlertRule
)

from .metrics import (
    MetricsCollector,
    MetricPoint,
    MetricType,
    TimeSeriesMetrics,
    PerformanceMetrics,
    QualityMetrics
)

__all__ = [
    # Core monitoring
    'DataQualityMonitor',
    'QualityMetrics',
    'QualityThresholds',
    'DataAnomaly',
    'SourceHealth',
    'ProcessingError',
    'QualityReport',
    
    # Alerting
    'AlertManager',
    'AlertChannel',
    'EmailAlert',
    'SlackAlert',
    'WebhookAlert',
    'AlertRule',
    
    # Metrics
    'MetricsCollector',
    'MetricPoint',
    'MetricType',
    'TimeSeriesMetrics',
    'PerformanceMetrics',
    'QualityMetrics'
]

__version__ = "1.0.0"
