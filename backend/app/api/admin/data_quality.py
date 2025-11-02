"""
Data Quality Monitoring API Endpoints

This module provides comprehensive REST API endpoints for data quality monitoring,
dashboard metrics, validation management, and system health monitoring.

Features:
- FastAPI router with automatic OpenAPI documentation
- Authentication and authorization with role-based access control
- Rate limiting for API endpoints
- Response caching for performance
- Request/response validation with Pydantic models
- Comprehensive error handling
- Filtering and pagination support
- Real-time updates via WebSocket
- Export functionality for reports
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta, date
from typing import List, Optional, Dict, Any, Union
from uuid import UUID, uuid4
import io
import csv
import xlsxwriter
from pathlib import Path

# Core dependencies
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    Query,
    Path as FastAPIPath,
    BackgroundTasks,
    Request,
    Response,
    UploadFile,
    File
)
from fastapi.responses import JSONResponse, StreamingResponse, FileResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, ValidationError
from cachetools import TTLCache
import time
import secrets

# Import data quality models
from ...models.data_quality import (
    DashboardMetrics,
    SystemHealth,
    DataFreshness,
    DataAnomaly,
    DataSourceStatus as DataSourceStatusModel,
    ProcessingError,
    QualityScoreSummary,
    QualityTrend,
    ValidationRequest,
    ValidationResponse,
    ExportRequest,
    PaginatedResponse,
    FilterOptions,
    APIResponse,
    RealtimeUpdate,
    AlertConfiguration,
    HealthStatus,
    DataSourceStatus,
    ValidationSeverity,
    TrendDirection,
    QualityScoreLevel
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize router
router = APIRouter(
    prefix="/api/admin/data-quality",
    tags=["Data Quality"],
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Forbidden"},
        429: {"description": "Rate limit exceeded"},
        500: {"description": "Internal server error"}
    }
)

# Security
security = HTTPBearer(auto_error=False)

# Rate limiting storage (in production, use Redis)
rate_limit_store: Dict[str, Dict[str, Any]] = {}

# Response cache with TTL (in production, use Redis or Memcached)
response_cache = TTLCache(maxsize=1000, ttl=300)  # 5 minutes

# Mock data store (in production, use actual database)
MOCK_DB = {
    "dashboards": {},
    "anomalies": [],
    "errors": [],
    "data_sources": [],
    "trends": [],
    "validations": {},
    "alerts": []
}


# ============================================================================
# AUTHENTICATION AND AUTHORIZATION
# ============================================================================

async def verify_auth(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Dict[str, Any]:
    """
    Verify authentication and return user information.
    
    In production, this would validate JWT tokens, API keys, or other
    authentication mechanisms and check against a user database.
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Mock authentication - in production, validate JWT/API key
    if credentials.credentials == "mock-admin-token":
        return {
            "user_id": "admin-001",
            "username": "admin",
            "roles": ["admin", "data_quality_monitor"],
            "permissions": ["read", "write", "admin"],
            "authenticated": True
        }
    
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def verify_admin_access(user: Dict[str, Any]) -> Dict[str, Any]:
    """
    Verify that user has admin access permissions.
    """
    if "admin" not in user.get("roles", []) and "data_quality_monitor" not in user.get("roles", []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions. Admin or data quality monitor role required."
        )
    
    return user


# ============================================================================
# RATE LIMITING
# ============================================================================

async def check_rate_limit(
    request: Request,
    user: Dict[str, Any],
    endpoint: str
) -> None:
    """
    Check if the request is within rate limits.
    
    In production, use Redis for distributed rate limiting.
    """
    user_id = user["user_id"]
    client_ip = request.client.host if request.client else "unknown"
    key = f"{user_id}:{endpoint}:{client_ip}"
    current_time = time.time()
    
    # Rate limits per endpoint
    limits = {
        "dashboard": {"requests": 100, "window": 3600},  # 100 requests per hour
        "health": {"requests": 1000, "window": 3600},    # 1000 requests per hour
        "freshness": {"requests": 500, "window": 3600},  # 500 requests per hour
        "anomalies": {"requests": 300, "window": 3600},  # 300 requests per hour
        "sources": {"requests": 200, "window": 3600},    # 200 requests per hour
        "errors": {"requests": 300, "window": 3600},     # 300 requests per hour
        "scores": {"requests": 200, "window": 3600},     # 200 requests per hour
        "validate": {"requests": 50, "window": 3600},    # 50 requests per hour
        "history": {"requests": 100, "window": 3600},    # 100 requests per hour
        "export": {"requests": 20, "window": 3600}       # 20 requests per hour
    }
    
    endpoint_limit = limits.get(endpoint, {"requests": 100, "window": 3600})
    
    if key not in rate_limit_store:
        rate_limit_store[key] = {"requests": [], "window_start": current_time}
    
    user_requests = rate_limit_store[key]["requests"]
    window_start = rate_limit_store[key]["window_start"]
    
    # Clean old requests outside the window
    cutoff_time = current_time - endpoint_limit["window"]
    user_requests[:] = [req_time for req_time in user_requests if req_time > cutoff_time]
    
    # Check if limit exceeded
    if len(user_requests) >= endpoint_limit["requests"]:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Maximum {endpoint_limit['requests']} requests per {endpoint_limit['window']//3600} hour(s).",
            headers={
                "X-RateLimit-Limit": str(endpoint_limit["requests"]),
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": str(int(window_start + endpoint_limit["window"]))
            }
        )
    
    # Add current request
    user_requests.append(current_time)
    
    # Update window start if needed
    if current_time - window_start > endpoint_limit["window"]:
        rate_limit_store[key]["window_start"] = current_time


def get_cache_key(endpoint: str, params: Dict[str, Any]) -> str:
    """
    Generate cache key based on endpoint and parameters.
    """
    param_str = json.dumps(params, sort_keys=True, default=str)
    return f"{endpoint}:{hash(param_str)}"


async def get_cached_response(
    cache_key: str,
    cache_ttl: int = 300
) -> Optional[Dict[str, Any]]:
    """
    Get response from cache.
    """
    if cache_key in response_cache:
        cached_data, cached_time = response_cache[cache_key]
        if time.time() - cached_time < cache_ttl:
            logger.info(f"Cache hit for key: {cache_key}")
            return cached_data
        else:
            # Remove expired cache
            del response_cache[cache_key]
    return None


async def set_cached_response(
    cache_key: str,
    data: Dict[str, Any]
) -> None:
    """
    Set response in cache.
    """
    response_cache[cache_key] = (data, time.time())
    logger.info(f"Cached response for key: {cache_key}")


