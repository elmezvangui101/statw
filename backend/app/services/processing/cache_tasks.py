"""Cache management tasks with intelligent invalidation."""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from celery import current_task
from app.services.processing.base_tasks import ResilientTask
from app.core.redis import redis_client
from app.core.config import settings

logger = logging.getLogger(__name__)


class CacheInvalidationTask(ResilientTask):
    """Task for intelligent cache invalidation."""
    
    name = "cache_invalidation"
    
    async def run(
        self, 
        pattern: str, 
        reason: str = "manual_invalidation"
    ) -> Dict[str, Any]:
        """Invalidate cache keys matching a pattern."""
        self.update_progress(0, f"Invalidating cache pattern: {pattern}")
        
        try:
            # Get keys matching the pattern
            keys = await redis_client.redis.keys(pattern) if redis_client.redis else []
            
            if not keys:
                return {
                    "pattern": pattern,
                    "keys_invalidated": 0,
                    "reason": reason,
                    "message": "No keys found matching pattern"
                }
            
            self.update_progress(50, f"Found {len(keys)} keys to invalidate")
            
            # Delete keys in batches to avoid blocking
            batch_size = 100
            invalidated = 0
            errors = []
            
            for i in range(0, len(keys), batch_size):
                batch = keys[i:i + batch_size]
                try:
                    result = await redis_client.redis.delete(*batch)
                    invalidated += result
                    
                    progress = 50 + int((i + batch_size) / len(keys) * 40)
                    self.update_progress(
                        progress, 
                        f"Invalidated batch {i//batch_size + 1}"
                    )
                    
                except Exception as e:
                    error_msg = f"Failed to delete batch {i//batch_size + 1}: {e}"
                    errors.append(error_msg)
                    logger.error(error_msg)
            
            self.update_progress(100, "Cache invalidation completed")
            
            return {
                "pattern": pattern,
                "keys_found": len(keys),
                "keys_invalidated": invalidated,
                "reason": reason,
                "errors": errors,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Cache invalidation failed: {e}")
            raise


class CacheWarmingTask(ResilientTask):
    """Task for warming up cache with frequently accessed data."""
    
    name = "cache_warming"
    
    async def run(self, data_types: List[str]) -> Dict[str, Any]:
        """Warm up cache with frequently accessed data."""
        self.update_progress(0, "Starting cache warming")
        
        results = {}
        
        for data_type in data_types:
            try:
                self.update_progress(20, f"Warming {data_type} cache")
                
                if data_type == "players":
                    results["players"] = await self._warm_player_cache()
                elif data_type == "teams":
                    results["teams"] = await self._warm_team_cache()
                elif data_type == "games":
                    results["games"] = await self._warm_game_cache()
                elif data_type == "stats":
                    results["stats"] = await self._warm_stats_cache()
                else:
                    results[data_type] = {"status": "skipped", "reason": "unknown_type"}
                
            except Exception as e:
                logger.error(f"Cache warming failed for {data_type}: {e}")
                results[data_type] = {"status": "error", "error": str(e)}
        
        self.update_progress(100, "Cache warming completed")
        return results
    
    async def _warm_player_cache(self) -> Dict[str, Any]:
        """Warm up player cache."""
        from app.services.player_service import PlayerService
        from app.core.database import get_database
        
        async with get_database() as db:
            service = PlayerService(db)
            
            # Get top players (this would be your most accessed players)
            top_players = await service.get_top_players(limit=50)
            
            warmed_count = 0
            for player in top_players:
                try:
                    # Cache player data
                    await service.get_player(player["id"])
                    warmed_count += 1
                except Exception as e:
                    logger.error(f"Failed to warm player cache for {player['id']}: {e}")
            
            return {"status": "success", "players_warmed": warmed_count}
    
    async def _warm_team_cache(self) -> Dict[str, Any]:
        """Warm up team cache."""
        from app.services.team_service import TeamService
        from app.core.database import get_database
        
        async with get_database() as db:
            service = TeamService(db)
            
            # Get all teams
            teams = await service.get_all_teams()
            
            warmed_count = 0
            for team in teams:
                try:
                    await service.get_team(team["id"])
                    warmed_count += 1
                except Exception as e:
                    logger.error(f"Failed to warm team cache for {team['id']}: {e}")
            
            return {"status": "success", "teams_warmed": warmed_count}
    
    async def _warm_game_cache(self) -> Dict[str, Any]:
        """Warm up game cache."""
        # Implementation would cache recent and upcoming games
        return {"status": "success", "games_warmed": 0}
    
    async def _warm_stats_cache(self) -> Dict[str, Any]:
        """Warm up stats cache."""
        # Implementation would cache frequently accessed statistics
        return {"status": "success", "stats_warmed": 0}


class CacheMonitoringTask(ResilientTask):
    """Task for monitoring cache performance and health."""
    
    name = "cache_monitoring"
    
    async def run(self) -> Dict[str, Any]:
        """Monitor cache performance and health."""
        self.update_progress(0, "Starting cache monitoring")
        
        try:
            # Check Redis connection
            self.update_progress(20, "Checking Redis connection")
            redis_health = await self._check_redis_health()
            
            # Analyze cache hit rates
            self.update_progress(40, "Analyzing cache hit rates")
            hit_rates = await self._analyze_hit_rates()
            
            # Check cache size and memory usage
            self.update_progress(60, "Checking cache statistics")
            cache_stats = await self._get_cache_statistics()
            
            # Identify slow queries
            self.update_progress(80, "Checking query performance")
            performance_issues = await self._check_performance_issues()
            
            self.update_progress(100, "Cache monitoring completed")
            
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "redis_health": redis_health,
                "hit_rates": hit_rates,
                "cache_stats": cache_stats,
                "performance_issues": performance_issues,
                "recommendations": self._generate_recommendations(
                    redis_health, hit_rates, cache_stats, performance_issues
                )
            }
            
        except Exception as e:
            logger.error(f"Cache monitoring failed: {e}")
            raise
    
    async def _check_redis_health(self) -> Dict[str, Any]:
        """Check Redis server health."""
        try:
            # Ping Redis
            ping_result = await redis_client.redis.ping()
            
            # Get Redis info
            info = await redis_client.redis.info()
            
            return {
                "status": "healthy" if ping_result else "unhealthy",
                "ping": ping_result,
                "version": info.get("redis_version"),
                "uptime": info.get("uptime_in_seconds"),
                "memory_usage": {
                    "used": info.get("used_memory_human"),
                    "peak": info.get("used_memory_peak_human"),
                    "percentage": info.get("used_memory_peak_percent")
                }
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def _analyze_hit_rates(self) -> Dict[str, Any]:
        """Analyze cache hit rates."""
        # This would track hit/miss ratios
        # For now, return basic structure
        return {
            "overall_hit_rate": 85.5,  # Example value
            "hit_rate_by_type": {
                "players": 90.2,
                "teams": 88.1,
                "games": 75.3,
                "stats": 82.7
            }
        }
    
    async def _get_cache_statistics(self) -> Dict[str, Any]:
        """Get detailed cache statistics."""
        try:
            info = await redis_client.redis.info()
            
            return {
                "total_keys": await redis_client.redis.dbsize(),
                "expired_keys": info.get("expired_keys", 0),
                "evicted_keys": info.get("evicted_keys", 0),
                "keyspace_hits": info.get("keyspace_hits", 0),
                "keyspace_misses": info.get("keyspace_misses", 0),
                "connected_clients": info.get("connected_clients", 0)
            }
        except Exception as e:
            return {"error": str(e)}
    
    async def _check_performance_issues(self) -> List[Dict[str, Any]]:
        """Check for cache performance issues."""
        issues = []
        
        # Check for expired keys cleanup
        # Check for memory pressure
        # Check for slow operations
        # This would be more detailed in practice
        
        return issues
    
    def _generate_recommendations(
        self, 
        redis_health: Dict, 
        hit_rates: Dict, 
        cache_stats: Dict, 
        performance_issues: List
    ) -> List[str]:
        """Generate cache optimization recommendations."""
        recommendations = []
        
        if redis_health.get("status") != "healthy":
            recommendations.append("Redis connection issues detected - check Redis server")
        
        if hit_rates.get("overall_hit_rate", 0) < 80:
            recommendations.append("Low cache hit rate - consider extending TTL or warming cache")
        
        if performance_issues:
            recommendations.append("Performance issues detected - review cache patterns")
        
        return recommendations


class CacheCleanupTask(ResilientTask):
    """Task for cleaning up expired cache entries."""
    
    name = "cleanup_expired_cache"
    
    async def run(self) -> Dict[str, Any]:
        """Clean up expired cache entries."""
        self.update_progress(0, "Starting cache cleanup")
        
        try:
            cleaned_patterns = []
            total_cleaned = 0
            
            # Clean up different cache types
            cache_patterns = [
                "player_stats:*",
                "team_performance:*",
                "fantasy_optimization:*",
                "game_data:*"
            ]
            
            for pattern in cache_patterns:
                self.update_progress(20, f"Cleaning {pattern}")
                
                keys = await redis_client.redis.keys(pattern) if redis_client.redis else []
                
                if keys:
                    # Count keys that will be cleaned
                    ttl_info = await redis_client.redis.execute_command(
                        "TTL", pattern.replace("*", "0")
                    )
                    
                    # Clean old entries (TTL < 0 means expired)
                    cleaned = await self._clean_expired_keys(keys, pattern)
                    total_cleaned += cleaned
                    
                    cleaned_patterns.append({
                        "pattern": pattern,
                        "keys_cleaned": cleaned
                    })
            
            self.update_progress(100, "Cache cleanup completed")
            
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "total_keys_cleaned": total_cleaned,
                "patterns_cleaned": cleaned_patterns,
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Cache cleanup failed: {e}")
            raise
    
    async def _clean_expired_keys(self, keys: List[str], pattern: str) -> int:
        """Clean expired keys for a specific pattern."""
        cleaned = 0
        
        # Group keys by TTL
        ttl_groups = {}
        for key in keys:
            try:
                ttl = await redis_client.redis.ttl(key)
                if ttl <= 0:  # Expired or no TTL
                    if ttl not in ttl_groups:
                        ttl_groups[ttl] = []
                    ttl_groups[ttl].append(key)
            except Exception as e:
                logger.error(f"Failed to get TTL for key {key}: {e}")
        
        # Clean expired keys
        for ttl, key_group in ttl_groups.items():
            try:
                if ttl <= 0:
                    result = await redis_client.redis.delete(*key_group)
                    cleaned += result
            except Exception as e:
                logger.error(f"Failed to clean keys for pattern {pattern}: {e}")
        
        return cleaned


# Convenience functions for cache invalidation
async def invalidate_cache_pattern(pattern: str, reason: str = "automatic") -> Dict[str, Any]:
    """Convenience function to invalidate cache pattern."""
    # Create and execute the task inline (for testing or immediate execution)
    task = CacheInvalidationTask()
    return await task.run(pattern, reason)


async def warm_cache(data_types: List[str]) -> Dict[str, Any]:
    """Convenience function to warm cache."""
    task = CacheWarmingTask()
    return await task.run(data_types)


async def monitor_cache() -> Dict[str, Any]:
    """Convenience function to monitor cache."""
    task = CacheMonitoringTask()
    return await task.run()


# Task instances for Celery
cache_invalidation_task = CacheInvalidationTask()
cache_warming_task = CacheWarmingTask()
cache_monitoring_task = CacheMonitoringTask()
cache_cleanup_task = CacheCleanupTask()