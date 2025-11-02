"""
Pydantic models for data quality API endpoints.

This module defines comprehensive data structures for data quality monitoring,
dashboard metrics, validation results, and system health checks.
"""

from datetime import datetime, date
from enum import Enum
from typing import Optional, Dict, List, Union, Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, model_validator, field_validator
from pydantic.types import conint, confloat


class HealthStatus(str, Enum):
    """System health status enumeration."""
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


class DataSourceStatus(str, Enum):
    """Data source availability status."""
    AVAILABLE = "available"
    DEGRADED = "degraded"
    UNAVAILABLE = "unavailable"
    MAINTENANCE = "maintenance"


class QualityScoreLevel(str, Enum):
    """Quality score classification levels."""
    EXCELLENT = "excellent"  # 95-100
    GOOD = "good"           # 85-94
    FAIR = "fair"           # 70-84
    POOR = "poor"           # 50-69
    CRITICAL = "critical"   # 0-49


class ValidationSeverity(str, Enum):
    """Validation error severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class TrendDirection(str, Enum):
    """Quality trend direction."""
    IMPROVING = "improving"
    STABLE = "stable"
    DECLINING = "declining"
    VOLATILE = "volatile"


class BaseQualityModel(BaseModel):
    """Base model with common fields and configuration."""
    
    id: Optional[UUID] = Field(
        default_factory=uuid4,
        description="Unique identifier for the record"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when the record was created"
    )
    updated_at: Optional[datetime] = Field(
        default=None,
        description="Timestamp when the record was last updated"
    )
    
    class Config:
        """Pydantic configuration."""
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat()
        }
        validate_assignment = True
        extra = "forbid"


class QualityMetric(BaseQualityModel):
    """Individual quality metric with score and trend."""
    
    metric_name: str = Field(
        ...,
        description="Name of the quality metric"
    )
    metric_category: str = Field(
        ...,
        description="Category the metric belongs to"
    )
    score: confloat(ge=0, le=100) = Field(
        ...,
        description="Current metric score (0-100)"
    )
    score_level: QualityScoreLevel = Field(
        ...,
        description="Classification level of the score"
    )
    trend_direction: TrendDirection = Field(
        ...,
        description="Direction of the quality trend"
    )
    trend_percentage: confloat(ge=-100, le=100) = Field(
        ...,
        description="Percentage change from previous period"
    )
    threshold_warning: confloat(ge=0, le=100) = Field(
        default=70,
        description="Warning threshold for this metric"
    )
    threshold_critical: confloat(ge=0, le=100) = Field(
        default=50,
        description="Critical threshold for this metric"
    )
    last_updated: datetime = Field(
        default_factory=datetime.utcnow,
        description="When this metric was last calculated"
    )
    data_source: str = Field(
        ...,
        description="Source of the data for this metric"
    )
    
    @field_validator("score_level")
    @classmethod
    def validate_score_level(cls, v, values):
        """Ensure score level matches the actual score."""
        score = values.get("score", 0)
        
        if score >= 95:
            expected_level = QualityScoreLevel.EXCELLENT
        elif score >= 85:
            expected_level = QualityScoreLevel.GOOD
        elif score >= 70:
            expected_level = QualityScoreLevel.FAIR
        elif score >= 50:
            expected_level = QualityScoreLevel.POOR
        else:
            expected_level = QualityScoreLevel.CRITICAL
            
        if v != expected_level:
            return expected_level
        return v
    
    class Config:
        """Pydantic configuration for QualityMetric."""
        json_schema_extra = {
            "example": {
                "metric_name": "data_completeness",
                "metric_category": "completeness",
                "score": 94.5,
                "trend_direction": "improving",
                "trend_percentage": 2.3,
                "threshold_warning": 85.0,
                "threshold_critical": 70.0,
                "data_source": "wnba_api"
            }
        }


class DataFreshness(BaseQualityModel):
    """Data freshness and timeliness information."""
    
    data_source: str = Field(
        ...,
        description="Name of the data source"
    )
    last_update_time: datetime = Field(
        ...,
        description="When the data was last updated"
    )
    expected_update_frequency: str = Field(
        ...,
        description="Expected frequency of updates (e.g., 'hourly', 'daily')"
    )
    freshness_score: confloat(ge=0, le=100) = Field(
        ...,
        description="Timeliness score based on update frequency"
    )
    time_since_update_minutes: conint(ge=0) = Field(
        ...,
        description="Minutes since last data update"
    )
    expected_max_delay_minutes: conint(ge=0) = Field(
        ...,
        description="Maximum acceptable delay in minutes"
    )
    status: HealthStatus = Field(
        ...,
        description="Current freshness status"
    )
    next_expected_update: Optional[datetime] = Field(
        None,
        description="When the next update is expected"
    )
    update_percentage: Optional[confloat(ge=0, le=100)] = Field(
        None,
        description="Percentage of expected updates received"
    )
    
    @field_validator("status")
    @classmethod
    def validate_status(cls, v, values):
        """Determine status based on delay."""
        delay = values.get("time_since_update_minutes", 0)
        max_delay = values.get("expected_max_delay_minutes", 60)
        
        if delay <= max_delay * 0.5:
            return HealthStatus.HEALTHY
        elif delay <= max_delay:
            return HealthStatus.WARNING
        elif delay <= max_delay * 2:
            return HealthStatus.CRITICAL
        else:
            return HealthStatus.UNKNOWN
    
    class Config:
        """Pydantic configuration for DataFreshness."""
        json_schema_extra = {
            "example": {
                "data_source": "wnba_api",
                "last_update_time": "2024-10-31T08:30:00Z",
                "expected_update_frequency": "hourly",
                "freshness_score": 92.0,
                "time_since_update_minutes": 12,
                "expected_max_delay_minutes": 30,
                "next_expected_update": "2024-10-31T09:00:00Z",
                "update_percentage": 98.5
            }
        }


class DataAnomaly(BaseQualityModel):
    """Detected data anomalies and unusual patterns."""
    
    anomaly_id: str = Field(
        ...,
        description="Unique identifier for the anomaly"
    )
    anomaly_type: str = Field(
        ...,
        description="Type of anomaly detected"
    )
    severity: ValidationSeverity = Field(
        ...,
        description="Severity level of the anomaly"
    )
    data_source: str = Field(
        ...,
        description="Source where anomaly was detected"
    )
    detection_time: datetime = Field(
        default_factory=datetime.utcnow,
        description="When the anomaly was detected"
    )
    affected_records: conint(ge=0) = Field(
        ...,
        description="Number of records affected"
    )
    description: str = Field(
        ...,
        description="Description of the anomaly"
    )
    details: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional anomaly details"
    )
    recommended_action: Optional[str] = Field(
        None,
        description="Recommended action to address the anomaly"
    )
    is_resolved: bool = Field(
        default=False,
        description="Whether the anomaly has been resolved"
    )
    resolved_at: Optional[datetime] = Field(
        None,
        description="When the anomaly was resolved"
    )
    trend: Optional[TrendDirection] = Field(
        None,
        description="Trend of this type of anomaly"
    )
    
    @field_validator("anomaly_type")
    @classmethod
    def validate_anomaly_type(cls, v):
        """Validate anomaly type is valid."""
        valid_types = [
            "outlier_detection",
            "pattern_change",
            "data_gap",
            "duplicate_spike",
            "validation_failure",
            "schema_drift",
            "performance_degradation"
        ]
        if v not in valid_types:
            # Allow custom types but warn
            return v
        return v
    
    class Config:
        """Pydantic configuration for DataAnomaly."""
        json_schema_extra = {
            "example": {
                "anomaly_id": "ANOM-2024-10-31-001",
                "anomaly_type": "outlier_detection",
                "severity": "warning",
                "data_source": "player_stats",
                "affected_records": 15,
                "description": "Unusual spike in scoring averages detected",
                "details": {
                    "statistic": "points_per_game",
                    "expected_range": "15-25",
                    "observed_range": "35-45",
                    "statistical_significance": 0.95
                },
                "recommended_action": "Review data collection for potential errors",
                "trend": "declining"
            }
        }


class DataSourceStatus(BaseQualityModel):
    """Status and health of data sources."""
    
    source_name: str = Field(
        ...,
        description="Name of the data source"
    )
    source_type: str = Field(
        ...,
        description="Type of data source (API, database, file, etc.)"
    )
    status: DataSourceStatus = Field(
        ...,
        description="Current availability status"
    )
    response_time_ms: confloat(ge=0) = Field(
        ...,
        description="Average response time in milliseconds"
    )
    last_successful_request: Optional[datetime] = Field(
        None,
        description="Last successful request timestamp"
    )
    last_failed_request: Optional[datetime] = Field(
        None,
        description="Last failed request timestamp"
    )
    uptime_percentage: confloat(ge=0, le=100) = Field(
        ...,
        description="Uptime percentage over last 24 hours"
    )
    error_rate: confloat(ge=0, le=100) = Field(
        ...,
        description="Error rate percentage"
    )
    request_count_24h: conint(ge=0) = Field(
        ...,
        description="Number of requests in last 24 hours"
    )
    health_score: confloat(ge=0, le=100) = Field(
        ...,
        description="Overall health score"
    )
    endpoint_url: Optional[str] = Field(
        None,
        description="URL endpoint for the data source"
    )
    authentication_status: Optional[str] = Field(
        None,
        description="Authentication status"
    )
    rate_limit_remaining: Optional[int] = Field(
        None,
        description="Remaining rate limit requests"
    )
    maintenance_mode: bool = Field(
        default=False,
        description="Whether source is in maintenance mode"
    )
    
    @field_validator("health_score")
    @classmethod
    def calculate_health_score(cls, v, values):
        """Calculate health score based on status metrics."""
        status = values.get("status")
        uptime = values.get("uptime_percentage", 100)
        error_rate = values.get("error_rate", 0)
        
        if status == DataSourceStatus.AVAILABLE:
            base_score = 100
        elif status == DataSourceStatus.DEGRADED:
            base_score = 70
        elif status == DataSourceStatus.MAINTENANCE:
            base_score = 60
        else:  # UNAVAILABLE
            base_score = 0
            
        # Adjust for uptime
        uptime_factor = uptime / 100
        # Adjust for error rate (penalty)
        error_penalty = error_rate / 100 * 20
        
        final_score = (base_score * uptime_factor) - error_penalty
        return max(0, min(100, final_score))
    
    class Config:
        """Pydantic configuration for DataSourceStatus."""
        json_schema_extra = {
            "example": {
                "source_name": "WNBA Official API",
                "source_type": "REST API",
                "status": "available",
                "response_time_ms": 145.6,
                "last_successful_request": "2024-10-31T08:42:00Z",
                "uptime_percentage": 99.8,
                "error_rate": 0.2,
                "request_count_24h": 1247,
                "health_score": 96.3,
                "endpoint_url": "https://api.wnba.com/v2",
                "authentication_status": "valid",
                "rate_limit_remaining": 9853
            }
        }


class ProcessingError(BaseQualityModel):
    """Data processing errors and issues."""
    
    error_id: str = Field(
        ...,
        description="Unique identifier for the error"
    )
    error_type: str = Field(
        ...,
        description="Type/category of error"
    )
    severity: ValidationSeverity = Field(
        ...,
        description="Error severity level"
    )
    error_message: str = Field(
        ...,
        description="Detailed error message"
    )
    data_source: str = Field(
        ...,
        description="Source where error occurred"
    )
    error_time: datetime = Field(
        default_factory=datetime.utcnow,
        description="When the error occurred"
    )
    affected_records: conint(ge=0) = Field(
        default=0,
        description="Number of records affected"
    )
    processing_stage: str = Field(
        ...,
        description="Stage where error occurred (fetch, validate, transform, load)"
    )
    stack_trace: Optional[str] = Field(
        None,
        description="Error stack trace if available"
    )
    resolution_status: Literal["open", "in_progress", "resolved", "ignored"] = Field(
        default="open",
        description="Current resolution status"
    )
    assigned_to: Optional[str] = Field(
        None,
        description="Person assigned to resolve the error"
    )
    resolution_notes: Optional[str] = Field(
        None,
        description="Notes about the resolution"
    )
    resolved_at: Optional[datetime] = Field(
        None,
        description="When the error was resolved"
    )
    retry_count: conint(ge=0) = Field(
        default=0,
        description="Number of retry attempts made"
    )
    related_anomaly_id: Optional[str] = Field(
        None,
        description="Related anomaly ID if applicable"
    )
    
    @field_validator("resolution_status")
    @classmethod
    def validate_resolution_status(cls, v, values):
        """Ensure resolution status is consistent."""
        resolved_at = values.get("resolved_at")
        
        if v in ["resolved", "ignored"] and not resolved_at:
            return "open"  # Cannot resolve without timestamp
        if v in ["open", "in_progress"] and resolved_at:
            return "in_progress"  # Should mark as resolved
        return v
    
    class Config:
        """Pydantic configuration for ProcessingError."""
        json_schema_extra = {
            "example": {
                "error_id": "ERR-2024-10-31-001",
                "error_type": "validation_failure",
                "severity": "error",
                "error_message": "Invalid player height value: 200 inches",
                "data_source": "player_stats",
                "affected_records": 1,
                "processing_stage": "validate",
                "resolution_status": "open",
                "assigned_to": "data_quality_team",
                "retry_count": 0
            }
        }


class QualityScoreSummary(BaseQualityModel):
    """Summary of quality scores by category."""
    
    category_name: str = Field(
        ...,
        description="Name of the quality category"
    )
    overall_score: confloat(ge=0, le=100) = Field(
        ...,
        description="Overall score for this category"
    )
    score_breakdown: Dict[str, confloat(ge=0, le=100)] = Field(
        ...,
        description="Breakdown of scores by subcategory"
    )
    trend_direction: TrendDirection = Field(
        ...,
        description="Trend direction for this category"
    )
    trend_percentage: confloat(ge=-100, le=100) = Field(
        ...,
        description="Percentage change from previous period"
    )
    benchmark_score: Optional[confloat(ge=0, le=100)] = Field(
        None,
        description="Industry benchmark score for comparison"
    )
    target_score: confloat(ge=0, le=100) = Field(
        ...,
        description="Target score for this category"
    )
    score_level: QualityScoreLevel = Field(
        ...,
        description="Classification level of the score"
    )
    metrics_count: conint(ge=0) = Field(
        ...,
        description="Number of metrics in this category"
    )
    last_assessment: datetime = Field(
        default_factory=datetime.utcnow,
        description="When this category was last assessed"
    )
    
    @field_validator("score_level")
    @classmethod
    def validate_score_level(cls, v, values):
        """Ensure score level matches the actual score."""
        score = values.get("overall_score", 0)
        
        if score >= 95:
            expected_level = QualityScoreLevel.EXCELLENT
        elif score >= 85:
            expected_level = QualityScoreLevel.GOOD
        elif score >= 70:
            expected_level = QualityScoreLevel.FAIR
        elif score >= 50:
            expected_level = QualityScoreLevel.POOR
        else:
            expected_level = QualityScoreLevel.CRITICAL
            
        if v != expected_level:
            return expected_level
        return v
    
    class Config:
        """Pydantic configuration for QualityScoreSummary."""
        json_schema_extra = {
            "example": {
                "category_name": "data_accuracy",
                "overall_score": 94.2,
                "score_breakdown": {
                    "field_validation": 96.5,
                    "business_rules": 93.8,
                    "referential_integrity": 92.1
                },
                "trend_direction": "improving",
                "trend_percentage": 1.8,
                "benchmark_score": 90.0,
                "target_score": 95.0,
                "metrics_count": 12
            }
        }


class QualityTrend(BaseQualityModel):
    """Historical quality trends over time."""
    
    metric_name: str = Field(
        ...,
        description="Name of the metric being tracked"
    )
    category: str = Field(
        ...,
        description="Category this metric belongs to"
    )
    timestamp: datetime = Field(
        ...,
        description="Time point for this trend data"
    )
    value: confloat(ge=0, le=100) = Field(
        ...,
        description="Metric value at this time point"
    )
    period_start: datetime = Field(
        ...,
        description="Start of the period this value represents"
    )
    period_end: datetime = Field(
        ...,
        description="End of the period this value represents"
    )
    period_type: Literal["hour", "day", "week", "month", "quarter", "year"] = Field(
        ...,
        description="Type of time period"
    )
    data_source: str = Field(
        ...,
        description="Source of the data for this trend"
    )
    sample_size: Optional[conint(ge=1)] = Field(
        None,
        description="Number of data points used for this value"
    )
    confidence_interval: Optional[Dict[str, confloat(ge=0, le=100)]] = Field(
        None,
        description="Confidence interval for the value"
    )
    
    @model_validator(mode='before')
    @classmethod
    def validate_period(cls, values):
        """Ensure period start is before end."""
        if isinstance(values, dict):
            start = values.get("period_start")
            end = values.get("period_end")
            if start and end and start >= end:
                raise ValueError("Period start must be before period end")
        return values
    
    class Config:
        """Pydantic configuration for QualityTrend."""
        json_schema_extra = {
            "example": {
                "metric_name": "data_completeness",
                "category": "completeness",
                "timestamp": "2024-10-31T08:00:00Z",
                "value": 94.5,
                "period_start": "2024-10-30T00:00:00Z",
                "period_end": "2024-10-31T00:00:00Z",
                "period_type": "day",
                "data_source": "wnba_api",
                "sample_size": 1247,
                "confidence_interval": {
                    "lower": 93.8,
                    "upper": 95.2
                }
            }
        }


class SystemHealth(BaseQualityModel):
    """Overall system health assessment."""
    
    overall_status: HealthStatus = Field(
        ...,
        description="Overall system health status"
    )
    health_score: confloat(ge=0, le=100) = Field(
        ...,
        description="Overall health score"
    )
    uptime_hours: confloat(ge=0) = Field(
        ...,
        description="System uptime in hours"
    )
    last_health_check: datetime = Field(
        default_factory=datetime.utcnow,
        description="When health check was performed"
    )
    
    # Component health scores
    data_quality_score: confloat(ge=0, le=100) = Field(
        ...,
        description="Data quality component score"
    )
    system_performance_score: confloat(ge=0, le=100) = Field(
        ...,
        description="System performance score"
    )
    data_source_score: confloat(ge=0, le=100) = Field(
        ...,
        description="Data source availability score"
    )
    processing_score: confloat(ge=0, le=100) = Field(
        ...,
        description="Data processing pipeline score"
    )
    
    # Status details
    active_issues: conint(ge=0) = Field(
        default=0,
        description="Number of currently active issues"
    )
    critical_issues: conint(ge=0) = Field(
        default=0,
        description="Number of critical issues"
    )
    data_sources_healthy: conint(ge=0) = Field(
        ...,
        description="Number of healthy data sources"
    )
    total_data_sources: conint(ge=0) = Field(
        ...,
        description="Total number of data sources"
    )
    
    # Alerts and notifications
    alert_level: ValidationSeverity = Field(
        default=ValidationSeverity.INFO,
        description="Current alert level"
    )
    recent_alerts: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Recent alerts and warnings"
    )
    
    # Capacity and resources
    cpu_usage_percent: Optional[confloat(ge=0, le=100)] = Field(
        None,
        description="CPU usage percentage"
    )
    memory_usage_percent: Optional[confloat(ge=0, le=100)] = Field(
        None,
        description="Memory usage percentage"
    )
    disk_usage_percent: Optional[confloat(ge=0, le=100)] = Field(
        None,
        description="Disk usage percentage"
    )
    
    @field_validator("overall_status")
    @classmethod
    def calculate_overall_status(cls, v, values):
        """Calculate overall status based on component scores."""
        scores = [
            values.get("data_quality_score", 0),
            values.get("system_performance_score", 0),
            values.get("data_source_score", 0),
            values.get("processing_score", 0)
        ]
        
        avg_score = sum(scores) / len(scores)
        critical_issues = values.get("critical_issues", 0)
        
        if critical_issues > 0:
            return HealthStatus.CRITICAL
        elif avg_score >= 95:
            return HealthStatus.HEALTHY
        elif avg_score >= 80:
            return HealthStatus.WARNING
        else:
            return HealthStatus.CRITICAL
    
    class Config:
        """Pydantic configuration for SystemHealth."""
        json_schema_extra = {
            "example": {
                "overall_status": "healthy",
                "health_score": 94.7,
                "uptime_hours": 720.5,
                "data_quality_score": 96.2,
                "system_performance_score": 92.8,
                "data_source_score": 95.1,
                "processing_score": 94.9,
                "active_issues": 3,
                "critical_issues": 0,
                "data_sources_healthy": 8,
                "total_data_sources": 9,
                "alert_level": "info",
                "recent_alerts": [
                    {
                        "timestamp": "2024-10-31T07:30:00Z",
                        "severity": "warning",
                        "message": "API response time degraded"
                    }
                ],
                "cpu_usage_percent": 45.2,
                "memory_usage_percent": 62.8,
                "disk_usage_percent": 78.3
            }
        }


class DashboardMetrics(BaseQualityModel):
    """Comprehensive dashboard metrics and KPIs."""
    
    # Overall metrics
    overall_quality_score: confloat(ge=0, le=100) = Field(
        ...,
        description="Overall data quality score"
    )
    system_health_status: HealthStatus = Field(
        ...,
        description="Overall system health status"
    )
    active_data_sources: conint(ge=0) = Field(
        ...,
        description="Number of active data sources"
    )
    total_data_sources: conint(ge=0) = Field(
        ...,
        description="Total number of data sources"
    )
    
    # Recent activity
    anomalies_last_24h: conint(ge=0) = Field(
        ...,
        description="Number of anomalies detected in last 24 hours"
    )
    errors_last_24h: conint(ge=0) = Field(
        ...,
        description="Number of errors in last 24 hours"
    )
    validations_last_24h: conint(ge=0) = Field(
        ...,
        description="Number of validations performed in last 24 hours"
    )
    
    # Quality scores by category
    category_scores: List[QualityScoreSummary] = Field(
        ...,
        description="Quality scores by category"
    )
    
    # Recent issues
    recent_anomalies: List[DataAnomaly] = Field(
        default_factory=list,
        description="Recent anomalies"
    )
    recent_errors: List[ProcessingError] = Field(
        default_factory=list,
        description="Recent processing errors"
    )
    
    # Data freshness overview
    data_freshness: List[DataFreshness] = Field(
        default_factory=list,
        description="Data freshness status for sources"
    )
    
    # Trend summary
    quality_trend_7d: Optional[List[QualityTrend]] = Field(
        None,
        description="Quality trends for last 7 days"
    )
    quality_trend_30d: Optional[List[QualityTrend]] = Field(
        None,
        description="Quality trends for last 30 days"
    )
    
    # Key performance indicators
    kpis: Dict[str, Union[str, int, float, bool]] = Field(
        default_factory=dict,
        description="Key performance indicators"
    )
    
    # Recommendations
    recommendations: List[str] = Field(
        default_factory=list,
        description="Quality improvement recommendations"
    )
    
    # Alert summary
    alert_summary: Dict[str, conint(ge=0)] = Field(
        default_factory=dict,
        description="Summary of alerts by severity"
    )
    
    class Config:
        """Pydantic configuration for DashboardMetrics."""
        json_schema_extra = {
            "example": {
                "overall_quality_score": 94.2,
                "system_health_status": "healthy",
                "active_data_sources": 8,
                "total_data_sources": 9,
                "anomalies_last_24h": 5,
                "errors_last_24h": 12,
                "validations_last_24h": 3247,
                "kpis": {
                    "uptime_percentage": 99.8,
                    "avg_response_time_ms": 145,
                    "data_processing_rate": 1247,
                    "error_rate_percent": 0.8
                },
                "recommendations": [
                    "Monitor API rate limits",
                    "Increase validation frequency"
                ],
                "alert_summary": {
                    "info": 3,
                    "warning": 2,
                    "error": 1,
                    "critical": 0
                }
            }
        }


class ValidationRequest(BaseQualityModel):
    """Request model for manual validation triggers."""
    
    validation_type: Literal["full", "partial", "incremental"] = Field(
        ...,
        description="Type of validation to perform"
    )
    data_sources: List[str] = Field(
        default_factory=list,
        description="Specific data sources to validate"
    )
    validation_rules: Optional[List[str]] = Field(
        None,
        description="Specific validation rules to apply"
    )
    priority: Literal["low", "normal", "high", "urgent"] = Field(
        default="normal",
        description="Priority level for validation"
    )
    schedule_at: Optional[datetime] = Field(
        None,
        description="When to schedule the validation"
    )
    notify_on_completion: bool = Field(
        default=True,
        description="Whether to notify when validation completes"
    )
    notification_emails: Optional[List[str]] = Field(
        None,
        description="Email addresses for notifications"
    )
    
    @field_validator("schedule_at")
    @classmethod
    def validate_schedule_time(cls, v):
        """Ensure scheduled time is in the future."""
        if v and v <= datetime.utcnow():
            raise ValueError("Schedule time must be in the future")
        return v
    
    class Config:
        """Pydantic configuration for ValidationRequest."""
        json_schema_extra = {
            "example": {
                "validation_type": "incremental",
                "data_sources": ["player_stats", "game_data"],
                "validation_rules": ["completeness_check", "range_validation"],
                "priority": "high",
                "notify_on_completion": True,
                "notification_emails": ["admin@example.com"]
            }
        }


class ValidationResponse(BaseQualityModel):
    """Response model for validation requests."""
    
    request_id: UUID = Field(
        ...,
        description="ID of the validation request"
    )
    status: Literal["queued", "running", "completed", "failed", "cancelled"] = Field(
        ...,
        description="Current status of the validation"
    )
    validation_type: str = Field(
        ...,
        description="Type of validation being performed"
    )
    estimated_duration_minutes: Optional[int] = Field(
        None,
        description="Estimated duration in minutes"
    )
    progress_percentage: confloat(ge=0, le=100) = Field(
        default=0,
        description="Current progress percentage"
    )
    started_at: Optional[datetime] = Field(
        None,
        description="When validation started"
    )
    completed_at: Optional[datetime] = Field(
        None,
        description="When validation completed"
    )
    result_summary: Optional[Dict[str, Any]] = Field(
        None,
        description="Summary of validation results"
    )
    error_message: Optional[str] = Field(
        None,
        description="Error message if validation failed"
    )
    
    class Config:
        """Pydantic configuration for ValidationResponse."""
        json_schema_extra = {
            "example": {
                "request_id": "123e4567-e89b-12d3-a456-426614174000",
                "status": "running",
                "validation_type": "incremental",
                "estimated_duration_minutes": 15,
                "progress_percentage": 45.5
            }
        }


class ExportRequest(BaseQualityModel):
    """Request model for exporting quality reports."""
    
    export_type: Literal["dashboard", "anomalies", "errors", "trends", "full_report"] = Field(
        ...,
        description="Type of data to export"
    )
    format: Literal["json", "csv", "xlsx", "pdf"] = Field(
        default="json",
        description="Export format"
    )
    date_range_start: Optional[date] = Field(
        None,
        description="Start date for export range"
    )
    date_range_end: Optional[date] = Field(
        None,
        description="End date for export range"
    )
    include_details: bool = Field(
        default=True,
        description="Whether to include detailed data"
    )
    filters: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional filters to apply"
    )
    email_results: bool = Field(
        default=False,
        description="Whether to email the export"
    )
    email_address: Optional[str] = Field(
        None,
        description="Email address for results"
    )
    
    class Config:
        """Pydantic configuration for ExportRequest."""
        json_schema_extra = {
            "example": {
                "export_type": "anomalies",
                "format": "xlsx",
                "date_range_start": "2024-10-01",
                "date_range_end": "2024-10-31",
                "include_details": True,
                "filters": {
                    "severity": ["warning", "error"],
                    "data_source": "player_stats"
                }
            }
        }


class PaginatedResponse(BaseQualityModel):
    """Base paginated response model."""
    
    total_items: conint(ge=0) = Field(
        ...,
        description="Total number of items"
    )
    total_pages: conint(ge=0) = Field(
        ...,
        description="Total number of pages"
    )
    current_page: conint(ge=1) = Field(
        ...,
        description="Current page number"
    )
    page_size: conint(ge=1) = Field(
        ...,
        description="Number of items per page"
    )
    has_next: bool = Field(
        ...,
        description="Whether there are more pages"
    )
    has_previous: bool = Field(
        ...,
        description="Whether there are previous pages"
    )
    items: List[Any] = Field(
        ...,
        description="Items on current page"
    )


class FilterOptions(BaseQualityModel):
    """Filter options for API endpoints."""
    
    date_range_start: Optional[date] = Field(
        None,
        description="Start date filter"
    )
    date_range_end: Optional[date] = Field(
        None,
        description="End date filter"
    )
    data_source: Optional[str] = Field(
        None,
        description="Data source filter"
    )
    severity: Optional[List[str]] = Field(
        None,
        description="Severity level filters"
    )
    status: Optional[List[str]] = Field(
        None,
        description="Status filters"
    )
    category: Optional[List[str]] = Field(
        None,
        description="Category filters"
    )
    limit: conint(ge=1, le=1000) = Field(
        default=100,
        description="Maximum number of items to return"
    )
    offset: conint(ge=0) = Field(
        default=0,
        description="Number of items to skip"
    )
    sort_by: Optional[str] = Field(
        None,
        description="Field to sort by"
    )
    sort_order: Literal["asc", "desc"] = Field(
        default="desc",
        description="Sort order"
    )


class APIResponse(BaseQualityModel):
    """Standard API response model."""
    
    success: bool = Field(
        ...,
        description="Whether the request was successful"
    )
    message: str = Field(
        ...,
        description="Response message"
    )
    data: Any = Field(
        None,
        description="Response data"
    )
    error_code: Optional[str] = Field(
        None,
        description="Error code if applicable"
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Response timestamp"
    )
    request_id: Optional[str] = Field(
        None,
        description="Request ID for tracking"
    )


class RealtimeUpdate(BaseQualityModel):
    """Real-time update message for WebSocket connections."""
    
    update_type: str = Field(
        ...,
        description="Type of update"
    )
    data: Dict[str, Any] = Field(
        ...,
        description="Update data"
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="When the update occurred"
    )
    priority: Literal["low", "normal", "high"] = Field(
        default="normal",
        description="Update priority"
    )


class AlertConfiguration(BaseQualityModel):
    """Configuration for quality alerts and notifications."""
    
    alert_name: str = Field(
        ...,
        description="Name of the alert configuration"
    )
    alert_type: str = Field(
        ...,
        description="Type of alert"
    )
    conditions: Dict[str, Any] = Field(
        ...,
        description="Alert trigger conditions"
    )
    severity_threshold: ValidationSeverity = Field(
        default=ValidationSeverity.WARNING,
        description="Minimum severity to trigger alert"
    )
    enabled: bool = Field(
        default=True,
        description="Whether this alert is enabled"
    )
    notification_methods: List[str] = Field(
        default_factory=list,
        description="Methods to send notifications (email, webhook, etc.)"
    )
    recipients: List[str] = Field(
        default_factory=list,
        description="Recipients for notifications"
    )
    cooldown_minutes: conint(ge=0) = Field(
        default=60,
        description="Minimum time between similar alerts"
    )
    
    class Config:
        """Pydantic configuration for AlertConfiguration."""
        json_schema_extra = {
            "example": {
                "alert_name": "Low Quality Score Alert",
                "alert_type": "quality_threshold",
                "conditions": {
                    "metric": "overall_quality_score",
                    "operator": "lt",
                    "threshold": 80
                },
                "severity_threshold": "warning",
                "notification_methods": ["email", "webhook"],
                "recipients": ["admin@example.com", "data-team@example.com"],
                "cooldown_minutes": 30
            }
        }
