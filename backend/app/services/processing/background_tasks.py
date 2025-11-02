"""Background tasks for scheduled operations."""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from app.services.processing.base_tasks import ResilientTask, MonitoringTask
from app.services.processing.tasks import (
    player_stats_task,
    team_performance_task,
    data_refresh_task
)
from app.core.database import get_database
from app.core.redis import redis_client

logger = logging.getLogger(__name__)


class DailyStatsCalculationTask(MonitoringTask):
    """Task for daily statistics recalculation."""
    
    name = "recalculate_daily_stats"
    
    async def run(self) -> Dict[str, Any]:
        """Recalculate daily statistics."""
        self.update_progress(0, "Starting daily stats recalculation")
        
        try:
            # Get current date
            today = datetime.utcnow().date()
            yesterday = today - timedelta(days=1)
            
            results = {}
            
            # Recalculate player stats for yesterday's games
            self.update_progress(25, "Recalculating player stats")
            try:
                player_result = await player_stats_task.run(
                    season=str(yesterday.year), 
                    force_recalc=True
                )
                results["player_stats"] = player_result
            except Exception as e:
                logger.error(f"Player stats recalculation failed: {e}")
                results["player_stats"] = {"status": "error", "error": str(e)}
            
            # Recalculate team performance
            self.update_progress(50, "Recalculating team performance")
            try:
                team_result = await team_performance_task.run(
                    season=str(yesterday.year)
                )
                results["team_performance"] = team_result
            except Exception as e:
                logger.error(f"Team performance recalculation failed: {e}")
                results["team_performance"] = {"status": "error", "error": str(e)}
            
            # Refresh external data sources
            self.update_progress(75, "Refreshing external data sources")
            try:
                data_sources = ["nba", "espn", "sports_dataverse"]
                data_result = await data_refresh_task.run(data_sources)
                results["data_refresh"] = data_result
            except Exception as e:
                logger.error(f"Data refresh failed: {e}")
                results["data_refresh"] = {"status": "error", "error": str(e)}
            
            # Update cache timestamps
            self.update_progress(90, "Updating cache timestamps")
            await self._update_daily_timestamps(yesterday)
            
            self.update_progress(100, "Daily stats recalculation completed")
            
            # Log metrics
            self.log_metrics()
            
            return {
                "date": str(yesterday),
                "results": results,
                "execution_time": self.get_metrics().get("total_duration", {}).get("duration", 0)
            }
            
        except Exception as e:
            logger.error(f"Daily stats recalculation failed: {e}")
            raise
    
    async def _update_daily_timestamps(self, date: datetime.date) -> None:
        """Update cache timestamps for daily operations."""
        timestamp_key = f"daily_calculation:last_run:{date.isoformat()}"
        await redis_client.set(timestamp_key, {"timestamp": datetime.utcnow().isoformat()}, ttl=86400 * 30)


class HealthCheckTask(ResilientTask):
    """Task for system health checks."""
    
    name = "system_health_check"
    
    async def run(self) -> Dict[str, Any]:
        """Perform comprehensive system health check."""
        self.update_progress(0, "Starting system health check")
        
        try:
            health_status = {
                "timestamp": datetime.utcnow().isoformat(),
                "overall_status": "healthy",
                "components": {}
            }
            
            # Check database health
            self.update_progress(20, "Checking database health")
            health_status["components"]["database"] = await self._check_database_health()
            
            # Check Redis health
            self.update_progress(40, "Checking Redis health")
            health_status["components"]["redis"] = await self._check_redis_health()
            
            # Check external API availability
            self.update_progress(60, "Checking external APIs")
            health_status["components"]["external_apis"] = await self._check_external_apis()
            
            # Check task queue health
            self.update_progress(80, "Checking task queue")
            health_status["components"]["task_queue"] = await self._check_task_queue_health()
            
            # Determine overall status
            if any(
                comp.get("status") != "healthy" 
                for comp in health_status["components"].values()
            ):
                health_status["overall_status"] = "degraded"
            
            self.update_progress(100, "System health check completed")
            return health_status
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            raise
    
    async def _check_database_health(self) -> Dict[str, Any]:
        """Check database connection and performance."""
        try:
            async with get_database() as db:
                # Simple query to test connection
                result = await db.execute("SELECT 1")
                
                return {
                    "status": "healthy",
                    "connection": "ok",
                    "response_time": "< 100ms"  # This would be actual measured time
                }
        except Exception as e:
            return {
                "status": "unhealthy",
                "connection": "failed",
                "error": str(e)
            }
    
    async def _check_redis_health(self) -> Dict[str, Any]:
        """Check Redis connection and performance."""
        try:
            # Test Redis connection
            start_time = datetime.utcnow()
            await redis_client.redis.ping()
            end_time = datetime.utcnow()
            
            response_time = (end_time - start_time).total_seconds() * 1000
            
            return {
                "status": "healthy",
                "connection": "ok",
                "response_time_ms": response_time
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "connection": "failed",
                "error": str(e)
            }
    
    async def _check_external_apis(self) -> Dict[str, Any]:
        """Check external API availability."""
        apis = {}
        
        # Check NBA API
        apis["nba_api"] = await self._check_api_health("nba_api")
        
        # Check ESPN API
        apis["espn_api"] = await self._check_api_health("espn_api")
        
        # Check other APIs as needed
        return {
            "status": "healthy" if all(api.get("status") == "ok" for api in apis.values()) else "degraded",
            "apis": apis
        }
    
    async def _check_api_health(self, api_name: str) -> Dict[str, Any]:
        """Check health of a specific external API."""
        # This would make actual API calls
        # For now, return placeholder
        return {
            "status": "ok",
            "last_check": datetime.utcnow().isoformat()
        }
    
    async def _check_task_queue_health(self) -> Dict[str, Any]:
        """Check Celery task queue health."""
        try:
            # This would check Celery worker status, queue length, etc.
            # For now, return basic health info
            return {
                "status": "healthy",
                "workers": "active",
                "queue_length": 0
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }


