"""Admin endpoints for manual recalculation triggers and monitoring."""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from app.services.processing.celery_app import celery
from app.services.processing.tasks import (
    player_stats_task,
    team_performance_task,
    fantasy_optimization_task,
    data_refresh_task
)
from app.services.processing.cache_tasks import (
    cache_invalidation_task,
    cache_warming_task,
    cache_monitoring_task
)
from app.services.processing.background_tasks import (
    daily_stats_task,
    health_check_task,
    performance_monitoring_task,
    data_quality_task,
    task_monitoring_task
)
from app.services.processing.cache_manager import (
    cache_manager,
    smart_invalidator,
    get_cache_metrics,
    warm_critical_cache
)
from app.core.redis import redis_client
from app.api.admin.deps import get_current_admin_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/processing", tags=["admin-processing"])


# Request/Response Models
class TaskTriggerRequest(BaseModel):
    """Request model for triggering tasks."""
    parameters: Dict[str, Any] = {}
    priority: str = "normal"  # low, normal, high


class CacheInvalidationRequest(BaseModel):
    """Request model for cache invalidation."""
    pattern: str
    reason: str = "manual_invalidation"


class CacheWarmingRequest(BaseModel):
    """Request model for cache warming."""
    data_types: List[str]


class TaskStatusResponse(BaseModel):
    """Response model for task status."""
    task_id: str
    status: str
    progress: int
    message: str
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    result: Optional[Any] = None


class SystemHealthResponse(BaseModel):
    """Response model for system health."""
    overall_status: str
    components: Dict[str, Any]
    timestamp: datetime
    recommendations: List[str]


class CacheMetricsResponse(BaseModel):
    """Response model for cache metrics."""
    hit_rate: float
    total_requests: int
    hits: int
    misses: int
    invalidations: int
    writes: int


# Task trigger endpoints
@router.post("/tasks/player-stats/calculate")
async def trigger_player_stats_calculation(
    request: TaskTriggerRequest,
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_admin_user)
):
    """Trigger player statistics calculation."""
    try:
        # Submit task to Celery
        task = celery.send_task(
            "app.services.processing.tasks.PlayerStatsCalculationTask",
            args=[request.parameters.get("season", "2024")],
            kwargs={"force_recalc": request.parameters.get("force_recalc", False)},
            priority=request.priority
        )
        
        return {
            "task_id": task.id,
            "status": "submitted",
            "message": f"Player stats calculation started for season {request.parameters.get('season')}"
        }
        
    except Exception as e:
        logger.error(f"Failed to trigger player stats calculation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tasks/team-performance/calculate")
async def trigger_team_performance_calculation(
    request: TaskTriggerRequest,
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_admin_user)
):
    """Trigger team performance calculation."""
    try:
        task = celery.send_task(
            "app.services.processing.tasks.TeamPerformanceCalculationTask",
            args=[request.parameters.get("season", "2024")],
            kwargs={"team_id": request.parameters.get("team_id")},
            priority=request.priority
        )
        
        return {
            "task_id": task.id,
            "status": "submitted",
            "message": "Team performance calculation started"
        }
        
    except Exception as e:
        logger.error(f"Failed to trigger team performance calculation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tasks/fantasy/optimize")
async def trigger_fantasy_optimization(
    request: TaskTriggerRequest,
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_admin_user)
):
    """Trigger fantasy optimization."""
    try:
        required_params = ["league_id", "week"]
        for param in required_params:
            if param not in request.parameters:
                raise HTTPException(
                    status_code=400, 
                    detail=f"Missing required parameter: {param}"
                )
        
        task = celery.send_task(
            "app.services.processing.tasks.FantasyOptimizationTask",
            args=[request.parameters["league_id"], request.parameters["week"]],
            priority=request.priority
        )
        
        return {
            "task_id": task.id,
            "status": "submitted",
            "message": f"Fantasy optimization started for league {request.parameters['league_id']}, week {request.parameters['week']}"
        }
        
    except Exception as e:
        logger.error(f"Failed to trigger fantasy optimization: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tasks/data/refresh")
