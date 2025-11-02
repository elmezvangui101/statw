"""
Data Quality Monitor

Comprehensive data quality monitoring and health tracking system for data pipelines.
This module provides real-time monitoring, alerting, metrics collection, and quality assessment.
"""

import asyncio
import json
import logging
import os
import statistics
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable, Union, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum
import numpy as np
import pandas as pd
from collections import defaultdict, deque
import smtplib
import aiohttp
import aiofiles


from .alerts import (
    AlertManager,
    AlertRule,
    AlertSeverity,
    Alert,
    create_default_alert_rules
)
from .metrics import (
    MetricsCollector,
    MetricType,
    QualityMetrics,
    PerformanceMetrics,
    TimeSeriesData
)


logger = logging.getLogger(__name__)


class DataQualityLevel(Enum):
    """Data quality levels."""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"
    CRITICAL = "critical"


class AnomalyType(Enum):
    """Types of data anomalies."""
    OUTLIER = "outlier"
    MISSING_VALUE = "missing_value"
    INVALID_FORMAT = "invalid_format"
    DUPLICATE = "duplicate"
    INCONSISTENT = "inconsistent"
    TREND_BREAK = "trend_break"


@dataclass
class DataAnomaly:
    """Data anomaly information."""
    id: str
    type: AnomalyType
    timestamp: datetime
    value: Any
    expected_value: Optional[Any] = None
    severity: str = "medium"
    description: str = ""
    location: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SourceHealth:
    """Data source health status."""
    source_name: str
    is_available: bool
    last_successful_fetch: Optional[datetime] = None
    last_error: Optional[str] = None
    error_count: int = 0
    avg_response_time: float = 0.0
    success_rate: float = 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ProcessingError:
    """Processing error information."""
    id: str
    timestamp: datetime
    error_type: str
    message: str
    severity: str
    component: str
    stack_trace: Optional[str] = None
    resolved: bool = False
    resolution_time: Optional[datetime] = None


@dataclass
class QualityThresholds:
    """Quality monitoring thresholds."""
    # Data freshness thresholds
    max_data_age_hours: int = 24
    max_stale_data_hours: int = 48
    
    # Completeness thresholds
    min_completeness_score: float = 0.95
    min_required_fields_completeness: float = 0.99
    
    # Anomaly thresholds
    max_anomaly_rate: float = 0.05
    max_outlier_percentage: float = 0.02
    
    # Source availability thresholds
    min_source_availability: float = 0.99
    max_source_error_rate: float = 0.01
    
    # Processing thresholds
    max_processing_error_rate: float = 0.05
    max_processing_latency_seconds: float = 300
    
    # Quality score thresholds
    min_overall_quality_score: float = 0.8
    min_quality_score_good: float = 0.9
    
    # Performance thresholds
    max_cpu_usage: float = 80.0
    max_memory_usage: float = 85.0
    max_disk_usage: float = 90.0


@dataclass
class QualityReport:
    """Comprehensive quality report."""
    timestamp: datetime
    overall_quality_score: float
    quality_level: DataQualityLevel
    metrics: QualityMetrics
    anomalies: List[DataAnomaly]
    source_health: List[SourceHealth]
    processing_errors: List[ProcessingError]
    performance_metrics: PerformanceMetrics
    recommendations: List[str]
    summary: str