# ============================================================================
# MOCK DATA GENERATORS (Replace with actual database calls)
# ============================================================================

async def generate_mock_dashboard_data() -> DashboardMetrics:
    """Generate mock dashboard metrics."""
    return DashboardMetrics(
        overall_quality_score=94.2,
        system_health_status=HealthStatus.HEALTHY,
        active_data_sources=8,
        total_data_sources=9,
        anomalies_last_24h=5,
        errors_last_24h=12,
        validations_last_24h=3247,
        category_scores=[
            QualityScoreSummary(
                category_name="data_accuracy",
                overall_score=96.5,
                score_breakdown={
                    "field_validation": 97.2,
                    "business_rules": 95.8,
                    "referential_integrity": 96.5
                },
                trend_direction=TrendDirection.IMPROVING,
                trend_percentage=1.8,
                target_score=95.0,
                metrics_count=12
            ),
            QualityScoreSummary(
                category_name="data_completeness",
                overall_score=93.8,
                score_breakdown={
                    "required_fields": 95.1,
                    "optional_fields": 92.5,
                    "derived_fields": 93.8
                },
                trend_direction=TrendDirection.STABLE,
                trend_percentage=0.2,
                target_score=95.0,
                metrics_count=8
            )
        ],
        kpis={
            "uptime_percentage": 99.8,
            "avg_response_time_ms": 145,
            "data_processing_rate": 1247,
            "error_rate_percent": 0.8
        },
        recommendations=[
            "Monitor API rate limits during peak hours",
            "Increase validation frequency for critical data sources",
            "Consider implementing predictive anomaly detection"
        ],
        alert_summary={
            "info": 3,
            "warning": 2,
            "error": 1,
            "critical": 0
        }
    )


async def generate_mock_system_health() -> SystemHealth:
    """Generate mock system health data."""
    return SystemHealth(
        overall_status=HealthStatus.HEALTHY,
        health_score=94.7,
        uptime_hours=720.5,
        data_quality_score=96.2,
        system_performance_score=92.8,
        data_source_score=95.1,
        processing_score=94.9,
        active_issues=3,
        critical_issues=0,
        data_sources_healthy=8,
        total_data_sources=9,
        alert_level=ValidationSeverity.INFO,
        recent_alerts=[
            {
                "timestamp": "2024-10-31T07:30:00Z",
                "severity": "warning",
                "message": "API response time degraded for source: wnba_api"
            },
            {
                "timestamp": "2024-10-31T06:15:00Z",
                "severity": "info",
                "message": "Scheduled validation completed successfully"
            }
        ],
        cpu_usage_percent=45.2,
        memory_usage_percent=62.8,
        disk_usage_percent=78.3
    )


async def generate_mock_data_freshness() -> List[DataFreshness]:
    """Generate mock data freshness data."""
    sources = [
        {
            "name": "wnba_api",
            "frequency": "hourly",
            "max_delay": 30,
            "last_update": datetime.utcnow() - timedelta(minutes=12)
        },
        {
            "name": "player_stats",
            "frequency": "daily",
            "max_delay": 60,
            "last_update": datetime.utcnow() - timedelta(hours=2)
        },
        {
            "name": "game_data",
            "frequency": "realtime",
            "max_delay": 5,
            "last_update": datetime.utcnow() - timedelta(minutes=2)
        }
    ]
    
    freshness_list = []
    for source in sources:
        delay_minutes = int((datetime.utcnow() - source["last_update"]).total_seconds() / 60)
        score = max(0, 100 - (delay_minutes / source["max_delay"]) * 100)
        
        freshness_list.append(DataFreshness(
            data_source=source["name"],
            last_update_time=source["last_update"],
            expected_update_frequency=source["frequency"],
            freshness_score=score,
            time_since_update_minutes=delay_minutes,
            expected_max_delay_minutes=source["max_delay"],
            next_expected_update=source["last_update"] + (
                timedelta(minutes=source["max_delay"]) if source["frequency"] == "hourly" else
                timedelta(hours=1) if source["frequency"] == "daily" else
                timedelta(minutes=1)
            ),
            update_percentage=min(100, ((source["max_delay"] - delay_minutes) / source["max_delay"]) * 100)
        ))
    
    return freshness_list


async def generate_mock_anomalies() -> List[DataAnomaly]:
    """Generate mock anomaly data."""
    return [
        DataAnomaly(
            anomaly_id="ANOM-2024-10-31-001",
            anomaly_type="outlier_detection",
            severity=ValidationSeverity.WARNING,
            data_source="player_stats",
            affected_records=15,
            description="Unusual spike in scoring averages detected for 15 players",
            details={
                "statistic": "points_per_game",
                "expected_range": "15-25",
                "observed_range": "35-45",
                "statistical_significance": 0.95,
                "affected_teams": ["LVA", "NYL", "LAS"]
            },
            recommended_action="Review data collection methodology for affected players",
            trend=TrendDirection.DECLINING
        ),
        DataAnomaly(
            anomaly_id="ANOM-2024-10-31-002",
            anomaly_type="data_gap",
            severity=ValidationSeverity.ERROR,
            data_source="game_data",
            affected_records=3,
            description="Missing play-by-play data for 3 games",
            details={
                "missing_games": [12025730, 12025731, 12025732],
                "expected_records": 150,
                "actual_records": 0,
                "date_range": "2024-10-28 to 2024-10-30"
            },
            recommended_action="Investigate data ingestion pipeline for specific date range",
            is_resolved=True,
            resolved_at=datetime.utcnow() - timedelta(hours=1),
            trend=TrendDirection.IMPROVING
        )
    ]


