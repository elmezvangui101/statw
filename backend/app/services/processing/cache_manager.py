"""Advanced caching layer with intelligent invalidation strategies."""
import logging
from typing import Any, Dict, List, Optional, Callable, Union
from datetime import datetime, timedelta
from enum import Enum
from app.core.redis import redis_client
from app.core.config import settings

logger = logging.getLogger(__name__)


class CacheStrategy(Enum):
    """Cache invalidation strategies."""
    WRITE_THROUGH = "write_through"
    WRITE_BEHIND = "write_behind"
    CACHE_ASIDE = "cache_aside"
    WRITE_AROUND = "write_around"


class CacheLevel(Enum):
    """Cache hierarchy levels."""
    L1_MEMORY = "l1_memory"
    L2_REDIS = "l2_redis"
    L3_DATABASE = "l3_database"


class CacheManager:
    """Advanced cache manager with intelligent invalidation."""
    
    def __init__(self):
        self.strategies = {}
        self.dependencies = {}
        self.watchers = {}
        self.metrics = {
            "hits": 0,
            "misses": 0,
            "invalidations": 0,
            "writes": 0
        }
    
    def register_strategy(self, key: str, strategy: CacheStrategy) -> None:
        """Register cache strategy for a key pattern."""
        self.strategies[key] = strategy
    
    def add_dependency(self, parent_key: str, child_keys: List[str]) -> None:
        """Add dependency relationship between cache keys."""
        if parent_key not in self.dependencies:
            self.dependencies[parent_key] = []
        self.dependencies[parent_key].extend(child_keys)
    
    def add_cache_watcher(self, key_pattern: str, callback: Callable) -> None:
        """Add a watcher for cache changes."""
        if key_pattern not in self.watchers:
            self.watchers[key_pattern] = []
        self.watchers[key_pattern].append(callback)
    
    async def get(
        self, 
        key: str, 
        default: Any = None,
        ttl: Optional[int] = None
    ) -> Any:
        """Get value from cache with intelligent invalidation."""
        try:
            # Check if key should be invalidated
            if await self._should_invalidate(key):
                await self._invalidate_key(key)
                self.metrics["misses"] += 1
                return default
            
            # Get from cache
            value = await redis_client.get(key)
            
            if value is not None:
                self.metrics["hits"] += 1
                return value
            else:
                self.metrics["misses"] += 1
                return default
                
        except Exception as e:
            logger.error(f"Cache get error for key {key}: {e}")
            return default
    
    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        invalidate_dependencies: bool = True
    ) -> bool:
        """Set value in cache with intelligent invalidation."""
        try:
            # Use default TTL if not specified
            if ttl is None:
                ttl = self._get_default_ttl(key)
            
            # Set in cache
            success = await redis_client.set(key, value, ttl)
            
            if success:
                self.metrics["writes"] += 1
                
                # Invalidate dependent keys if configured
                if invalidate_dependencies:
                    await self._invalidate_dependencies(key)
                
                # Notify watchers
                await self._notify_watchers(key, "set", value)
            
            return success
            
        except Exception as e:
            logger.error(f"Cache set error for key {key}: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache."""
        try:
            success = await redis_client.delete(key)
            if success:
                self.metrics["invalidations"] += 1
                
                # Invalidate dependencies
                await self._invalidate_dependencies(key)
                
                # Notify watchers
                await self._notify_watchers(key, "delete", None)
            
            return success
            
        except Exception as e:
            logger.error(f"Cache delete error for key {key}: {e}")
            return False
    
    async def delete_pattern(self, pattern: str) -> int:
        """Delete all keys matching pattern."""
        try:
            count = await redis_client.delete_pattern(pattern)
            self.metrics["invalidations"] += count
            
            # Notify watchers for deleted keys
            keys = await redis_client.redis.keys(pattern) if redis_client.redis else []
            for key in keys:
                await self._notify_watchers(key, "delete", None)
            
            return count
            
        except Exception as e:
            logger.error(f"Cache delete pattern error for {pattern}: {e}")
            return 0
    
    async def _should_invalidate(self, key: str) -> bool:
        """Check if key should be invalidated."""
        try:
            # Check if key has a timestamp and TTL
            timestamp_key = f"{key}:_timestamp"
            timestamp = await redis_client.get(timestamp_key)
            
            if timestamp:
                # Check if key is stale
                last_update = datetime.fromisoformat(timestamp)
                ttl = self._get_default_ttl(key)
                expiry_time = last_update + timedelta(seconds=ttl)
                
                if datetime.utcnow() > expiry_time:
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking invalidation for key {key}: {e}")
            return False
    
    async def _invalidate_key(self, key: str) -> None:
        """Invalidate a specific key."""
        await redis_client.delete(key)
        timestamp_key = f"{key}:_timestamp"
        await redis_client.delete(timestamp_key)
    
    async def _invalidate_dependencies(self, parent_key: str) -> None:
        """Invalidate dependent cache keys."""
        if parent_key in self.dependencies:
            dependent_keys = self.dependencies[parent_key]
            
            for dep_key in dependent_keys:
                await self._invalidate_key(dep_key)
                
                # Recursively invalidate dependencies
                await self._invalidate_dependencies(dep_key)
    
    async def _notify_watchers(self, key: str, action: str, value: Any) -> None:
        """Notify watchers of cache changes."""
        for pattern, callbacks in self.watchers.items():
            # Simple pattern matching (can be enhanced)
            if "*" in pattern:
                if self._matches_pattern(key, pattern):
                    for callback in callbacks:
                        try:
                            if callback:
                                await callback(key, action, value)
                        except Exception as e:
                            logger.error(f"Cache watcher callback error: {e}")
            else:
                if pattern in key:
                    for callback in callbacks:
                        try:
                            if callback:
                                await callback(key, action, value)
                        except Exception as e:
                            logger.error(f"Cache watcher callback error: {e}")
    
    def _matches_pattern(self, key: str, pattern: str) -> bool:
        """Simple pattern matching."""
        # Convert glob pattern to regex
        regex_pattern = pattern.replace("*", ".*")
        import re
        return bool(re.match(f"^{regex_pattern}$", key))
    
    def _get_default_ttl(self, key: str) -> int:
        """Get default TTL for a cache key based on its type."""
        if "player:" in key:
            return settings.CACHE_TTL_PLAYERS
        elif "team:" in key:
            return settings.CACHE_TTL_TEAMS
        elif "game:" in key:
            return settings.CACHE_TTL_GAMES
        elif "stats:" in key:
            return settings.CACHE_TTL_STATS
        elif "live:" in key:
            return settings.CACHE_TTL_LIVE
        else:
            return 300  # 5 minutes default
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get cache performance metrics."""
        total_requests = self.metrics["hits"] + self.metrics["misses"]
        hit_rate = (self.metrics["hits"] / total_requests * 100) if total_requests > 0 else 0
        
        return {
            **self.metrics,
            "total_requests": total_requests,
            "hit_rate_percentage": round(hit_rate, 2)
        }
    
    async def warm_cache(self, keys: List[str]) -> Dict[str, Any]:
        """Warm up cache with specified keys."""
        results = {"warmed": 0, "failed": 0}
        
        for key in keys:
            try:
                # This would implement actual cache warming logic
                # For now, just increment counters
                results["warmed"] += 1
            except Exception as e:
                logger.error(f"Failed to warm cache for key {key}: {e}")
                results["failed"] += 1
        
        return results


class CacheDecorator:
    """Decorator for automatic caching with intelligent invalidation."""
    
    def __init__(self, key_prefix: str, ttl: Optional[int] = None):
        self.key_prefix = key_prefix
        self.ttl = ttl
        self.cache_manager = CacheManager()
    
    def __call__(self, func: Callable) -> Callable:
        """Decorator factory."""
        
        async def wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = self._generate_cache_key(func.__name__, args, kwargs)
            
            # Try to get from cache
            cached_result = await self.cache_manager.get(cache_key)
            
            if cached_result is not None:
                return cached_result
            
            # Execute function
            result = await func(*args, **kwargs)
            
            # Store in cache
            await self.cache_manager.set(cache_key, result, self.ttl)
            
            return result
        
        return wrapper
    
    def _generate_cache_key(self, func_name: str, args: tuple, kwargs: dict) -> str:
        """Generate cache key from function name and arguments."""
        args_str = "_".join(str(arg) for arg in args)
        kwargs_str = "_".join(f"{k}_{v}" for k, v in sorted(kwargs.items()))
        
        return f"{self.key_prefix}:{func_name}:{args_str}:{kwargs_str}"


class SmartCacheInvalidator:
    """Smart cache invalidator with dependency tracking."""
    
    def __init__(self):
        self.dependency_graph = {}
        self.invalidation_rules = []
    
    def add_dependency_rule(self, parent_pattern: str, child_patterns: List[str]) -> None:
        """Add rule for cache invalidation dependencies."""
        self.dependency_graph[parent_pattern] = child_patterns
    
    async def invalidate_on_change(
        self, 
        changed_key: str, 
        change_type: str = "update"
    ) -> List[str]:
        """Invalidate cache keys when related data changes."""
        invalidated_keys = []
        
        # Find all patterns that should be invalidated
        for parent_pattern, child_patterns in self.dependency_graph.items():
            if self._matches_pattern(changed_key, parent_pattern):
                # Invalidate child patterns
                for child_pattern in child_patterns:
                    if "*" in child_pattern:
                        # Pattern matching
                        keys = await redis_client.redis.keys(child_pattern) if redis_client.redis else []
                        for key in keys:
                            await redis_client.delete(key)
                            invalidated_keys.append(key)
                    else:
                        # Exact key
                        await redis_client.delete(child_pattern)
                        invalidated_keys.append(child_pattern)
        
        return invalidated_keys
    
    def _matches_pattern(self, key: str, pattern: str) -> bool:
        """Check if key matches pattern."""
        import re
        regex_pattern = pattern.replace("*", ".*")
        return bool(re.match(f"^{regex_pattern}$", key))


# Global cache manager instance
cache_manager = CacheManager()
smart_invalidator = SmartCacheInvalidator()

# Setup default cache strategies and dependencies
def setup_cache_dependencies():
    """Setup default cache dependency relationships."""
    
    # Player stats depend on player data
    smart_invalidator.add_dependency_rule(
        "player:*",
        ["player_stats:*", "player_advanced_stats:*"]
    )
    
    # Team performance depends on team and player data
    smart_invalidator.add_dependency_rule(
        "team:*",
        ["team_performance:*", "team_stats:*"]
    )
    
    # Game data affects player and team stats
    smart_invalidator.add_dependency_rule(
        "game:*",
        ["player_stats:*", "team_performance:*", "fantasy_optimization:*"]
    )
    
    # Stats updates invalidate related caches
    smart_invalidator.add_dependency_rule(
        "stats:*",
        ["fantasy_optimization:*", "player_rankings:*"]
    )

# Setup on import
setup_cache_dependencies()


# Convenience decorators and functions
def cached(key_prefix: str, ttl: Optional[int] = None):
    """Decorator for automatic caching."""
    return CacheDecorator(key_prefix, ttl)


async def smart_invalidate(changed_key: str, change_type: str = "update") -> List[str]:
    """Convenience function for smart cache invalidation."""
    return await smart_invalidator.invalidate_on_change(changed_key, change_type)


async def get_cache_metrics() -> Dict[str, Any]:
    """Get cache performance metrics."""
    return cache_manager.get_metrics()


async def warm_critical_cache():
    """Warm up critical cache data."""
    critical_keys = [
        "player:top_performers",
        "team:top_teams",
        "game:upcoming_games",
        "stats:league_leaders"
    ]
    
    return await cache_manager.warm_cache(critical_keys)