async def trigger_data_refresh(
    request: TaskTriggerRequest,
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_admin_user)
):
    """Trigger data refresh from external sources."""
    try:
        data_sources = request.parameters.get("data_sources", ["nba", "espn"])
        
        task = celery.send_task(
            "app.services.processing.tasks.DataRefreshTask",
            args=[data_sources],
            priority=request.priority
        )
        
        return {
            "task_id": task.id,
            "status": "submitted",
            "message": f"Data refresh started for sources: {', '.join(data_sources)}"
        }
        
    except Exception as e:
        logger.error(f"Failed to trigger data refresh: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tasks/daily/recalculate")
async def trigger_daily_recalculation(
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_admin_user)
):
    """Trigger daily statistics recalculation."""
    try:
        task = celery.send_task(
            "app.services.processing.background_tasks.DailyStatsCalculationTask",
            priority="high"
        )
        
        return {
            "task_id": task.id,
            "status": "submitted",
            "message": "Daily statistics recalculation started"
        }
        
    except Exception as e:
        logger.error(f"Failed to trigger daily recalculation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Cache management endpoints
@router.post("/cache/invalidate")
async def invalidate_cache(
    request: CacheInvalidationRequest,
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_admin_user)
):
    """Invalidate cache with pattern matching."""
    try:
        task = celery.send_task(
            "app.services.processing.cache_tasks.CacheInvalidationTask",
            args=[request.pattern, request.reason],
            priority="high"
        )
        
        return {
            "task_id": task.id,
            "status": "submitted",
            "message": f"Cache invalidation started for pattern: {request.pattern}"
        }
        
    except Exception as e:
        logger.error(f"Failed to trigger cache invalidation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cache/warm")
async def warm_cache(
    request: CacheWarmingRequest,
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_admin_user)
):
    """Warm up cache with specified data types."""
    try:
        task = celery.send_task(
            "app.services.processing.cache_tasks.CacheWarmingTask",
            args=[request.data_types],
            priority="normal"
        )
        
        return {
            "task_id": task.id,
            "status": "submitted",
            "message": f"Cache warming started for: {', '.join(request.data_types)}"
        }
        
    except Exception as e:
        logger.error(f"Failed to trigger cache warming: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cache/smart-invalidate/{key}")
async def smart_cache_invalidate(
    key: str,
    change_type: str = "update",
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_admin_user)
):
    """Smart cache invalidation based on dependencies."""
    try:
        invalidated_keys = await smart_invalidator.invalidate_on_change(key, change_type)
        
        return {
            "invalidated_keys": invalidated_keys,
            "count": len(invalidated_keys),
            "message": f"Smart invalidation completed for key: {key}"
        }
        
    except Exception as e:
        logger.error(f"Failed to perform smart cache invalidation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cache/warm-critical")