async def generate_mock_data_sources() -> List[DataSourceStatusModel]:
    """Generate mock data source status data."""
    return [
        DataSourceStatusModel(
            source_name="WNBA Official API",
            source_type="REST API",
            status=DataSourceStatus.AVAILABLE,
            response_time_ms=145.6,
            last_successful_request=datetime.utcnow() - timedelta(minutes=2),
            uptime_percentage=99.8,
            error_rate=0.2,
            request_count_24h=1247,
            health_score=96.3,
            endpoint_url="https://api.wnba.com/v2",
            authentication_status="valid",
            rate_limit_remaining=9853
        ),
        DataSourceStatusModel(
            source_name="Basketball Reference",
            source_type="Web Scraping",
            status=DataSourceStatus.DEGRADED,
            response_time_ms=892.3,
            last_successful_request=datetime.utcnow() - timedelta(minutes=15),
            uptime_percentage=95.2,
            error_rate=2.1,
            request_count_24h=567,
            health_score=78.9,
            endpoint_url="https://www.basketball-reference.com",
            authentication_status="not_required",
            rate_limit_remaining=0
        ),
        DataSourceStatusModel(
            source_name="ESPN Data Feed",
            source_type="SFTP",
            status=DataSourceStatus.AVAILABLE,
            response_time_ms=234.7,
            last_successful_request=datetime.utcnow() - timedelta(minutes=5),
            uptime_percentage=99.9,
            error_rate=0.1,
            request_count_24h=89,
            health_score=97.8,
            endpoint_url="sftp://data.espn.com",
            authentication_status="valid"
        )
    ]


async def generate_mock_errors() -> List[ProcessingError]:
    """Generate mock processing error data."""
    return [
        ProcessingError(
            error_id="ERR-2024-10-31-001",
            error_type="validation_failure",
            severity=ValidationSeverity.ERROR,
            error_message="Invalid player height value: 200 inches (exceeds maximum realistic height)",
            data_source="player_stats",
            affected_records=1,
            processing_stage="validate",
            resolution_status="open",
            assigned_to="data_quality_team",
            retry_count=2,
            related_anomaly_id="ANOM-2024-10-31-001"
        ),
        ProcessingError(
            error_id="ERR-2024-10-31-002",
            error_type="connection_timeout",
            severity=ValidationSeverity.WARNING,
            error_message="Connection timeout when fetching game data",
            data_source="wnba_api",
            affected_records=0,
            processing_stage="fetch",
            resolution_status="resolved",
            resolved_at=datetime.utcnow() - timedelta(minutes=30),
            retry_count=3
        ),
        ProcessingError(
            error_id="ERR-2024-10-31-003",
            error_type="schema_mismatch",
            severity=ValidationSeverity.CRITICAL,
            error_message="Data schema mismatch detected: field 'shooting_percentage' not found",
            data_source="stats_api_v3",
            affected_records=0,
            processing_stage="transform",
            resolution_status="in_progress",
            assigned_to="api_integration_team",
            retry_count=0
        )
    ]


async def generate_mock_quality_scores() -> List[QualityScoreSummary]:
    """Generate mock quality score data."""
    return [
        QualityScoreSummary(
            category_name="data_accuracy",
            overall_score=96.5,
            score_breakdown={
                "field_validation": 97.2,
                "business_rules": 95.8,
                "referential_integrity": 96.5,
                "data_type_validation": 96.8,
                "range_validation": 95.1
            },
            trend_direction=TrendDirection.IMPROVING,
            trend_percentage=1.8,
            benchmark_score=90.0,
            target_score=95.0,
            metrics_count=12
        ),
        QualityScoreSummary(
            category_name="data_completeness",
            overall_score=93.8,
            score_breakdown={
                "required_fields": 95.1,
                "optional_fields": 92.5,
                "derived_fields": 93.8,
                "mandatory_nulls": 94.2
            },
            trend_direction=TrendDirection.STABLE,
            trend_percentage=0.2,
            benchmark_score=88.0,
            target_score=95.0,
            metrics_count=8
        ),
        QualityScoreSummary(
            category_name="data_consistency",
            overall_score=94.1,
            score_breakdown={
                "format_consistency": 93.5,
                "value_consistency": 94.8,
                "temporal_consistency": 93.2,
                "cross_field_consistency": 95.1
            },
            trend_direction=TrendDirection.IMPROVING,
            trend_percentage=0.8,
            benchmark_score=89.0,
            target_score=96.0,
            metrics_count=10
        ),
        QualityScoreSummary(
            category_name="data_timeliness",
            overall_score=91.7,
            score_breakdown={
                "update_frequency": 89.2,
                "data_freshness": 93.8,
                "processing_latency": 92.1
            },
            trend_direction=TrendDirection.DECLINING,
            trend_percentage=-1.2,
            benchmark_score=85.0,
            target_score=95.0,
            metrics_count=6
        )
    ]


async def generate_mock_trends(days: int = 30) -> List[QualityTrend]:
    """Generate mock trend data."""
    trends = []
    base_date = datetime.utcnow().date()
    
    metrics = [
        ("data_accuracy", "accuracy"),
        ("data_completeness", "completeness"),
        ("data_consistency", "consistency"),
        ("data_timeliness", "timeliness")
    ]
    
    for metric_name, category in metrics:
        for i in range(days):
            trend_date = base_date - timedelta(days=i)
            period_start = datetime.combine(trend_date, datetime.min.time())
            period_end = datetime.combine(trend_date, datetime.max.time())
            
            # Generate realistic trend with some noise
            base_value = 95 if category == "accuracy" else 94 if category == "completeness" else 93
            variation = (i % 7) * 0.5 - 1.75  # Weekly pattern
            noise = (i * 17 % 10) * 0.1 - 0.5  # Random noise
            
            value = max(85, min(100, base_value + variation + noise))
            
            trends.append(QualityTrend(
                metric_name=metric_name,
                category=category,
                timestamp=datetime.combine(trend_date, datetime.max.time()),
                value=value,
                period_start=period_start,
                period_end=period_end,
                period_type="day",
                data_source="aggregated",
                sample_size=100 + (i % 50),
                confidence_interval={
                    "lower": value - 1.5,
                    "upper": value + 1.5
                }
            ))
    
    return sorted(trends, key=lambda x: (x.metric_name, x.timestamp))


# ============================================================================
# API ENDPOINTS
# ============================================================================