class DataQualityMonitor:
    """Main data quality monitoring system."""

    def __init__(
        self,
        thresholds: Optional[QualityThresholds] = None,
        metrics_store: Optional[Any] = None,
        alert_manager: Optional[AlertManager] = None
    ):
        self.thresholds = thresholds or QualityThresholds()
        self.metrics_collector = MetricsCollector(metrics_store)
        self.alert_manager = alert_manager or AlertManager()
        
        # Data storage
        self.data_sources: Dict[str, Dict[str, Any]] = {}
        self.data_cache: Dict[str, Any] = {}
        self.quality_history: deque = deque(maxlen=1000)
        self.anomaly_history: deque = deque(maxlen=10000)
        self.performance_history: deque = deque(maxlen=1000)
        
        # Monitoring state
        self.monitoring_active = False
        self.monitoring_task: Optional[asyncio.Task] = None
        
        # Custom quality checks
        self.custom_checks: Dict[str, Callable] = {}
        
        # Initialize default alert rules
        self._setup_default_alerts()

    def _setup_default_alerts(self):
        """Setup default alert rules."""
        rules = create_default_alert_rules()
        for rule in rules:
            self.alert_manager.add_rule(rule)

    async def register_data_source(
        self,
        name: str,
        source_config: Dict[str, Any]
    ):
        """Register a data source for monitoring."""
        self.data_sources[name] = {
            "config": source_config,
            "last_checked": None,
            "status": "unknown",
            "metadata": {}
        }
        logger.info(f"Registered data source: {name}")

    async def register_custom_quality_check(
        self,
        name: str,
        check_function: Callable
    ):
        """Register a custom quality check function."""
        self.custom_checks[name] = check_function
        logger.info(f"Registered custom quality check: {name}")

    async def monitor_data_freshness(
        self,
        data_sources: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Monitor data freshness across all or specified data sources.
        
        Args:
            data_sources: Optional list of data source names to monitor
            
        Returns:
            Dictionary containing freshness metrics
        """
        try:
            sources_to_check = data_sources or list(self.data_sources.keys())
            freshness_data = {}
            max_age_hours = 0
            
            for source_name in sources_to_check:
                source_config = self.data_sources.get(source_name, {})
                last_update = source_config.get("last_updated")
                
                if last_update:
                    age_hours = (datetime.now() - last_update).total_seconds() / 3600
                    freshness_data[source_name] = {
                        "age_hours": age_hours,
                        "is_fresh": age_hours <= self.thresholds.max_data_age_hours,
                        "is_stale": age_hours > self.thresholds.max_stale_data_hours,
                        "last_update": last_update.isoformat()
                    }
                    max_age_hours = max(max_age_hours, age_hours)
                else:
                    freshness_data[source_name] = {
                        "age_hours": float('inf'),
                        "is_fresh": False,
                        "is_stale": True,
                        "last_update": None,
                        "error": "No timestamp available"
                    }
                    max_age_hours = float('inf')

            # Record metrics
            await self.metrics_collector.set_gauge(
                "data_freshness.max_age_hours",
                max_age_hours if max_age_hours != float('inf') else 999
            )

            # Check for freshness violations
            violations = [
                name for name, data in freshness_data.items()
                if not data["is_fresh"]
            ]

            if violations:
                await self.metrics_collector.increment_counter("data_freshness.violations")
                logger.warning(f"Data freshness violations: {violations}")

            # Check against alert rule
            await self.alert_manager.evaluate_rule(
                self.alert_manager.rules["data_freshness"],
                {"max_age_hours": max_age_hours if max_age_hours != float('inf') else 999}
            )

            return {
                "overall_max_age_hours": max_age_hours,
                "fresh_sources": len([s for s in freshness_data.values() if s["is_fresh"]]),
                "stale_sources": len([s for s in freshness_data.values() if s["is_stale"]]),
                "violations": violations,
                "details": freshness_data
            }

        except Exception as e:
            logger.error(f"Error monitoring data freshness: {e}")
            return {"error": str(e)}

    async def detect_data_anomalies(
        self,
        data: Union[pd.DataFrame, Dict[str, Any], List[Any]],
        columns: Optional[List[str]] = None,
        method: str = "statistical"
    ) -> List[DataAnomaly]:
        """
        Detect anomalies in data using various methods.
        
        Args:
            data: Data to analyze for anomalies
            columns: Specific columns to analyze
            method: Anomaly detection method ('statistical', 'isolation_forest', 'custom')
            
        Returns:
            List of detected anomalies
        """
        try:
            anomalies = []

            if isinstance(data, pd.DataFrame):
                # DataFrame anomaly detection
                columns_to_check = columns or data.columns.tolist()
                
                for column in columns_to_check:
                    column_anomalies = await self._detect_column_anomalies(
                        data[column], column, method
                    )
                    anomalies.extend(column_anomalies)

            elif isinstance(data, dict):
                # Dictionary anomaly detection
                for key, value in data.items():
                    if isinstance(value, (int, float)):
                        anomalies.extend(
                            await self._detect_value_anomaly(key, value, method)
                        )

            elif isinstance(data, list):
                # List anomaly detection
                for i, value in enumerate(data):
                    if isinstance(value, (int, float)):
                        anomalies.extend(
                            await self._detect_value_anomaly(f"index_{i}", value, method)
                        )

            # Record metrics
            await self.metrics_collector.increment_counter("anomalies.detected", len(anomalies))

            # Update anomaly rate
            total_records = len(data) if isinstance(data, (list, pd.DataFrame)) else len(data)
            anomaly_rate = len(anomalies) / max(total_records, 1)

            await self.metrics_collector.record_histogram("anomalies.rate", anomaly_rate)

            # Check against alert rules
            await self.alert_manager.evaluate_rule(
                self.alert_manager.rules["data_anomaly"],
                {"anomaly_count": len(anomalies)}
            )

            # Store anomalies in history
            self.anomaly_history.extend(anomalies)

            logger.info(f"Detected {len(anomalies)} anomalies using method: {method}")
            return anomalies

        except Exception as e:
            logger.error(f"Error detecting anomalies: {e}")
            return []

    async def _detect_column_anomalies(
        self,
        series: pd.Series,
        column_name: str,
        method: str
    ) -> List[DataAnomaly]:
        """Detect anomalies in a specific column."""
        anomalies = []

        try:
            if method == "statistical":
                # Z-score based anomaly detection
                mean = series.mean()
                std = series.std()
                
                if std > 0:
                    z_scores = np.abs((series - mean) / std)
                    threshold = 3.0
                    
                    outlier_indices = series[z_scores > threshold].index
                    
                    for idx in outlier_indices:
                        anomalies.append(DataAnomaly(
                            id=f"anomaly_{column_name}_{idx}_{int(time.time())}",
                            type=AnomalyType.OUTLIER,
                            timestamp=datetime.now(),
                            value=series[idx],
                            expected_value=mean,
                            severity="medium",
                            description=f"Statistical outlier in column {column_name}",
                            location=f"column:{column_name},row:{idx}",
                            metadata={"z_score": z_scores[idx], "threshold": threshold}
                        ))

            # Check for missing values
            missing_count = series.isnull().sum()
            if missing_count > 0:
                anomalies.append(DataAnomaly(
                    id=f"missing_{column_name}_{int(time.time())}",
                    type=AnomalyType.MISSING_VALUE,
                    timestamp=datetime.now(),
                    value=None,
                    expected_value="non-null value",
                    severity="high" if missing_count > len(series) * 0.1 else "medium",
                    description=f"Missing values in column {column_name}",
                    location=f"column:{column_name}",
                    metadata={"missing_count": missing_count, "total_count": len(series)}
                ))

        except Exception as e:
            logger.error(f"Error detecting column anomalies for {column_name}: {e}")

        return anomalies

    async def _detect_value_anomaly(
        self,
        name: str,
        value: Union[int, float],
        method: str
    ) -> List[DataAnomaly]:
        """Detect anomalies in a single value."""
        anomalies = []

        try:
            # For now, simple threshold-based detection
            if value < 0 or value > 1e6:  # Arbitrary thresholds
                anomalies.append(DataAnomaly(
                    id=f"anomaly_{name}_{int(time.time())}",
                    type=AnomalyType.OUTLIER,
                    timestamp=datetime.now(),
                    value=value,
                    severity="medium",
                    description=f"Value out of expected range: {value}",
                    location=name
                ))

        except Exception as e:
            logger.error(f"Error detecting value anomaly for {name}: {e}")

        return anomalies

    async def validate_source_availability(self) -> Dict[str, SourceHealth]:
        """
        Validate availability of all registered data sources.
        
        Returns:
            Dictionary mapping source names to their health status
        """
        try:
            source_health = {}

            for source_name, source_config in self.data_sources.items():
                try:
                    start_time = time.time()
                    
                    # Simulate source availability check
                    # In real implementation, this would make actual HTTP requests, DB connections, etc.
                    is_available = await self._check_source_availability(source_config)
                    
                    response_time = (time.time() - start_time) * 1000
                    
                    # Update source health
                    health = SourceHealth(
                        source_name=source_name,
                        is_available=is_available,
                        last_successful_fetch=datetime.now() if is_available else None,
                        avg_response_time=response_time,
                        success_rate=self._calculate_source_success_rate(source_name, is_available)
                    )

                    if not is_available:
                        health.error_count = self.data_sources[source_name].get("error_count", 0) + 1
                        health.last_error = f"Source unavailable at {datetime.now()}"

                    source_health[source_name] = health
                    
                    # Update cache
                    self.data_sources[source_name].update({
                        "last_checked": datetime.now(),
                        "status": "available" if is_available else "unavailable",
                        "response_time": response_time,
                        "error_count": health.error_count
                    })

                    # Record metrics
                    await self.metrics_collector.set_gauge(
                        f"source.{source_name}.availability",
                        1.0 if is_available else 0.0
                    )
                    
                    await self.metrics_collector.set_gauge(
                        f"source.{source_name}.response_time",
                        response_time
                    )

                except Exception as e:
                    logger.error(f"Error checking source {source_name}: {e}")
                    source_health[source_name] = SourceHealth(
                        source_name=source_name,
                        is_available=False,
                        last_error=str(e),
                        error_count=self.data_sources[source_name].get("error_count", 0) + 1
                    )

            # Check for critical availability issues
            unavailable_sources = [
                name for name, health in source_health.items()
                if not health.is_available
            ]

            if unavailable_sources:
                await self.alert_manager.evaluate_rule(
                    self.alert_manager.rules["source_availability"],
                    {"unavailable_sources": len(unavailable_sources)}
                )

            return source_health

        except Exception as e:
            logger.error(f"Error validating source availability: {e}")
            return {}

    async def _check_source_availability(self, source_config: Dict[str, Any]) -> bool:
        """Check if a specific source is available."""
        # This is a placeholder implementation
        # In real usage, this would make actual connectivity checks
        try:
            source_type = source_config.get("type", "unknown")
            
            if source_type == "api":
                # Simulate API availability check
                return np.random.random() > 0.1  # 90% availability simulation
            elif source_type == "database":
                # Simulate DB availability check
                return np.random.random() > 0.05  # 95% availability simulation
            else:
                return True  # Default to available
                
        except Exception:
            return False

    def _calculate_source_success_rate(
        self,
        source_name: str,
        is_available: bool
    ) -> float:
        """Calculate success rate for a source."""
        source_data = self.data_sources.get(source_name, {})
        total_attempts = source_data.get("total_attempts", 0) + 1
        successful_attempts = source_data.get("successful_attempts", 0) + (1 if is_available else 0)
        
        self.data_sources[source_name]["total_attempts"] = total_attempts
        self.data_sources[source_name]["successful_attempts"] = successful_attempts
        
        return successful_attempts / total_attempts

    async def monitor_processing_errors(self) -> Dict[str, Any]:
        """
        Monitor pipeline processing errors and error rates.
        
        Returns:
            Dictionary containing error metrics
        """
        try:
            # Get recent errors from history
            recent_errors = [
                error for error in self.performance_history
                if error.get("timestamp", datetime.min) > datetime.now() - timedelta(hours=1)
            ]
            
            error_count = len(recent_errors)
            total_operations = len(recent_errors) + len([
                op for op in self.performance_history
                if op.get("timestamp", datetime.min) > datetime.now() - timedelta(hours=1)
                and op.get("status") == "success"
            ])
            
            error_rate = error_count / max(total_operations, 1)
            
            # Categorize errors by type
            error_types = defaultdict(int)
            error_components = defaultdict(int)
            
            for error in recent_errors:
                error_types[error.get("error_type", "unknown")] += 1
                error_components[error.get("component", "unknown")] += 1
            
            # Record metrics
            await self.metrics_collector.set_gauge(
                "processing.error_rate",
                error_rate
            )
            
            await self.metrics_collector.set_gauge(
                "processing.error_count_last_hour",
                error_count
            )
            
            await self.metrics_collector.set_gauge(
                "processing.success_rate",
                1.0 - error_rate
            )

            # Check against alert rules
            await self.alert_manager.evaluate_rule(
                self.alert_manager.rules["processing_errors"],
                {"error_rate": error_rate}
            )

            return {
                "error_rate": error_rate,
                "error_count": error_count,
                "total_operations": total_operations,
                "error_types": dict(error_types),
                "error_components": dict(error_components),
                "is_within_threshold": error_rate <= self.thresholds.max_processing_error_rate
            }

        except Exception as e:
            logger.error(f"Error monitoring processing errors: {e}")
            return {"error": str(e)}

    async def generate_quality_dashboard(self) -> Dict[str, Any]:
        """
        Generate comprehensive quality metrics dashboard.
        
        Returns:
            Dictionary containing dashboard data
        """
        try:
            # Get current timestamp
            current_time = datetime.now()
            
            # Gather all quality metrics
            dashboard_data = {
                "timestamp": current_time.isoformat(),
                "overview": {},
                "data_quality": {},
                "system_health": {},
                "performance": {},
                "trends": {}
            }
            
            # Data quality overview
            freshness_data = await self.monitor_data_freshness()
            source_health = await self.validate_source_availability()
            processing_data = await self.monitor_processing_errors()
            
            dashboard_data["overview"] = {
                "data_freshness": freshness_data.get("overall_max_age_hours", 0),
                "sources_available": sum(1 for h in source_health.values() if h.is_available),
                "total_sources": len(source_health),
                "processing_error_rate": processing_data.get("error_rate", 0),
                "quality_score": await self._calculate_overall_quality_score()
            }
            
            # Detailed metrics
            dashboard_data["data_quality"] = {
                "freshness": freshness_data,
                "source_health": {
                    name: {
                        "is_available": health.is_available,
                        "response_time": health.avg_response_time,
                        "success_rate": health.success_rate,
                        "error_count": health.error_count
                    }
                    for name, health in source_health.items()
                },
                "processing": processing_data
            }
            
            # System health
            system_stats = await self.metrics_collector.get_metric_statistics("system.cpu_usage_percent")
            memory_stats = await self.metrics_collector.get_metric_statistics("system.memory_usage_mb")
            
            dashboard_data["system_health"] = {
                "cpu": {
                    "current": system_stats.get("latest", 0),
                    "avg_24h": system_stats.get("mean", 0),
                    "max_24h": system_stats.get("max", 0)
                },
                "memory": {
                    "current_mb": memory_stats.get("latest", 0),
                    "avg_24h_mb": memory_stats.get("mean", 0)
                }
            }
            
            # Performance trends
            quality_trend = await self._get_quality_trend(24)  # 24 hours
            performance_trend = await self._get_performance_trend(24)
            
            dashboard_data["trends"] = {
                "quality_score": quality_trend,
                "performance": performance_trend
            }
            
            return dashboard_data

        except Exception as e:
            logger.error(f"Error generating quality dashboard: {e}")
            return {"error": str(e)}

    async def alert_on_quality_issues(
        self,
        severity_threshold: AlertSeverity = AlertSeverity.MEDIUM
    ) -> List[Alert]:
        """
        Check for quality issues and send alerts for critical problems.
        
        Args:
            severity_threshold: Minimum severity level for alerts
            
        Returns:
            List of generated alerts
        """
        try:
            alerts = []
            
            # Check data freshness
            freshness_data = await self.monitor_data_freshness()
            max_age = freshness_data.get("overall_max_age_hours", 0)
            
            if max_age > self.thresholds.max_stale_data_hours:
                alert = Alert(
                    id=f"freshness_{int(time.time())}",
                    rule_name="data_freshness",
                    severity=AlertSeverity.CRITICAL,
                    title="Critical Data Staleness",
                    message=f"Data is {max_age:.1f} hours old (threshold: {self.thresholds.max_stale_data_hours} hours)",
                    timestamp=datetime.now()
                )
                alerts.append(alert)
                await self.alert_manager.send_alert(alert, ["email", "slack"])
            
            # Check source availability
            source_health = await self.validate_source_availability()
            unavailable_count = sum(1 for h in source_health.values() if not h.is_available)
            
            if unavailable_count > 0:
                severity = AlertSeverity.CRITIAL if unavailable_count > len(source_health) * 0.5 else AlertSeverity.HIGH
                alert = Alert(
                    id=f"source_{int(time.time())}",
                    rule_name="source_availability",
                    severity=severity,
                    title="Data Sources Unavailable",
                    message=f"{unavailable_count}/{len(source_health)} data sources are unavailable",
                    timestamp=datetime.now()
                )
                alerts.append(alert)
                await self.alert_manager.send_alert(alert, ["email", "slack"])
            
            # Check processing errors
            processing_data = await self.monitor_processing_errors()
            error_rate = processing_data.get("error_rate", 0)
            
            if error_rate > self.thresholds.max_processing_error_rate:
                alert = Alert(
                    id=f"processing_{int(time.time())}",
                    rule_name="processing_errors",
                    severity=AlertSeverity.HIGH if error_rate > 0.1 else AlertSeverity.MEDIUM,
                    title="High Processing Error Rate",
                    message=f"Processing error rate is {error_rate:.2%} (threshold: {self.thresholds.max_processing_error_rate:.2%})",
                    timestamp=datetime.now()
                )
                alerts.append(alert)
                await self.alert_manager.send_alert(alert, ["email", "slack"])
            
            # Check overall quality score
            quality_score = await self._calculate_overall_quality_score()
            
            if quality_score < self.thresholds.min_overall_quality_score:
                alert = Alert(
                    id=f"quality_{int(time.time())}",
                    rule_name="quality_score",
                    severity=AlertSeverity.CRITICAL if quality_score < 0.6 else AlertSeverity.HIGH,
                    title="Low Data Quality Score",
                    message=f"Overall quality score is {quality_score:.3f} (threshold: {self.thresholds.min_overall_quality_score})",
                    timestamp=datetime.now()
                )
                alerts.append(alert)
                await self.alert_manager.send_alert(alert, ["email", "slack"])
            
            logger.info(f"Generated {len(alerts)} quality alerts")
            return alerts

        except Exception as e:
            logger.error(f"Error generating quality alerts: {e}")
            return []

    async def track_data_lineage(self) -> Dict[str, Any]:
        """
        Track data lineage through the pipeline.
        
        Returns:
            Dictionary containing lineage information
        """
        try:
            lineage_info = {
                "pipeline_stages": [],
                "data_flow": [],
                "transformations": [],
                "lineage_graph": {}
            }
            
            # Track each pipeline stage
            for stage_name, stage_config in self.data_sources.items():
                stage_info = {
                    "name": stage_name,
                    "type": stage_config.get("type", "unknown"),
                    "input_sources": stage_config.get("input_sources", []),
                    "output_targets": stage_config.get("output_targets", []),
                    "last_processed": stage_config.get("last_processed"),
                    "status": stage_config.get("status", "unknown")
                }
                lineage_info["pipeline_stages"].append(stage_info)
            
            # Build data flow graph
            for stage in lineage_info["pipeline_stages"]:
                stage_name = stage["name"]
                lineage_info["lineage_graph"][stage_name] = {
                    "inputs": stage["input_sources"],
                    "outputs": stage["output_targets"],
                    "dependents": [],
                    "dependencies": stage["input_sources"]
                }
            
            # Find dependents
            for stage_name, stage_info in lineage_info["lineage_graph"].items():
                for input_source in stage_info["inputs"]:
                    if input_source in lineage_info["lineage_graph"]:
                        lineage_info["lineage_graph"][input_source]["dependents"].append(stage_name)
            
            # Record lineage metrics
            await self.metrics_collector.set_gauge(
                "lineage.pipeline_stages_count",
                len(lineage_info["pipeline_stages"])
            )
            
            # Calculate data flow health
            stages_with_issues = [
                stage for stage in lineage_info["pipeline_stages"]
                if stage["status"] not in ["success", "completed"]
            ]
            
            await self.metrics_collector.set_gauge(
                "lineage.stages_with_issues",
                len(stages_with_issues)
            )
            
            return lineage_info

        except Exception as e:
            logger.error(f"Error tracking data lineage: {e}")
            return {"error": str(e)}

    async def calculate_quality_scores(self) -> QualityMetrics:
        """
        Calculate comprehensive quality scores across all dimensions.
        
        Returns:
            QualityMetrics object with scores for each dimension
        """
        try:
            # Completeness score
            completeness_score = await self._calculate_completeness_score()
            
            # Accuracy score
            accuracy_score = await self._calculate_accuracy_score()
            
            # Consistency score
            consistency_score = await self._calculate_consistency_score()
            
            # Timeliness score
            timeliness_score = await self._calculate_timeliness_score()
            
            # Validity score
            validity_score = await self._calculate_validity_score()
            
            # Uniqueness score
            uniqueness_score = await self._calculate_uniqueness_score()
            
            # Calculate overall score (weighted average)
            weights = {
                "completeness": 0.20,
                "accuracy": 0.25,
                "consistency": 0.15,
                "timeliness": 0.15,
                "validity": 0.15,
                "uniqueness": 0.10
            }
            
            overall_score = (
                completeness_score * weights["completeness"] +
                accuracy_score * weights["accuracy"] +
                consistency_score * weights["consistency"] +
                timeliness_score * weights["timeliness"] +
                validity_score * weights["validity"] +
                uniqueness_score * weights["uniqueness"]
            )
            
            quality_metrics = QualityMetrics(
                completeness_score=completeness_score,
                accuracy_score=accuracy_score,
                consistency_score=consistency_score,
                timeliness_score=timeliness_score,
                validity_score=validity_score,
                uniqueness_score=uniqueness_score,
                overall_score=overall_score
            )
            
            # Record metrics
            await self.metrics_collector.set_gauge("quality.overall_score", overall_score)
            await self.metrics_collector.set_gauge("quality.completeness_score", completeness_score)
            await self.metrics_collector.set_gauge("quality.accuracy_score", accuracy_score)
            await self.metrics_collector.set_gauge("quality.consistency_score", consistency_score)
            
            # Check against alert rules
            await self.alert_manager.evaluate_rule(
                self.alert_manager.rules["quality_score"],
                {"overall_quality_score": overall_score}
            )
            
            return quality_metrics

        except Exception as e:
            logger.error(f"Error calculating quality scores: {e}")
            return QualityMetrics()

    # Helper methods for quality score calculations
    async def _calculate_completeness_score(self) -> float:
        """Calculate data completeness score."""
        try:
            # Get missing value statistics from anomaly history
            missing_anomalies = [
                a for a in self.anomaly_history
                if a.type == AnomalyType.MISSING_VALUE
            ]
            
            if not missing_anomalies:
                return 1.0
            
            total_missing = sum(
                a.metadata.get("missing_count", 0) for a in missing_anomalies
            )
            
            # This is a simplified calculation
            # In practice, you'd need total record count
            return max(0.0, 1.0 - (total_missing / 10000))  # Assume 10k total records
            
        except Exception:
            return 0.8  # Default score

    async def _calculate_accuracy_score(self) -> float:
        """Calculate data accuracy score."""
        try:
            # Based on outlier detection and validation results
            outlier_anomalies = [
                a for a in self.anomaly_history
                if a.type == AnomalyType.OUTLIER
            ]
            
            # Simple accuracy calculation
            accuracy = max(0.0, 1.0 - (len(outlier_anomalies) / 1000))
            return min(1.0, accuracy)
            
        except Exception:
            return 0.9

    async def _calculate_consistency_score(self) -> float:
        """Calculate data consistency score."""
        try:
            # Check for inconsistent data patterns
            inconsistent_anomalies = [
                a for a in self.anomaly_history
                if a.type == AnomalyType.INCONSISTENT
            ]
            
            consistency = max(0.0, 1.0 - (len(inconsistent_anomalies) / 500))
            return min(1.0, consistency)
            
        except Exception:
            return 0.85

    async def _calculate_timeliness_score(self) -> float:
        """Calculate data timeliness score."""
        try:
            freshness_data = await self.monitor_data_freshness()
            max_age = freshness_data.get("overall_max_age_hours", 0)
            
            if max_age <= self.thresholds.max_data_age_hours:
                return 1.0
            elif max_age <= self.thresholds.max_stale_data_hours:
                return 0.7
            else:
                return 0.3
                
        except Exception:
            return 0.8

    async def _calculate_validity_score(self) -> float:
        """Calculate data validity score."""
        try:
            # Based on format validation and business rule checks
            invalid_anomalies = [
                a for a in self.anomaly_history
                if a.type == AnomalyType.INVALID_FORMAT
            ]
            
            validity = max(0.0, 1.0 - (len(invalid_anomalies) / 1000))
            return min(1.0, validity)
            
        except Exception:
            return 0.9

    async def _calculate_uniqueness_score(self) -> float:
        """Calculate data uniqueness score."""
        try:
            # Based on duplicate detection
            duplicate_anomalies = [
                a for a in self.anomaly_history
                if a.type == AnomalyType.DUPLICATE
            ]
            
            uniqueness = max(0.0, 1.0 - (len(duplicate_anomalies) / 2000))
            return min(1.0, uniqueness)
            
        except Exception:
            return 0.95

    async def _calculate_overall_quality_score(self) -> float:
        """Calculate overall quality score."""
        try:
            quality_metrics = await self.calculate_quality_scores()
            return quality_metrics.overall_score
        except Exception:
            return 0.8

    async def _get_quality_trend(self, hours: int) -> List[Dict[str, Any]]:
        """Get quality score trend over time."""
        try:
            trend_data = []
            end_time = datetime.now()
            start_time = end_time - timedelta(hours=hours)
            
            # Get recent quality history
            recent_quality = [
                q for q in self.quality_history
                if start_time <= q.get("timestamp", datetime.min) <= end_time
            ]
            
            for quality_data in recent_quality:
                trend_data.append({
                    "timestamp": quality_data["timestamp"].isoformat(),
                    "overall_score": quality_data.get("overall_score", 0),
                    "completeness": quality_data.get("completeness_score", 0),
                    "accuracy": quality_data.get("accuracy_score", 0)
                })
            
            return trend_data
            
        except Exception:
            return []

    async def _get_performance_trend(self, hours: int) -> List[Dict[str, Any]]:
        """Get performance metrics trend over time."""
        try:
            trend_data = []
            end_time = datetime.now()
            start_time = end_time - timedelta(hours=hours)
            
            # Get recent performance history
            recent_performance = [
                p for p in self.performance_history
                if start_time <= p.get("timestamp", datetime.min) <= end_time
            ]
            
            for perf_data in recent_performance:
                trend_data.append({
                    "timestamp": perf_data["timestamp"].isoformat(),
                    "cpu_usage": perf_data.get("cpu_usage_percent", 0),
                    "memory_usage": perf_data.get("memory_usage_mb", 0),
                    "response_time": perf_data.get("response_time_ms", 0)
                })
            
            return trend_data
            
        except Exception:
            return []

    async def generate_quality_report(self) -> QualityReport:
        """
        Generate comprehensive quality report.
        
        Returns:
            QualityReport object with all quality metrics and recommendations
        """
        try:
            # Gather all monitoring data
            quality_metrics = await self.calculate_quality_scores()
            freshness_data = await self.monitor_data_freshness()
            source_health = await self.validate_source_availability()
            processing_data = await self.monitor_processing_errors()
            lineage_data = await self.track_data_lineage()
            
            # Get recent anomalies
            recent_anomalies = [
                a for a in self.anomaly_history
                if a.timestamp > datetime.now() - timedelta(hours=24)
            ]
            
            # Determine overall quality level
            score = quality_metrics.overall_score
            if score >= 0.95:
                quality_level = DataQualityLevel.EXCELLENT
            elif score >= 0.85:
                quality_level = DataQualityLevel.GOOD
            elif score >= 0.70:
                quality_level = DataQualityLevel.FAIR
            elif score >= 0.50:
                quality_level = DataQualityLevel.POOR
            else:
                quality_level = DataQualityLevel.CRITICAL
            
            # Generate recommendations
            recommendations = await self._generate_recommendations(
                quality_metrics, freshness_data, source_health, processing_data
            )
            
            # Generate summary
            summary = self._generate_quality_summary(
                quality_metrics, freshness_data, source_health, processing_data
            )
            
            # Create report
            report = QualityReport(
                timestamp=datetime.now(),
                overall_quality_score=score,
                quality_level=quality_level,
                metrics=quality_metrics,
                anomalies=recent_anomalies,
                source_health=list(source_health.values()),
                processing_errors=[],  # Would be populated from actual error tracking
                performance_metrics=PerformanceMetrics(),  # Would be populated from actual metrics
                recommendations=recommendations,
                summary=summary
            )
            
            # Store report in history
            self.quality_history.append(asdict(report))
            
            return report

        except Exception as e:
            logger.error(f"Error generating quality report: {e}")
            return QualityReport(
                timestamp=datetime.now(),
                overall_quality_score=0.0,
                quality_level=DataQualityLevel.CRITICAL,
                metrics=QualityMetrics(),
                anomalies=[],
                source_health=[],
                processing_errors=[],
                performance_metrics=PerformanceMetrics(),
                recommendations=["Failed to generate quality report"],
                summary=f"Error: {str(e)}"
            )

    async def _generate_recommendations(
        self,
        quality_metrics: QualityMetrics,
        freshness_data: Dict[str, Any],
        source_health: Dict[str, SourceHealth],
        processing_data: Dict[str, Any]
    ) -> List[str]:
        """Generate quality improvement recommendations."""
        recommendations = []
        
        try:
            # Completeness recommendations
            if quality_metrics.completeness_score < 0.95:
                recommendations.append(
                    "Improve data completeness by implementing better data validation and collection processes"
                )
            
            # Freshness recommendations
            max_age = freshness_data.get("overall_max_age_hours", 0)
            if max_age > self.thresholds.max_data_age_hours:
                recommendations.append(
                    f"Data freshness is suboptimal (age: {max_age:.1f} hours). "
                    "Consider increasing update frequency or implementing real-time data ingestion."
                )
            
            # Source health recommendations
            unavailable_sources = [
                name for name, health in source_health.items()
                if not health.is_available
            ]
            if unavailable_sources:
                recommendations.append(
                    f"Investigate and resolve issues with {len(unavailable_sources)} unavailable data sources: {', '.join(unavailable_sources)}"
                )
            
            # Processing recommendations
            error_rate = processing_data.get("error_rate", 0)
            if error_rate > self.thresholds.max_processing_error_rate:
                recommendations.append(
                    f"High processing error rate ({error_rate:.2%}). "
                    "Review error logs and implement better error handling."
                )
            
            # Overall quality recommendations
            if quality_metrics.overall_score < self.thresholds.min_overall_quality_score:
                recommendations.append(
                    f"Overall quality score ({quality_metrics.overall_score:.3f}) is below threshold. "
                    "Review all quality dimensions and prioritize improvements."
                )
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {e}")
            recommendations.append("Unable to generate specific recommendations due to monitoring error")
        
        return recommendations

    def _generate_quality_summary(
        self,
        quality_metrics: QualityMetrics,
        freshness_data: Dict[str, Any],
        source_health: Dict[str, SourceHealth],
        processing_data: Dict[str, Any]
    ) -> str:
        """Generate quality summary text."""
        try:
            score = quality_metrics.overall_score
            max_age = freshness_data.get("overall_max_age_hours", 0)
            unavailable_count = sum(1 for h in source_health.values() if not h.is_available)
            error_rate = processing_data.get("error_rate", 0)
            
            summary = (
                f"Data quality score: {score:.3f}. "
                f"Data freshness: {max_age:.1f} hours old. "
                f"Source availability: {len(source_health) - unavailable_count}/{len(source_health)} sources available. "
                f"Processing error rate: {error_rate:.2%}."
            )
            
            if score >= 0.9:
                summary += " Quality is excellent."
            elif score >= 0.8:
                summary += " Quality is good."
            elif score >= 0.7:
                summary += " Quality is fair but needs attention."
            else:
                summary += " Quality is poor and requires immediate attention."
            
            return summary
            
        except Exception:
            return "Quality summary could not be generated due to monitoring errors."

    # Real-time monitoring control
    async def start_monitoring(self, interval_seconds: int = 60):
        """Start real-time monitoring."""
        if self.monitoring_active:
            logger.warning("Monitoring is already active")
            return
        
        self.monitoring_active = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop(interval_seconds))
        logger.info(f"Started real-time monitoring with {interval_seconds}s interval")

    async def stop_monitoring(self):
        """Stop real-time monitoring."""
        self.monitoring_active = False
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        logger.info("Stopped real-time monitoring")

    async def _monitoring_loop(self, interval_seconds: int):
        """Main monitoring loop."""
        while self.monitoring_active:
            try:
                # Run all monitoring checks
                await asyncio.gather(
                    self.monitor_data_freshness(),
                    self.validate_source_availability(),
                    self.monitor_processing_errors(),
                    self.calculate_quality_scores(),
                    self.metrics_collector.collect_system_metrics(),
                    self.alert_on_quality_issues()
                )
                
                # Wait for next iteration
                await asyncio.sleep(interval_seconds)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(interval_seconds)

    # Integration methods
    async def export_quality_report_json(self, filename: Optional[str] = None) -> str:
        """Export quality report as JSON."""
        try:
            report = await self.generate_quality_report()
            report_dict = asdict(report)
            
            # Convert datetime objects to ISO format strings
            for anomaly in report_dict["anomalies"]:
                if "timestamp" in anomaly:
                    anomaly["timestamp"] = anomaly["timestamp"].isoformat()
            
            for source in report_dict["source_health"]:
                if "last_successful_fetch" in source and source["last_successful_fetch"]:
                    source["last_successful_fetch"] = source["last_successful_fetch"].isoformat()
            
            report_dict["timestamp"] = report_dict["timestamp"].isoformat()
            
            json_report = json.dumps(report_dict, indent=2, default=str)
            
            # Save to file if filename provided
            if filename:
                async with aiofiles.open(filename, 'w') as f:
                    await f.write(json_report)
                logger.info(f"Quality report exported to {filename}")
            
            return json_report
            
        except Exception as e:
            logger.error(f"Error exporting quality report: {e}")
            return json.dumps({"error": str(e)})

    async def export_metrics_json(self, hours: int = 24) -> str:
        """Export metrics as JSON."""
        try:
            return await self.metrics_collector.export_metrics_json(hours)
        except Exception as e:
            logger.error(f"Error exporting metrics: {e}")
            return json.dumps({"error": str(e)})

    # Utility methods
    def get_monitoring_status(self) -> Dict[str, Any]:
        """Get current monitoring status."""
        return {
            "monitoring_active": self.monitoring_active,
            "data_sources_count": len(self.data_sources),
            "custom_checks_count": len(self.custom_checks),
            "alert_rules_count": len(self.alert_manager.rules),
            "alert_channels_count": len(self.alert_manager.channels),
            "anomalies_in_history": len(self.anomaly_history),
            "quality_reports_in_history": len(self.quality_history)
        }

    async def reset_monitoring_data(self):
        """Reset all monitoring data (use with caution)."""
        self.anomaly_history.clear()
        self.performance_history.clear()
        self.quality_history.clear()
        self.data_cache.clear()
        logger.warning("All monitoring data has been reset")