async def warm_critical_cache_endpoint(
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_admin_user)
):
    """Warm up critical cache data."""
    try:
        result = await warm_critical_cache()
        
        return {
            "result": result,
            "message": "Critical cache warming completed"
        }
        
    except Exception as e:
        logger.error(f"Failed to warm critical cache: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Monitoring endpoints
@router.get("/monitoring/health", response_model=SystemHealthResponse)
async def get_system_health(
    current_user=Depends(get_current_admin_user)
):
    """Get comprehensive system health status."""
    try:
        task = celery.send_task(
            "app.services.processing.background_tasks.HealthCheckTask"
        )
        
        # Wait for result (in production, this would be asynchronous)
        result = task.get(timeout=30)
        
        return SystemHealthResponse(
            overall_status=result.get("overall_status", "unknown"),
            components=result.get("components", {}),
            timestamp=datetime.utcnow(),
            recommendations=result.get("recommendations", [])
        )
        
    except Exception as e:
        logger.error(f"Failed to get system health: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/monitoring/performance")
async def get_performance_metrics(
    current_user=Depends(get_current_admin_user)
):
    """Get performance monitoring metrics."""
    try:
        task = celery.send_task(
            "app.services.processing.background_tasks.PerformanceMonitoringTask"
        )
        
        result = task.get(timeout=30)
        
        return {
            "metrics": result.get("metrics", {}),
            "issues": result.get("issues", []),
            "alerts": result.get("alerts", []),
            "recommendations": result.get("recommendations", []),
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to get performance metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/monitoring/cache", response_model=CacheMetricsResponse)
async def get_cache_metrics_endpoint(
    current_user=Depends(get_current_admin_user)
):
    """Get cache performance metrics."""
    try:
        # Get Redis info for detailed metrics
        redis_info = await redis_client.redis.info() if redis_client.redis else {}
        
        # Calculate hit rate
        hits = redis_info.get("keyspace_hits", 0)
        misses = redis_info.get("keyspace_misses", 0)
        total_requests = hits + misses
        hit_rate = (hits / total_requests * 100) if total_requests > 0 else 0
        
        return CacheMetricsResponse(
            hit_rate=round(hit_rate, 2),
            total_requests=total_requests,
            hits=hits,
            misses=misses,
            invalidations=redis_info.get("expired_keys", 0),
            writes=redis_info.get("keyspace_hits", 0) + redis_info.get("keyspace_misses", 0)
        )
        
    except Exception as e:
        logger.error(f"Failed to get cache metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/monitoring/data-quality")
async def get_data_quality_metrics(
    current_user=Depends(get_current_admin_user)
):
    """Get data quality metrics."""
    try:
        task = celery.send_task(
            "app.services.processing.background_tasks.DataQualityTask"
        )
        
        result = task.get(timeout=30)
        
        return {
            "quality_score": result.get("overall_quality"),
            "checks": result.get("checks", {}),
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to get data quality metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Task status endpoints
@router.get("/tasks/{task_id}/status", response_model=TaskStatusResponse)
async def get_task_status(
    task_id: str,
    current_user=Depends(get_current_admin_user)
):
    """Get status of a specific task."""
    try:
        # Get task from Celery
        task = celery.AsyncResult(task_id)
        
        # Get detailed status from Redis if available
        task_info = await redis_client.get(f"task_status:{task_id}")
        
        status_response = TaskStatusResponse(
            task_id=task_id,
            status=task.status,
            progress=task_info.get("progress", 0) if task_info else 0,
            message=task_info.get("message", "") if task_info else "",
            start_time=task_info.get("start_time") if task_info else None,
            end_time=task_info.get("end_time") if task_info else None,
            result=task.result if task.successful() else None
        )
        
        return status_response
        
    except Exception as e:
        logger.error(f"Failed to get task status for {task_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tasks/active")
async def get_active_tasks(
    current_user=Depends(get_current_admin_user)
):
    """Get list of currently active tasks."""
    try:
        # This would query Celery for active tasks
        # For now, return empty list as placeholder
        return {
            "active_tasks": [],
            "queued_tasks": 0,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to get active tasks: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tasks/failed")
async def get_failed_tasks(
    current_user=Depends(get_current_admin_user)
):
    """Get list of recently failed tasks."""
    try:
        # This would query Redis for failed task information
        return {
            "failed_tasks": [],
            "count": 0,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to get failed tasks: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Configuration endpoints
@router.get("/config/cache-strategies")
async def get_cache_strategies(
    current_user=Depends(get_current_admin_user)
):
    """Get current cache strategies and dependencies."""
    return {
        "strategies": cache_manager.strategies,
        "dependencies": cache_manager.dependencies,
        "watchers": list(cache_manager.watchers.keys())
    }


@router.post("/config/cache-strategies")
async def update_cache_strategies(
    strategies: Dict[str, str],
    dependencies: Dict[str, List[str]],
    current_user=Depends(get_current_admin_user)
):
    """Update cache strategies and dependencies."""
    try:
        # Update strategies
        for key, strategy in strategies.items():
            cache_manager.register_strategy(key, strategy)
        
        # Update dependencies
        for parent, children in dependencies.items():
            cache_manager.add_dependency(parent, children)
        
        return {
            "message": "Cache strategies updated successfully",
            "updated_strategies": list(strategies.keys()),
            "updated_dependencies": list(dependencies.keys())
        }
        
    except Exception as e:
        logger.error(f"Failed to update cache strategies: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/config/cache-watchers")
async def add_cache_watcher(
    pattern: str,
    callback_path: str,
    current_user=Depends(get_current_admin_user)
):
    """Add a cache watcher for automatic invalidation."""
    # This would create and register a watcher callback
    # Implementation depends on specific requirements
    return {
        "message": f"Cache watcher added for pattern: {pattern}",
        "pattern": pattern,
        "callback": callback_path
    }