@router.get(
    "/dashboard",
    response_model=APIResponse,
    summary="Get data quality dashboard metrics",
    description="Retrieve comprehensive data quality dashboard metrics including overall scores, recent anomalies, KPIs, and recommendations.",
    responses={
        200: {
            "description": "Dashboard metrics retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Dashboard metrics retrieved successfully",
                        "data": {
                            "overall_quality_score": 94.2,
                            "system_health_status": "healthy",
                            "active_data_sources": 8,
                            "total_data_sources": 9,
                            "anomalies_last_24h": 5,
                            "errors_last_24h": 12,
                            "validations_last_24h": 3247
                        }
                    }
                }
            }
        }
    }
)
async def get_dashboard_metrics(
    request: Request,
    user: Dict[str, Any] = Depends(verify_admin_access),
    refresh: bool = Query(False, description="Force refresh cached data")
) -> APIResponse:
    """
    Get comprehensive data quality dashboard metrics.
    
    - **refresh**: Force refresh cached data (default: false)
    - Returns: Overall quality scores, system health, recent activity, KPIs, and recommendations
    - Rate limited: 100 requests per hour
    - Cached: 5 minutes
    """
    
    # Check rate limit
    await check_rate_limit(request, user, "dashboard")
    
    # Check cache
    cache_key = get_cache_key("dashboard", {"refresh": refresh})
    
    if not refresh:
        cached_response = await get_cached_response(cache_key)
        if cached_response:
            return APIResponse(
                success=True,
                message="Dashboard metrics retrieved from cache",
                data=cached_response,
                request_id=str(uuid4())
            )
    
    try:
        # Generate fresh data
        dashboard_data = await generate_mock_dashboard_data()
        
        # Set cache
        await set_cached_response(cache_key, dashboard_data.model_dump())
        
        return APIResponse(
            success=True,
            message="Dashboard metrics retrieved successfully",
            data=dashboard_data.model_dump(),
            request_id=str(uuid4())
        )
        
    except Exception as e:
        logger.error(f"Error generating dashboard metrics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve dashboard metrics"
        )


@router.get(
    "/health",
    response_model=APIResponse,
    summary="Get overall system health status",
    description="Retrieve overall system health status including component scores, uptime, resource usage, and active issues.",
    responses={
        200: {
            "description": "System health status retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "System health status retrieved successfully",
                        "data": {
                            "overall_status": "healthy",
                            "health_score": 94.7,
                            "uptime_hours": 720.5,
                            "data_quality_score": 96.2,
                            "system_performance_score": 92.8,
                            "data_source_score": 95.1,
                            "processing_score": 94.9,
                            "active_issues": 3,
                            "critical_issues": 0
                        }
                    }
                }
            }
        }
    }
)
async def get_system_health(
    request: Request,
    user: Dict[str, Any] = Depends(verify_admin_access)
) -> APIResponse:
    """
    Get overall system health status.
    
    - Returns: System health scores, component status, uptime, resource usage, and active issues
    - Rate limited: 1000 requests per hour
    - Cached: 2 minutes
    """
    
    # Check rate limit
    await check_rate_limit(request, user, "health")
    
    # Check cache
    cache_key = get_cache_key("health", {})
    
    cached_response = await get_cached_response(cache_key, cache_ttl=120)  # 2 minutes
    if cached_response:
        return APIResponse(
            success=True,
            message="System health status retrieved from cache",
            data=cached_response,
            request_id=str(uuid4())
        )
    
    try:
        # Generate health data
        health_data = await generate_mock_system_health()
        
        # Set cache
        await set_cached_response(cache_key, health_data.model_dump())
        
        return APIResponse(
            success=True,
            message="System health status retrieved successfully",
            data=health_data.model_dump(),
            request_id=str(uuid4())
        )
        
    except Exception as e:
        logger.error(f"Error generating system health: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve system health status"
        )


@router.get(
    "/freshness",
    response_model=APIResponse,
    summary="Get data freshness status",
    description="Retrieve data freshness status for all data sources including last update times, timeliness scores, and expected update schedules.",
    responses={
        200: {
            "description": "Data freshness status retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Data freshness status retrieved successfully",
                        "data": [
                            {
                                "data_source": "wnba_api",
                                "freshness_score": 92.0,
                                "time_since_update_minutes": 12,
                                "status": "healthy"
                            }
                        ]
                    }
                }
            }
        }
    }
)
async def get_data_freshness(
    request: Request,
    user: Dict[str, Any] = Depends(verify_admin_access),
    source: Optional[str] = Query(None, description="Filter by data source"),
    status_filter: Optional[str] = Query(None, description="Filter by freshness status")
) -> APIResponse:
    """
    Get data freshness status for all data sources.
    
    - **source**: Filter by specific data source name
    - **status_filter**: Filter by freshness status (healthy, warning, critical)
    - Returns: Data freshness information for each source
    - Rate limited: 500 requests per hour
    - Cached: 1 minute
    """
    
    # Check rate limit
    await check_rate_limit(request, user, "freshness")
    
    # Check cache
    cache_key = get_cache_key("freshness", {"source": source, "status_filter": status_filter})
    
    cached_response = await get_cached_response(cache_key, cache_ttl=60)  # 1 minute
    if cached_response:
        return APIResponse(
            success=True,
            message="Data freshness status retrieved from cache",
            data=cached_response,
            request_id=str(uuid4())
        )
    
    try:
        # Generate freshness data
        freshness_data = await generate_mock_data_freshness()
        
        # Apply filters
        if source:
            freshness_data = [f for f in freshness_data if f.data_source == source]
        
        if status_filter:
            freshness_data = [f for f in freshness_data if f.status.value == status_filter]
        
        # Set cache
        await set_cached_response(cache_key, [f.model_dump() for f in freshness_data])
        
        return APIResponse(
            success=True,
            message="Data freshness status retrieved successfully",
            data=[f.model_dump() for f in freshness_data],
            request_id=str(uuid4())
        )
        
    except Exception as e:
        logger.error(f"Error generating data freshness: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve data freshness status"
        )