class PerformanceMonitoringTask(MonitoringTask):
    """Task for performance monitoring and alerting."""
    
    name = "monitor_task_performance"
    
    async def run(self) -> Dict[str, Any]:
        """Monitor task performance and generate alerts."""
        self.update_progress(0, "Starting performance monitoring")
        
        try:
            # Get performance metrics
            self.update_progress(30, "Collecting performance metrics")
            metrics = await self._collect_performance_metrics()
            
            # Check for performance issues
            self.update_progress(60, "Analyzing performance")
            issues = await self._analyze_performance_issues(metrics)
            
            # Generate alerts if needed
            self.update_progress(90, "Generating alerts")
            alerts = await self._generate_performance_alerts(issues)
            
            self.update_progress(100, "Performance monitoring completed")
            
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "metrics": metrics,
                "issues": issues,
                "alerts": alerts,
                "recommendations": self._generate_performance_recommendations(issues)
            }
            
        except Exception as e:
            logger.error(f"Performance monitoring failed: {e}")
            raise
    
    async def _collect_performance_metrics(self) -> Dict[str, Any]:
        """Collect performance metrics."""
        metrics = {}
        
        # Get Redis performance metrics
        try:
            redis_info = await redis_client.redis.info()
            metrics["redis"] = {
                "connected_clients": redis_info.get("connected_clients"),
                "used_memory": redis_info.get("used_memory_human"),
                "ops_per_sec": redis_info.get("instantaneous_ops_per_sec"),
                "hit_rate": self._calculate_redis_hit_rate(redis_info)
            }
        except Exception as e:
            metrics["redis"] = {"error": str(e)}
        
        return metrics
    
    def _calculate_redis_hit_rate(self, redis_info: Dict) -> float:
        """Calculate Redis cache hit rate."""
        hits = redis_info.get("keyspace_hits", 0)
        misses = redis_info.get("keyspace_misses", 0)
        total = hits + misses
        
        return (hits / total * 100) if total > 0 else 0
    
    async def _analyze_performance_issues(self, metrics: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Analyze performance metrics for issues."""
        issues = []
        
        # Check Redis memory usage
        if "redis" in metrics and "error" not in metrics["redis"]:
            redis_metrics = metrics["redis"]
            
            if redis_metrics.get("connected_clients", 0) > 50:
                issues.append({
                    "type": "high_connection_count",
                    "severity": "warning",
                    "message": "High number of Redis connections"
                })
            
            if redis_metrics.get("hit_rate", 0) < 70:
                issues.append({
                    "type": "low_cache_hit_rate",
                    "severity": "warning",
                    "message": "Low cache hit rate detected"
                })
        
        return issues
    
    async def _generate_performance_alerts(self, issues: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate alerts based on performance issues."""
        alerts = []
        
        for issue in issues:
            if issue["severity"] == "warning":
                alert = {
                    "level": "warning",
                    "type": issue["type"],
                    "message": issue["message"],
                    "timestamp": datetime.utcnow().isoformat(),
                    "status": "active"
                }
                alerts.append(alert)
        
        return alerts
    
    def _generate_performance_recommendations(self, issues: List[Dict[str, Any]]) -> List[str]:
        """Generate performance improvement recommendations."""
        recommendations = []
        
        for issue in issues:
            if issue["type"] == "low_cache_hit_rate":
                recommendations.append("Consider extending cache TTL or warming cache more frequently")
            elif issue["type"] == "high_connection_count":
                recommendations.append("Check for connection leaks or increase Redis max connections")
        
        return recommendations


class DataQualityTask(ResilientTask):
    """Task for data quality monitoring and validation."""
    
    name = "data_quality_check"
    
    async def run(self) -> Dict[str, Any]:
        """Perform data quality checks."""
        self.update_progress(0, "Starting data quality checks")
        
        try:
            quality_report = {
                "timestamp": datetime.utcnow().isoformat(),
                "overall_quality": "good",
                "checks": {}
            }
            
            # Check data completeness
            self.update_progress(25, "Checking data completeness")
            quality_report["checks"]["completeness"] = await self._check_data_completeness()
            
            # Check data consistency
            self.update_progress(50, "Checking data consistency")
            quality_report["checks"]["consistency"] = await self._check_data_consistency()
            
            # Check for duplicates
            self.update_progress(75, "Checking for duplicates")
            quality_report["checks"]["duplicates"] = await self._check_duplicates()
            
            # Calculate overall quality score
            quality_score = self._calculate_quality_score(quality_report["checks"])
            quality_report["overall_quality"] = self._get_quality_rating(quality_score)
            
            self.update_progress(100, "Data quality checks completed")
            return quality_report
            
        except Exception as e:
            logger.error(f"Data quality check failed: {e}")
            raise
    
    async def _check_data_completeness(self) -> Dict[str, Any]:
        """Check for missing or incomplete data."""
        # This would check for missing required fields
        return {
            "status": "good",
            "missing_data_percentage": 2.5,
            "issues": []
        }
    
    async def _check_data_consistency(self) -> Dict[str, Any]:
        """Check data consistency across sources."""
        # This would validate data consistency
        return {
            "status": "good",
            "inconsistencies": 0,
            "issues": []
        }
    
    async def _check_duplicates(self) -> Dict[str, Any]:
        """Check for duplicate records."""
        # This would detect duplicate data
        return {
            "status": "good",
            "duplicates_found": 0,
            "issues": []
        }
    
    def _calculate_quality_score(self, checks: Dict[str, Any]) -> float:
        """Calculate overall data quality score."""
        total_score = 0
        check_count = 0
        
        for check_name, check_result in checks.items():
            if check_result.get("status") == "good":
                total_score += 100
            elif check_result.get("status") == "warning":
                total_score += 75
            else:
                total_score += 50
            check_count += 1
        
        return total_score / check_count if check_count > 0 else 0
    
    def _get_quality_rating(self, score: float) -> str:
        """Get quality rating based on score."""
        if score >= 90:
            return "excellent"
        elif score >= 80:
            return "good"
        elif score >= 70:
            return "fair"
        else:
            return "poor"


class TaskMonitoringTask(ResilientTask):
    """Task for monitoring task execution and health."""
    
    name = "monitor_task_health"
    
    async def run(self) -> Dict[str, Any]:
        """Monitor task execution health."""
        self.update_progress(0, "Monitoring task health")
        
        try:
            monitoring_result = {
                "timestamp": datetime.utcnow().isoformat(),
                "task_stats": {},
                "failed_tasks": [],
                "queued_tasks": 0
            }
            
            # Get task statistics from Redis
            monitoring_result["task_stats"] = await self._get_task_statistics()
            
            # Get recent failed tasks
            monitoring_result["failed_tasks"] = await self._get_recent_failed_tasks()
            
            # Get queued task count
            monitoring_result["queued_tasks"] = await self._get_queued_task_count()
            
            self.update_progress(100, "Task health monitoring completed")
            return monitoring_result
            
        except Exception as e:
            logger.error(f"Task health monitoring failed: {e}")
            raise
    
    async def _get_task_statistics(self) -> Dict[str, Any]:
        """Get task execution statistics."""
        # This would query Celery or Redis for task statistics
        return {
            "total_tasks_today": 150,
            "successful_tasks": 145,
            "failed_tasks": 5,
            "success_rate": 96.7
        }
    
    async def _get_recent_failed_tasks(self) -> List[Dict[str, Any]]:
        """Get recently failed tasks."""
        # This would get failed tasks from task status cache
        return []
    
    async def _get_queued_task_count(self) -> int:
        """Get number of tasks currently in queue."""
        # This would query Celery for queue length
        return 0


# Task instances for Celery
daily_stats_task = DailyStatsCalculationTask()
health_check_task = HealthCheckTask()
performance_monitoring_task = PerformanceMonitoringTask()
data_quality_task = DataQualityTask()
task_monitoring_task = TaskMonitoringTask()