@router.get(
    "/anomalies",
    response_model=APIResponse,
    summary="Get recent data anomalies",
    description="Retrieve recently detected data anomalies with filtering, pagination, and detailed information about each anomaly.",
    responses={
        200: {
            "description": "Anomalies retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Anomalies retrieved successfully",
                        "data": {
                            "items": [
                                {
                                    "anomaly_id": "ANOM-2024-10-31-001",
                                    "severity": "warning",
                                    "data_source": "player_stats",
                                    "affected_records": 15,
                                    "is_resolved": False
                                }
                            ],
                            "total_items": 5,
                            "total_pages": 1,
                            "current_page": 1
                        }
                    }
                }
            }
        }
    }
)
async def get_anomalies(
    request: Request,
    user: Dict[str, Any] = Depends(verify_admin_access),
    severity: Optional[str] = Query(None, description="Filter by severity level"),
    data_source: Optional[str] = Query(None, description="Filter by data source"),
    resolved: Optional[bool] = Query(None, description="Filter by resolution status"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of items to return"),
    offset: int = Query(0, ge=0, description="Number of items to skip"),
    sort_by: str = Query("detection_time", description="Field to sort by"),
    sort_order: str = Query("desc", regex="^(asc|desc)$", description="Sort order")
) -> APIResponse:
    """
    Get recent data anomalies with filtering and pagination.
    
    - **severity**: Filter by severity (info, warning, error, critical)
    - **data_source**: Filter by specific data source
    - **resolved**: Filter by resolution status (true/false)
    - **limit**: Maximum number of items to return (1-1000, default: 100)
    - **offset**: Number of items to skip (default: 0)
    - **sort_by**: Field to sort by (default: detection_time)
    - **sort_order**: Sort order (asc or desc, default: desc)
    - Returns: Paginated list of anomalies
    - Rate limited: 300 requests per hour
    - Cached: 2 minutes
    """
    
    # Check rate limit
    await check_rate_limit(request, user, "anomalies")
    
    try:
        # Generate anomalies data
        all_anomalies = await generate_mock_anomalies()
        
        # Apply filters
        if severity:
            all_anomalies = [a for a in all_anomalies if a.severity.value == severity]
        
        if data_source:
            all_anomalies = [a for a in all_anomalies if a.data_source == data_source]
        
        if resolved is not None:
            all_anomalies = [a for a in all_anomalies if a.is_resolved == resolved]
        
        # Apply sorting
        reverse_sort = sort_order == "desc"
        all_anomalies.sort(
            key=lambda x: getattr(x, sort_by, x.detection_time),
            reverse=reverse_sort
        )
        
        # Apply pagination
        total_items = len(all_anomalies)
        total_pages = (total_items + limit - 1) // limit
        paginated_anomalies = all_anomalies[offset:offset + limit]
        
        response_data = {
            "items": [a.model_dump() for a in paginated_anomalies],
            "total_items": total_items,
            "total_pages": total_pages,
            "current_page": (offset // limit) + 1,
            "page_size": limit,
            "has_next": offset + limit < total_items,
            "has_previous": offset > 0
        }
        
        return APIResponse(
            success=True,
            message="Anomalies retrieved successfully",
            data=response_data,
            request_id=str(uuid4())
        )
        
    except Exception as e:
        logger.error(f"Error retrieving anomalies: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve anomalies"
        )


@router.get(
    "/sources",
    response_model=APIResponse,
    summary="Get data source availability status",
    description="Retrieve status and health information for all data sources including availability, response times, error rates, and performance metrics.",
    responses={
        200: {
            "description": "Data source status retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Data source status retrieved successfully",
                        "data": [
                            {
                                "source_name": "WNBA Official API",
                                "status": "available",
                                "health_score": 96.3,
                                "response_time_ms": 145.6,
                                "uptime_percentage": 99.8,
                                "error_rate": 0.2
                            }
                        ]
                    }
                }
            }
        }
    }
)
async def get_data_sources(
    request: Request,
    user: Dict[str, Any] = Depends(verify_admin_access),
    status: Optional[str] = Query(None, description="Filter by source status"),
    health_score_min: Optional[float] = Query(None, ge=0, le=100, description="Minimum health score"),
    limit: int = Query(100, ge=1, le=500, description="Maximum number of sources to return")
) -> APIResponse:
    """
    Get data source availability and health status.
    
    - **status**: Filter by source status (available, degraded, unavailable, maintenance)
    - **health_score_min**: Filter by minimum health score (0-100)
    - **limit**: Maximum number of sources to return (1-500, default: 100)
    - Returns: Status information for each data source
    - Rate limited: 200 requests per hour
    - Cached: 3 minutes
    """
    
    # Check rate limit
    await check_rate_limit(request, user, "sources")
    
    # Check cache
    cache_key = get_cache_key("sources", {
        "status": status,
        "health_score_min": health_score_min,
        "limit": limit
    })
    
    cached_response = await get_cached_response(cache_key, cache_ttl=180)  # 3 minutes
    if cached_response:
        return APIResponse(
            success=True,
            message="Data source status retrieved from cache",
            data=cached_response,
            request_id=str(uuid4())
        )
    
    try:
        # Generate source status data
        source_data = await generate_mock_data_sources()
        
        # Apply filters
        if status:
            source_data = [s for s in source_data if s.status.value == status]
        
        if health_score_min is not None:
            source_data = [s for s in source_data if s.health_score >= health_score_min]
        
        # Apply limit
        source_data = source_data[:limit]
        
        # Set cache
        await set_cached_response(cache_key, [s.model_dump() for s in source_data])
        
        return APIResponse(
            success=True,
            message="Data source status retrieved successfully",
            data=[s.model_dump() for s in source_data],
            request_id=str(uuid4())
        )
        
    except Exception as e:
        logger.error(f"Error retrieving data sources: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve data source status"
        )


@router.get(
    "/errors",
    response_model=APIResponse,
    summary="Get recent processing errors",
    description="Retrieve recent data processing errors with filtering by severity, status, and affected systems, including resolution tracking.",
    responses={
        200: {
            "description": "Processing errors retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Processing errors retrieved successfully",
                        "data": {
                            "items": [
                                {
                                    "error_id": "ERR-2024-10-31-001",
                                    "error_type": "validation_failure",
                                    "severity": "error",
                                    "data_source": "player_stats",
                                    "affected_records": 1,
                                    "resolution_status": "open"
                                }
                            ],
                            "total_items": 12,
                            "total_pages": 2,
                            "current_page": 1
                        }
                    }
                }
            }
        }
    }
)
async def get_processing_errors(
    request: Request,
    user: Dict[str, Any] = Depends(verify_admin_access),
    severity: Optional[str] = Query(None, description="Filter by error severity"),
    status: Optional[str] = Query(None, description="Filter by resolution status"),
    data_source: Optional[str] = Query(None, description="Filter by data source"),
    days: int = Query(7, ge=1, le=90, description="Number of days to look back"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of items to return"),
    offset: int = Query(0, ge=0, description="Number of items to skip")
) -> APIResponse:
    """
    Get recent processing errors with filtering and pagination.
    
    - **severity**: Filter by severity (info, warning, error, critical)
    - **status**: Filter by resolution status (open, in_progress, resolved, ignored)
    - **data_source**: Filter by specific data source
    - **days**: Number of days to look back (1-90, default: 7)
    - **limit**: Maximum number of items to return (1-1000, default: 100)
    - **offset**: Number of items to skip (default: 0)
    - Returns: Paginated list of processing errors
    - Rate limited: 300 requests per hour
    - Cached: 1 minute
    """
    
    # Check rate limit
    await check_rate_limit(request, user, "errors")
    
    try:
        # Generate error data
        all_errors = await generate_mock_errors()
        
        # Apply time filter (days)
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        all_errors = [e for e in all_errors if e.error_time >= cutoff_date]
        
        # Apply other filters
        if severity:
            all_errors = [e for e in all_errors if e.severity.value == severity]
        
        if status:
            all_errors = [e for e in all_errors if e.resolution_status == status]
        
        if data_source:
            all_errors = [e for e in all_errors if e.data_source == data_source]
        
        # Apply pagination
        total_items = len(all_errors)
        total_pages = (total_items + limit - 1) // limit
        paginated_errors = all_errors[offset:offset + limit]
        
        response_data = {
            "items": [e.model_dump() for e in paginated_errors],
            "total_items": total_items,
            "total_pages": total_pages,
            "current_page": (offset // limit) + 1,
            "page_size": limit,
            "has_next": offset + limit < total_items,
            "has_previous": offset > 0
        }
        
        return APIResponse(
            success=True,
            message="Processing errors retrieved successfully",
            data=response_data,
            request_id=str(uuid4())
        )
        
    except Exception as e:
        logger.error(f"Error retrieving processing errors: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve processing errors"
        )


@router.get(
    "/scores",
    response_model=APIResponse,
    summary="Get quality scores by category",
    description="Retrieve data quality scores organized by category including completeness, accuracy, consistency, and timeliness with trend analysis.",
    responses={
        200: {
            "description": "Quality scores retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Quality scores retrieved successfully",
                        "data": [
                            {
                                "category_name": "data_accuracy",
                                "overall_score": 96.5,
                                "trend_direction": "improving",
                                "trend_percentage": 1.8,
                                "metrics_count": 12
                            }
                        ]
                    }
                }
            }
        }
    }
)
async def get_quality_scores(
    request: Request,
    user: Dict[str, Any] = Depends(verify_admin_access),
    category: Optional[str] = Query(None, description="Filter by specific category"),
    level: Optional[str] = Query(None, description="Filter by score level"),
    include_breakdown: bool = Query(True, description="Include detailed score breakdown")
) -> APIResponse:
    """
    Get quality scores by category with trend analysis.
    
    - **category**: Filter by specific category name
    - **level**: Filter by score level (excellent, good, fair, poor, critical)
    - **include_breakdown**: Whether to include detailed score breakdown (default: true)
    - Returns: Quality scores organized by category with trends
    - Rate limited: 200 requests per hour
    - Cached: 5 minutes
    """
    
    # Check rate limit
    await check_rate_limit(request, user, "scores")
    
    # Check cache
    cache_key = get_cache_key("scores", {
        "category": category,
        "level": level,
        "include_breakdown": include_breakdown
    })
    
    cached_response = await get_cached_response(cache_key)
    if cached_response:
        return APIResponse(
            success=True,
            message="Quality scores retrieved from cache",
            data=cached_response,
            request_id=str(uuid4())
        )
    
    try:
        # Generate quality score data
        score_data = await generate_mock_quality_scores()
        
        # Apply filters
        if category:
            score_data = [s for s in score_data if s.category_name == category]
        
        if level:
            score_data = [s for s in score_data if s.score_level.value == level]
        
        # Prepare response data
        response_data = []
        for score in score_data:
            score_dict = score.model_dump()
            if not include_breakdown:
                # Remove detailed breakdown if not requested
                score_dict.pop("score_breakdown", None)
            response_data.append(score_dict)
        
        # Set cache
        await set_cached_response(cache_key, response_data)
        
        return APIResponse(
            success=True,
            message="Quality scores retrieved successfully",
            data=response_data,
            request_id=str(uuid4())
        )
        
    except Exception as e:
        logger.error(f"Error retrieving quality scores: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve quality scores"
        )


@router.post(
    "/validate",
    response_model=APIResponse,
    summary="Trigger manual data validation",
    description="Trigger manual data validation with customizable parameters including validation type, target sources, and scheduling options.",
    responses={
        200: {
            "description": "Validation request submitted successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Validation request submitted successfully",
                        "data": {
                            "request_id": "123e4567-e89b-12d3-a456-426614174000",
                            "status": "queued",
                            "estimated_duration_minutes": 15,
                            "validation_type": "incremental"
                        }
                    }
                }
            }
        },
        429: {"description": "Rate limit exceeded - maximum validations per hour reached"}
    }
)
async def trigger_validation(
    request: Request,
    user: Dict[str, Any] = Depends(verify_admin_access),
    validation_request: ValidationRequest = ...
) -> APIResponse:
    """
    Trigger manual data validation.
    
    - **validation_request**: Validation parameters including type, sources, rules, and scheduling
    - Returns: Validation request status and estimated duration
    - Rate limited: 50 requests per hour
    """
    
    # Check rate limit
    await check_rate_limit(request, user, "validate")
    
    try:
        # Generate request ID
        request_id = uuid4()
        
        # Create validation response
        validation_response = ValidationResponse(
            request_id=request_id,
            status="queued",
            validation_type=validation_request.validation_type,
            estimated_duration_minutes=15 if validation_request.validation_type == "incremental" else 60
        )
        
        # Store in mock database
        MOCK_DB["validations"][str(request_id)] = {
            "request": validation_request.model_dump(),
            "response": validation_response.model_dump(),
            "created_at": datetime.utcnow(),
            "user": user["username"]
        }
        
        # In production, this would start an actual validation process
        # For now, we'll simulate an immediate completion
        
        return APIResponse(
            success=True,
            message="Validation request submitted successfully",
            data=validation_response.model_dump(),
            request_id=str(uuid4())
        )
        
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Validation request error: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Error submitting validation request: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to submit validation request"
        )


@router.get(
    "/history",
    response_model=APIResponse,
    summary="Get historical quality trends",
    description="Retrieve historical quality trends over specified time periods with trend analysis, confidence intervals, and comparative metrics.",
    responses={
        200: {
            "description": "Historical trends retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Historical trends retrieved successfully",
                        "data": {
                            "trends": [
                                {
                                    "metric_name": "data_accuracy",
                                    "category": "accuracy",
                                    "value": 96.5,
                                    "trend_direction": "improving"
                                }
                            ],
                            "total_items": 120,
                            "period_summary": {
                                "start_date": "2024-10-01",
                                "end_date": "2024-10-31",
                                "average_score": 95.2,
                                "trend_direction": "improving"
                            }
                        }
                    }
                }
            }
        }
    }
)
async def get_quality_history(
    request: Request,
    user: Dict[str, Any] = Depends(verify_admin_access),
    metric: Optional[str] = Query(None, description="Filter by specific metric"),
    category: Optional[str] = Query(None, description="Filter by category"),
    period: str = Query("30d", regex="^(7d|30d|90d|1y)$", description="Time period (7d, 30d, 90d, 1y)"),
    granularity: str = Query("day", regex="^(hour|day|week|month)$", description="Data granularity")
) -> APIResponse:
    """
    Get historical quality trends over time.
    
    - **metric**: Filter by specific metric name
    - **category**: Filter by category (accuracy, completeness, consistency, timeliness)
    - **period**: Time period (7d, 30d, 90d, 1y, default: 30d)
    - **granularity**: Data granularity (hour, day, week, month, default: day)
    - Returns: Historical trends with analysis
    - Rate limited: 100 requests per hour
    - Cached: 10 minutes
    """
    
    # Check rate limit
    await check_rate_limit(request, user, "history")
    
    # Check cache
    cache_key = get_cache_key("history", {
        "metric": metric,
        "category": category,
        "period": period,
        "granularity": granularity
    })
    
    cached_response = await get_cached_response(cache_key, cache_ttl=600)  # 10 minutes
    if cached_response:
        return APIResponse(
            success=True,
            message="Historical trends retrieved from cache",
            data=cached_response,
            request_id=str(uuid4())
        )
    
    try:
        # Convert period to days
        period_days = {"7d": 7, "30d": 30, "90d": 90, "1y": 365}[period]
        
        # Generate trend data
        all_trends = await generate_mock_trends(period_days)
        
        # Apply filters
        if metric:
            all_trends = [t for t in all_trends if t.metric_name == metric]
        
        if category:
            all_trends = [t for t in all_trends if t.category == category]
        
        # Calculate summary statistics
        if all_trends:
            values = [t.value for t in all_trends]
            avg_score = sum(values) / len(values)
            
            # Simple trend calculation
            if len(values) >= 2:
                recent_avg = sum(values[:7]) / min(7, len(values))
                older_avg = sum(values[-7:]) / min(7, len(values))
                trend_change = recent_avg - older_avg
                trend_direction = (
                    TrendDirection.IMPROVING if trend_change > 0.5 else
                    TrendDirection.DECLINING if trend_change < -0.5 else
                    TrendDirection.STABLE
                )
            else:
                trend_direction = TrendDirection.STABLE
        else:
            avg_score = 0
            trend_direction = TrendDirection.STABLE
        
        # Prepare response
        response_data = {
            "trends": [t.model_dump() for t in all_trends],
            "total_items": len(all_trends),
            "period_summary": {
                "start_date": (datetime.utcnow() - timedelta(days=period_days)).date().isoformat(),
                "end_date": datetime.utcnow().date().isoformat(),
                "average_score": round(avg_score, 2),
                "trend_direction": trend_direction.value
            }
        }
        
        # Set cache
        await set_cached_response(cache_key, response_data)
        
        return APIResponse(
            success=True,
            message="Historical trends retrieved successfully",
            data=response_data,
            request_id=str(uuid4())
        )
        
    except Exception as e:
        logger.error(f"Error retrieving quality history: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve quality history"
        )


@router.post(
    "/export",
    response_model=APIResponse,
    summary="Export quality reports",
    description="Export data quality reports in various formats (JSON, CSV, XLSX, PDF) with customizable filters and date ranges.",
    responses={
        200: {
            "description": "Export request processed successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Export request processed successfully",
                        "data": {
                            "export_id": "EXP-2024-10-31-001",
                            "download_url": "/api/admin/data-quality/download/EXP-2024-10-31-001",
                            "format": "xlsx",
                            "expires_at": "2024-11-07T08:42:16Z"
                        }
                    }
                }
            }
        }
    }
)
async def export_reports(
    request: Request,
    user: Dict[str, Any] = Depends(verify_admin_access),
    export_request: ExportRequest = ...
) -> APIResponse:
    """
    Export data quality reports in various formats.
    
    - **export_request**: Export parameters including type, format, filters, and date range
    - Returns: Export file download URL and metadata
    - Rate limited: 20 requests per hour
    """
    
    # Check rate limit
    await check_rate_limit(request, user, "export")
    
    try:
        # Generate export ID
        export_id = f"EXP-{datetime.utcnow().strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}"
        
        # In production, this would generate the actual export file
        # For now, we'll simulate the export process
        
        # Calculate expiry (7 days from now)
        expires_at = datetime.utcnow() + timedelta(days=7)
        
        # Mock export data based on type
        export_data = {}
        if export_request.export_type in ["dashboard", "full_report"]:
            export_data["dashboard"] = (await generate_mock_dashboard_data()).model_dump()
        if export_request.export_type in ["anomalies", "full_report"]:
            export_data["anomalies"] = [a.model_dump() for a in await generate_mock_anomalies()]
        if export_request.export_type in ["errors", "full_report"]:
            export_data["errors"] = [e.model_dump() for e in await generate_mock_errors()]
        if export_request.export_type == "trends":
            export_data["trends"] = [t.model_dump() for t in await generate_mock_trends()]
        
        # Store export metadata
        MOCK_DB["exports"] = MOCK_DB.get("exports", {})
        MOCK_DB["exports"][export_id] = {
            "request": export_request.model_dump(),
            "data": export_data,
            "format": export_request.format,
            "created_at": datetime.utcnow(),
            "expires_at": expires_at,
            "download_count": 0
        }
        
        download_url = f"/api/admin/data-quality/download/{export_id}"
        
        return APIResponse(
            success=True,
            message="Export request processed successfully",
            data={
                "export_id": export_id,
                "download_url": download_url,
                "format": export_request.format,
                "expires_at": expires_at.isoformat(),
                "file_size_mb": len(str(export_data)) / (1024 * 1024)
            },
            request_id=str(uuid4())
        )
        
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Export request error: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Error processing export request: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process export request"
        )


@router.get(
    "/download/{export_id}",
    summary="Download exported report",
    description="Download a previously exported quality report file.",
    responses={
        200: {
            "description": "File downloaded successfully",
            "content": {
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": {
                    "schema": {
                        "type": "string",
                        "format": "binary"
                    }
                }
            }
        },
        404: {"description": "Export not found or expired"}
    }
)
async def download_export(
    request: Request,
    export_id: str = FastAPIPath(..., description="Export ID from export request"),
    user: Dict[str, Any] = Depends(verify_admin_access)
) -> Response:
    """
    Download an exported report file.
    
    - **export_id**: Export ID from the export request
    - Returns: File download response
    """
    
    # Check if export exists and is not expired
    export_data = MOCK_DB.get("exports", {}).get(export_id)
    if not export_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Export not found"
        )
    
    if datetime.utcnow() > export_data["expires_at"]:
        # Clean up expired export
        del MOCK_DB["exports"][export_id]
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Export has expired"
        )
    
    # Update download count
    export_data["download_count"] += 1
    
    try:
        # Generate file content based on format
        format_type = export_data["format"]
        data = export_data["data"]
        
        if format_type == "json":
            content = json.dumps(data, indent=2, default=str)
            media_type = "application/json"
            filename = f"quality_report_{export_id}.json"
            
        elif format_type == "csv":
            # Convert to CSV (simplified)
            output = io.StringIO()
            if "dashboard" in data:
                writer = csv.writer(output)
                writer.writerow(["Metric", "Value"])
                dashboard = data["dashboard"]
                writer.writerow(["Overall Quality Score", dashboard.get("overall_quality_score", "N/A")])
                writer.writerow(["System Health Status", dashboard.get("system_health_status", "N/A")])
                writer.writerow(["Active Data Sources", dashboard.get("active_data_sources", "N/A")])
            
            content = output.getvalue()
            media_type = "text/csv"
            filename = f"quality_report_{export_id}.csv"
            
        elif format_type == "xlsx":
            # Generate Excel file
            output = io.BytesIO()
            workbook = xlsxwriter.Workbook(output, {'in_memory': True})
            worksheet = workbook.add_worksheet('Quality Report')
            
            # Add data (simplified)
            row = 0
            worksheet.write(row, 0, 'Data Quality Report'); row += 1
            worksheet.write(row, 0, 'Generated:'); worksheet.write(row, 1, datetime.utcnow().isoformat()); row += 2
            
            if "dashboard" in data:
                dashboard = data["dashboard"]
                worksheet.write(row, 0, 'Overall Quality Score'); worksheet.write(row, 1, dashboard.get("overall_quality_score", "N/A")); row += 1
                worksheet.write(row, 0, 'System Health Status'); worksheet.write(row, 1, dashboard.get("system_health_status", "N/A")); row += 1
                worksheet.write(row, 0, 'Active Data Sources'); worksheet.write(row, 1, dashboard.get("active_data_sources", "N/A")); row += 1
            
            workbook.close()
            content = output.getvalue()
            media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            filename = f"quality_report_{export_id}.xlsx"
            
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported export format: {format_type}"
            )
        
        # Return file response
        return Response(
            content=content,
            media_type=media_type,
            headers={
                "Content-Disposition": f"attachment; filename={filename}",
                "Content-Length": str(len(content))
            }
        )
        
    except Exception as e:
        logger.error(f"Error generating export file: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate export file"
        )


# ============================================================================
# WEBSOCKET ENDPOINT FOR REAL-TIME UPDATES
# ============================================================================

@router.websocket("/realtime")
async def websocket_endpoint(websocket):
    """
    WebSocket endpoint for real-time data quality updates.
    
    This endpoint provides live updates for:
    - System health changes
    - New anomalies detected
    - Validation progress updates
    - Critical alerts
    
    Clients can subscribe to specific update types and receive
    real-time notifications without polling.
    """
    
    try:
        await websocket.accept()
        
        # In production, implement proper authentication
        # For demo, accept all connections
        
        # Send welcome message
        welcome_message = {
            "type": "connection_established",
            "message": "Connected to data quality real-time updates",
            "timestamp": datetime.utcnow().isoformat(),
            "available_channels": [
                "health_updates",
                "anomaly_alerts", 
                "validation_progress",
                "critical_alerts",
                "system_status"
            ]
        }
        await websocket.send_json(welcome_message)
        
        # Mock real-time updates (in production, use actual monitoring)
        while True:
            try:
                # Simulate real-time updates every 30 seconds
                await asyncio.sleep(30)
                
                # Generate mock update
                update_types = [
                    "health_updates",
                    "anomaly_alerts",
                    "validation_progress",
                    "system_status"
                ]
                
                update_type = update_types[int(time.time()) % len(update_types)]
                
                realtime_update = RealtimeUpdate(
                    update_type=update_type,
                    data={
                        "message": f"Mock {update_type} update",
                        "status": "success",
                        "affected_sources": ["wnba_api"] if update_type == "anomaly_alerts" else [],
                        "severity": "info" if update_type != "critical_alerts" else "warning"
                    },
                    priority="normal" if update_type != "critical_alerts" else "high"
                )
                
                await websocket.send_json(realtime_update.model_dump())
                
            except Exception as e:
                logger.error(f"Error in WebSocket update: {str(e)}")
                break
                
    except Exception as e:
        logger.error(f"WebSocket connection error: {str(e)}")
    
    finally:
        try:
            await websocket.close()
        except:
            pass


# ============================================================================
# HEALTH CHECK ENDPOINT
# ============================================================================

@router.get(
    "/ping",
    response_model=APIResponse,
    summary="Health check for data quality API",
    description="Simple health check endpoint to verify API is operational.",
    include_in_schema=False
)
async def health_check() -> APIResponse:
    """
    Simple health check endpoint.
    """
    return APIResponse(
        success=True,
        message="Data Quality API is operational",
        data={
            "version": "1.0.0",
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat()
        },
        request_id=str(uuid4())
    )


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@router.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions with proper error responses."""
    return JSONResponse(
        status_code=exc.status_code,
        content=APIResponse(
            success=False,
            message=exc.detail,
            error_code=f"HTTP_{exc.status_code}",
            request_id=str(uuid4())
        ).model_dump()
    )


@router.exception_handler(ValidationError)
async def validation_exception_handler(request: Request, exc: ValidationError):
    """Handle Pydantic validation errors."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=APIResponse(
            success=False,
            message="Request validation failed",
            error_code="VALIDATION_ERROR",
            data=exc.errors(),
            request_id=str(uuid4())
        ).model_dump()
    )


@router.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions."""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=APIResponse(
            success=False,
            message="Internal server error",
            error_code="INTERNAL_ERROR",
            request_id=str(uuid4())
        ).model_dump()
    )


# ============================================================================
# MIDDLEWARE
# ============================================================================

@router.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Add security headers to all responses."""
    response = await call_next(request)
    
    # Add security headers
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    
    return response


# ============================================================================
# MODULE EXPORTS
# ============================================================================

__all__ = [
    "router",
    "verify_auth",
    "verify_admin_access"
]
