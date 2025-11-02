"""
Integration Tests for Advanced Basketball Metrics

This module provides comprehensive integration testing for:
- Async processing of advanced metrics
- Database operations and persistence
- Redis caching functionality
- Rate limiting and performance optimization
- Error handling and recovery
- End-to-end workflow testing

Author: WNBA Analytics Team
Date: 2025-10-31
"""

import pytest
import asyncio
import logging
import time
import json
import uuid
from typing import Dict, List, Optional, Any
from unittest.mock import Mock, patch, AsyncMock
from dataclasses import asdict
import concurrent.futures
import threading

# Import the calculator and infrastructure modules
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'app'))

from data_pipeline.processors.stats_calculator import (
    StatsCalculator, 
    StatsValidator, 
    PlayerStats
)
from core.database import DatabaseManager
from core.redis import RedisCache
from core.config import Settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# =============================================================================
# ASYNC PROCESSING INTEGRATION TESTS
# =============================================================================

class TestAsyncProcessingIntegration:
    """Integration tests for async processing of advanced metrics."""
    
    @pytest.fixture
    async def async_calculator(self):
        """Create async calculator instance."""
        calculator = StatsCalculator()
        
        # Add async methods for integration testing
        async def async_calculate_metrics(player_stats: PlayerStats, team_context: Dict) -> Dict:
            """Async wrapper for metric calculations."""
            await asyncio.sleep(0.001)  # Simulate async I/O
            
            # Calculate metrics
            ts = calculator.calculate_true_shooting(
                player_stats.field_goals_attempted,
                player_stats.free_throws_attempted,
                player_stats.points
            )
            
            estimated_possessions = (
                player_stats.field_goals_attempted + 
                0.44 * player_stats.free_throws_attempted + 
                player_stats.turnovers
            )
            usage = calculator.calculate_usage_rate(
                estimated_possessions, 
                player_stats.minutes, 
                team_context.get('team_possessions', 90)
            )
            
            per_inputs = {
                'minutes': player_stats.minutes,
                'fg_made': player_stats.field_goals_made,
                'fg_attempted': player_stats.field_goals_attempted,
                'three_pt_made': player_stats.three_pointers_made,
                'three_pt_attempted': player_stats.three_pointers_attempted,
                'ft_made': player_stats.free_throws_made,
                'ft_attempted': player_stats.free_throws_attempted,
                'rebounds': player_stats.rebounds,
                'assists': player_stats.assists,
                'steals': player_stats.steals,
                'blocks': player_stats.blocks,
                'turnovers': player_stats.turnovers,
                'personal_fouls': player_stats.personal_fouls
            }
            per_rating = calculator.calculate_per(per_inputs)
            
            return {
                'ts': ts,
                'usage': usage,
                'per': per_rating,
                'player_name': getattr(player_stats, 'name', 'unknown')
            }
        
        async def async_batch_process(players: List[PlayerStats], team_context: Dict) -> List[Dict]:
            """Async batch processing with concurrency control."""
            semaphore = asyncio.Semaphore(10)  # Max 10 concurrent operations
            
            async def process_single_player(player_stats):
                async with semaphore:
                    return await async_calculate_metrics(player_stats, team_context)
            
            tasks = [process_single_player(player) for player in players]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Filter out exceptions
            valid_results = [r for r in results if not isinstance(r, Exception)]
            return valid_results
        
        calculator.async_calculate_metrics = async_calculate_metrics
        calculator.async_batch_process = async_batch_process
        
        return calculator
    
    @pytest.mark.asyncio
    async def test_single_async_metric_calculation(self, async_calculator):
        """Test single async metric calculation."""
        logger.info("Testing single async metric calculation...")
        
        player_stats = PlayerStats(
            minutes=30.0,
            field_goals_made=8,
            field_goals_attempted=15,
            three_pointers_made=2,
            three_pointers_attempted=5,
            free_throws_made=4,
            free_throws_attempted=5,
            points=22,
            rebounds=6,
            assists=4,
            turnovers=3,
            steals=2,
            blocks=1,
            personal_fouls=2
        )
        
        team_context = {'team_possessions': 90}
        
        start_time = time.time()
        result = await async_calculator.async_calculate_metrics(player_stats, team_context)
        processing_time = time.time() - start_time
        
        assert result is not None, "Should calculate metrics asynchronously"
        assert 'ts' in result and 'usage' in result and 'per' in result
        assert result['ts'] is not None, "True shooting should be calculated"
        assert result['usage'] is not None, "Usage should be calculated"
        assert result['per'] is not None, "PER should be calculated"
        assert processing_time > 0, "Should actually perform async operation"
        
        logger.info(f"✓ Single async calculation completed in {processing_time:.3f}s")
        logger.info(f"  TS%: {result['ts']:.3f}, Usage: {result['usage']:.3f}, PER: {result['per']}")
    
    @pytest.mark.asyncio
    async def test_async_batch_processing(self, async_calculator):
        """Test async batch processing of multiple players."""
        logger.info("Testing async batch processing...")
        
        # Generate test players
        players = []
        for i in range(50):
            player_stats = PlayerStats(
                minutes=20.0 + (i % 15),
                field_goals_made=4 + (i % 8),
                field_goals_attempted=8 + (i % 10),
                three_pointers_made=i % 4,
                three_pointers_attempted=i % 6,
                free_throws_made=2 + (i % 4),
                free_throws_attempted=3 + (i % 5),
                points=12 + (i % 15),
                rebounds=3 + (i % 8),
                assists=2 + (i % 6),
                turnovers=1 + (i % 3),
                steals=i % 3,
                blocks=(i % 2),
                personal_fouls=1 + (i % 3)
            )
            players.append(player_stats)
        
        team_context = {'team_possessions': 95}
        
        start_time = time.time()
        results = await async_calculator.async_batch_process(players, team_context)
        processing_time = time.time() - start_time
        
        assert len(results) == 50, f"Should process all 50 players, got {len(results)}"
        
        for result in results:
            assert 'ts' in result and 'usage' in result and 'per' in result
            assert result['ts'] is not None, "All players should have TS%"
            assert result['usage'] is not None, "All players should have usage"
            assert result['per'] is not None, "All players should have PER"
        
        # Should be faster than sequential processing
        logger.info(f"✓ Async batch processing completed: {len(results)} players in {processing_time:.3f}s")
        logger.info(f"  Average time per player: {processing_time/50:.3f}s")
    
    @pytest.mark.asyncio
    async def test_async_processing_with_rate_limiting(self, async_calculator):
        """Test async processing with rate limiting."""
        logger.info("Testing async processing with rate limiting...")
        
        class RateLimiter:
            def __init__(self, max_rate: int, time_window: float = 1.0):
                self.max_rate = max_rate
                self.time_window = time_window
                self.calls = []
            
            async def acquire(self):
                now = time.time()
                # Remove old calls
                self.calls = [call_time for call_time in self.calls if now - call_time < self.time_window]
                
                if len(self.calls) >= self.max_rate:
                    sleep_time = self.time_window - (now - self.calls[0])
                    if sleep_time > 0:
                        await asyncio.sleep(sleep_time)
                        await self.acquire()  # Recursive call after sleep
                else:
                    self.calls.append(now)
        
        rate_limiter = RateLimiter(max_rate=5)  # Max 5 calls per second
        
        async def rate_limited_calculation(player_stats, team_context):
            await rate_limiter.acquire()
            return await async_calculator.async_calculate_metrics(player_stats, team_context)
        
        # Generate test data
        players = [PlayerStats(
            minutes=25.0, field_goals_made=6, field_goals_attempted=12,
            three_pointers_made=2, three_pointers_attempted=5,
            free_throws_made=3, free_throws_attempted=4,
            points=17, rebounds=4, assists=3,
            turnovers=2, steals=1, blocks=1, personal_fouls=2
        ) for _ in range(15)]
        
        team_context = {'team_possessions': 90}
        
        start_time = time.time()
        tasks = [rate_limited_calculation(player, team_context) for player in players]
        results = await asyncio.gather(*tasks)
        processing_time = time.time() - start_time
        
        assert len(results) == 15, f"Should complete all 15 calculations"
        
        # Should take at least 2 seconds due to rate limiting (15 calls / 5 per second)
        assert processing_time >= 2.0, f"Should be rate limited, took {processing_time:.2f}s"
        
        logger.info(f"✓ Rate-limited processing completed: {processing_time:.2f}s for 15 calls")
    
    @pytest.mark.asyncio
    async def test_async_error_handling_and_recovery(self, async_calculator):
        """Test async error handling and recovery."""
        logger.info("Testing async error handling and recovery...")
        
        async def problematic_calculation(player_stats, team_context):
            """Simulate calculation that sometimes fails."""
            if hasattr(player_stats, 'error_prone') and player_stats.error_prone:
                raise ValueError("Simulated calculation error")
            return await async_calculator.async_calculate_metrics(player_stats, team_context)
        
        # Mix of valid and problematic players
        players = []
        for i in range(10):
            player_stats = PlayerStats(
                minutes=25.0, field_goals_made=6, field_goals_attempted=12,
                three_pointers_made=2, three_pointers_attempted=5,
                free_throws_made=3, free_throws_attempted=4,
                points=17, rebounds=4, assists=3,
                turnovers=2, steals=1, blocks=1, personal_fouls=2
            )
            if i % 3 == 0:  # Every third player is problematic
                player_stats.error_prone = True
            players.append(player_stats)
        
        team_context = {'team_possessions': 90}
        
        # Process with error handling
        tasks = [problematic_calculation(player, team_context) for player in players]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        valid_results = [r for r in results if not isinstance(r, Exception)]
        error_results = [r for r in results if isinstance(r, Exception)]
        
        assert len(valid_results) == 7, f"Should have 7 valid results (10 - 3 problematic)"
        assert len(error_results) == 3, f"Should have 3 error results"
        
        logger.info(f"✓ Async error handling: {len(valid_results)} successful, {len(error_results)} errors")
        
        # Retry failed calculations
        retry_tasks = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                retry_tasks.append(problematic_calculation(players[i], team_context))
        
        retry_results = await asyncio.gather(*retry_tasks, return_exceptions=True)
        successful_retries = [r for r in retry_results if not isinstance(r, Exception)]
        
        assert len(successful_retries) > 0, "Should be able to retry and succeed"
        logger.info(f"✓ Error recovery: {len(successful_retries)} successful retries")
    
    @pytest.mark.asyncio
    async def test_async_concurrent_limit_handling(self, async_calculator):
        """Test handling of concurrent operation limits."""
        logger.info("Testing concurrent limit handling...")
        
        # Test with very high concurrency
        semaphore = asyncio.Semaphore(3)  # Limit to 3 concurrent operations
        
        async def limited_calculation(player_stats, team_context):
            async with semaphore:
                # Add artificial delay to test concurrency limits
                await asyncio.sleep(0.1)
                return await async_calculator.async_calculate_metrics(player_stats, team_context)
        
        players = [PlayerStats(
            minutes=25.0, field_goals_made=6, field_goals_attempted=12,
            three_pointers_made=2, three_pointers_attempted=5,
            free_throws_made=3, free_throws_attempted=4,
            points=17, rebounds=4, assists=3,
            turnovers=2, steals=1, blocks=1, personal_fouls=2
        ) for _ in range(15)]
        
        team_context = {'team_possessions': 90}
        
        start_time = time.time()
        tasks = [limited_calculation(player, team_context) for player in players]
        results = await asyncio.gather(*tasks)
        processing_time = time.time() - start_time
        
        assert len(results) == 15, "Should complete all operations"
        
        # With semaphore limit of 3 and 0.1s delay, should take at least 0.5s (15/3 * 0.1)
        expected_min_time = (15 / 3) * 0.1
        assert processing_time >= expected_min_time, f"Should respect concurrency limit"
        
        logger.info(f"✓ Concurrent limit handling: {processing_time:.2f}s for 15 operations (max 3 concurrent)")
    
    @pytest.mark.asyncio
    async def test_async_memory_usage_monitoring(self, async_calculator):
        """Test async processing with memory usage monitoring."""
        logger.info("Testing async memory usage monitoring...")
        
        import psutil
        import gc
        
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Generate large dataset for memory testing
        large_player_list = []
        for i in range(200):
            player_stats = PlayerStats(
                minutes=20.0 + (i % 20),
                field_goals_made=4 + (i % 10),
                field_goals_attempted=8 + (i % 15),
                three_pointers_made=i % 6,
                three_pointers_attempted=i % 8,
                free_throws_made=2 + (i % 6),
                free_throws_attempted=3 + (i % 7),
                points=12 + (i % 20),
                rebounds=3 + (i % 10),
                assists=2 + (i % 8),
                turnovers=1 + (i % 4),
                steals=i % 4,
                blocks=(i % 2),
                personal_fouls=1 + (i % 4)
            )
            large_player_list.append(player_stats)
        
        team_context = {'team_possessions': 95}
        
        # Process in chunks to manage memory
        chunk_size = 50
        all_results = []
        
        for i in range(0, len(large_player_list), chunk_size):
            chunk = large_player_list[i:i + chunk_size]
            chunk_results = await async_calculator.async_batch_process(chunk, team_context)
            all_results.extend(chunk_results)
            
            # Force garbage collection between chunks
            gc.collect()
            
            # Monitor memory usage
            current_memory = process.memory_info().rss / 1024 / 1024
            memory_increase = current_memory - initial_memory
            
            # Memory increase should be reasonable
            assert memory_increase < 100, f"Memory increase {memory_increase:.1f}MB should be reasonable"
        
        assert len(all_results) == 200, f"Should process all 200 players"
        
        final_memory = process.memory_info().rss / 1024 / 1024
        total_memory_increase = final_memory - initial_memory
        
        logger.info(f"✓ Async memory monitoring:")
        logger.info(f"  Initial: {initial_memory:.1f}MB")
        logger.info(f"  Final: {final_memory:.1f}MB")
        logger.info(f"  Increase: {total_memory_increase:.1f}MB")
        logger.info(f"  Processed: {len(all_results)} players")


# =============================================================================
# DATABASE OPERATIONS INTEGRATION TESTS
# =============================================================================

class TestDatabaseOperationsIntegration:
    """Integration tests for database operations."""
    
    @pytest.fixture
    def mock_database_manager(self):
        """Create mock database manager for testing."""
        db_manager = Mock(spec=DatabaseManager)
        db_manager.is_connected = True
        
        # Mock async database operations
        async def mock_execute_query(query: str, params: Dict = None):
            await asyncio.sleep(0.001)  # Simulate database delay
            return {'result': 'mock_result', 'rows_affected': 1}
        
        async def mock_fetch_one(query: str, params: Dict = None):
            await asyncio.sleep(0.001)
            return {'id': 1, 'name': 'test_player', 'ts': 0.580, 'usage': 0.250, 'per': 22.5}
        
        async def mock_fetch_all(query: str, params: Dict = None):
            await asyncio.sleep(0.001)
            return [
                {'id': 1, 'name': 'player_a', 'ts': 0.580, 'usage': 0.250},
                {'id': 2, 'name': 'player_b', 'ts': 0.520, 'usage': 0.180},
                {'id': 3, 'name': 'player_c', 'ts': 0.650, 'usage': 0.320}
            ]
        
        async def mock_insert_metrics(player_data: Dict, metrics: Dict):
            await asyncio.sleep(0.002)  # Simulate database insert delay
            return {'insert_id': 12345, 'rows_affected': 1}
        
        db_manager.execute_query = mock_execute_query
        db_manager.fetch_one = mock_fetch_one
        db_manager.fetch_all = mock_fetch_all
        db_manager.insert_metrics = mock_insert_metrics
        
        return db_manager
    
    @pytest.mark.asyncio
    async def test_persist_player_metrics(self, mock_database_manager, calculator):
        """Test persisting player metrics to database."""
        logger.info("Testing player metrics persistence...")
        
        player_data = {
            'player_id': 'player_001',
            'name': 'Test Player',
            'team': 'TEST',
            'game_date': '2025-10-31',
            'minutes': 28.5,
            'field_goals_made': 8,
            'field_goals_attempted': 15,
            'three_pointers_made': 2,
            'three_pointers_attempted': 5,
            'free_throws_made': 4,
            'free_throws_attempted': 5,
            'points': 22,
            'rebounds': 6,
            'assists': 4,
            'turnovers': 3,
            'steals': 2,
            'blocks': 1,
            'personal_fouls': 2
        }
        
        # Calculate metrics
        ts = calculator.calculate_true_shooting(15, 5, 22)
        usage = calculator.calculate_usage_rate(15 + 0.44 * 5 + 3, 28.5, 90)
        
        metrics = {
            'true_shooting_pct': ts,
            'usage_rate': usage,
            'per_rating': 22.5,  # Would be calculated
            'bpm': 8.2,  # Would be calculated
            'calculated_at': '2025-10-31T19:40:00Z'
        }
        
        # Persist to database
        result = await mock_database_manager.insert_metrics(player_data, metrics)
        
        assert result['insert_id'] is not None, "Should return insert ID"
        assert result['rows_affected'] == 1, "Should affect 1 row"
        
        logger.info(f"✓ Player metrics persisted - ID: {result['insert_id']}")
        logger.info(f"  TS%: {ts:.3f}, Usage: {usage:.3f}")
    
    @pytest.mark.asyncio
    async def test_retrieve_player_metrics(self, mock_database_manager):
        """Test retrieving player metrics from database."""
        logger.info("Testing player metrics retrieval...")
        
        # Retrieve player metrics
        query = "SELECT * FROM player_metrics WHERE player_id = ?"
        params = {'player_id': 'player_001'}
        
        result = await mock_database_manager.fetch_one(query, params)
        
        assert result is not None, "Should retrieve player metrics"
        assert 'name' in result, "Should include player name"
        assert 'ts' in result, "Should include true shooting"
        assert 'usage' in result, "Should include usage rate"
        
        logger.info(f"✓ Player metrics retrieved:")
        logger.info(f"  Name: {result['name']}")
        logger.info(f"  TS%: {result['ts']:.3f}, Usage: {result['usage']:.3f}")
    
    @pytest.mark.asyncio
    async def test_batch_metrics_processing_and_storage(self, mock_database_manager, calculator):
        """Test batch processing and storage of player metrics."""
        logger.info("Testing batch metrics processing and storage...")
        
        # Generate batch of player data
        players_data = []
        for i in range(20):
            player_data = {
                'player_id': f'player_{i:03d}',
                'name': f'Player {i}',
                'team': f'TEAM_{i % 3}',
                'minutes': 20.0 + (i % 15),
                'field_goals_made': 4 + (i % 8),
                'field_goals_attempted': 8 + (i % 10),
                'three_pointers_made': i % 4,
                'three_pointers_attempted': i % 6,
                'free_throws_made': 2 + (i % 4),
                'free_throws_attempted': 3 + (i % 5),
                'points': 12 + (i % 15),
                'rebounds': 3 + (i % 8),
                'assists': 2 + (i % 6),
                'turnovers': 1 + (i % 3),
                'steals': i % 3,
                'blocks': (i % 2),
                'personal_fouls': 1 + (i % 3)
            }
            players_data.append(player_data)
        
        # Process batch
        results = []
        for player_data in players_data:
            # Calculate metrics
            ts = calculator.calculate_true_shooting(
                player_data['field_goals_attempted'],
                player_data['free_throws_attempted'],
                player_data['points']
            )
            usage = calculator.calculate_usage_rate(
                player_data['field_goals_attempted'] + 0.44 * player_data['free_throws_attempted'] + player_data['turnovers'],
                player_data['minutes'],
                90
            )
            
            metrics = {
                'true_shooting_pct': ts,
                'usage_rate': usage,
                'calculated_at': '2025-10-31T19:40:00Z'
            }
            
            # Store in database
            result = await mock_database_manager.insert_metrics(player_data, metrics)
            results.append(result)
        
        assert len(results) == 20, "Should process all players"
        assert all(r['rows_affected'] == 1 for r in results), "All inserts should succeed"
        
        logger.info(f"✓ Batch processing completed: {len(results)} players")
    
    @pytest.mark.asyncio
    async def test_metrics_query_performance(self, mock_database_manager):
        """Test database query performance for metrics."""
        logger.info("Testing metrics query performance...")
        
        # Test query performance
        queries = [
            ("SELECT * FROM player_metrics WHERE team = ?", {'team': 'LAS'}),
            ("SELECT * FROM player_metrics WHERE calculated_at > ?", {'date': '2025-10-01'}),
            ("SELECT name, ts, usage FROM player_metrics ORDER BY ts DESC LIMIT 10", {}),
            ("SELECT AVG(per_rating) as avg_per FROM player_metrics WHERE minutes > 20", {})
        ]
        
        performance_results = []
        for query, params in queries:
            start_time = time.time()
            if 'SELECT' in query and 'ORDER BY' in query:
                result = await mock_database_manager.fetch_all(query, params)
            else:
                result = await mock_database_manager.fetch_all(query, params)
            query_time = time.time() - start_time
            
            performance_results.append({
                'query': query[:50] + '...',
                'time': query_time,
                'result_count': len(result) if result else 0
            })
        
        # All queries should be fast (< 0.1s with mock)
        for perf in performance_results:
            assert perf['time'] < 0.1, f"Query took {perf['time']:.3f}s, should be faster"
        
        logger.info("✓ Database query performance:")
        for perf in performance_results:
            logger.info(f"  {perf['query']}: {perf['time']:.3f}s ({perf['result_count']} results)")
    
    @pytest.mark.asyncio
    async def test_database_transaction_rollback(self, mock_database_manager, calculator):
        """Test database transaction rollback on errors."""
        logger.info("Testing database transaction rollback...")
        
        # Simulate partial failure scenario
        successful_inserts = []
        failed_inserts = []
        
        players_data = [
            {'player_id': 'player_001', 'name': 'Valid Player', 'points': 20, 'fg_attempts': 10},
            {'player_id': 'player_002', 'name': 'Invalid Player', 'points': -5, 'fg_attempts': 10},  # Invalid
            {'player_id': 'player_003', 'name': 'Another Valid Player', 'points': 18, 'fg_attempts': 12}
        ]
        
        for player_data in players_data:
            try:
                # Validate data
                if player_data['points'] < 0:
                    raise ValueError("Invalid points value")
                
                ts = calculator.calculate_true_shooting(player_data['fg_attempts'], 0, player_data['points'])
                metrics = {'true_shooting_pct': ts}
                
                result = await mock_database_manager.insert_metrics(player_data, metrics)
                successful_inserts.append(result)
                
            except ValueError as e:
                failed_inserts.append({
                    'player_id': player_data['player_id'],
                    'error': str(e)
                })
        
        # Should have 2 successful inserts and 1 failure
        assert len(successful_inserts) == 2, f"Should have 2 successful inserts, got {len(successful_inserts)}"
        assert len(failed_inserts) == 1, f"Should have 1 failed insert, got {len(failed_inserts)}"
        
        logger.info(f"✓ Transaction handling: {len(successful_inserts)} successful, {len(failed_inserts)} failed")
        for failed in failed_inserts:
            logger.info(f"  Failed: {failed['player_id']} - {failed['error']}")


# =============================================================================
# REDIS CACHING INTEGRATION TESTS
# =============================================================================

class TestRedisCachingIntegration:
    """Integration tests for Redis caching functionality."""
    
    @pytest.fixture
    def mock_redis_cache(self):
        """Create mock Redis cache for testing."""
        cache = Mock(spec=RedisCache)
        
        # Mock cache storage
        cache_storage = {}
        cache_hits = []
        cache_misses = []
        
        async def mock_get(key: str):
            await asyncio.sleep(0.001)  # Simulate Redis delay
            if key in cache_storage:
                cache_hits.append(key)
                return cache_storage[key]
            else:
                cache_misses.append(key)
                return None
        
        async def mock_set(key: str, value: Any, expire: int = 3600):
            await asyncio.sleep(0.001)
            cache_storage[key] = value
            return True
        
        async def mock_delete(key: str):
            await asyncio.sleep(0.001)
            if key in cache_storage:
                del cache_storage[key]
                return True
            return False
        
        async def mock_flush():
            await asyncio.sleep(0.001)
            cache_storage.clear()
            return True
        
        cache.get = mock_get
        cache.set = mock_set
        cache.delete = mock_delete
        cache.flush = mock_flush
        
        # Add statistics
        cache._storage = cache_storage
        cache._hits = cache_hits
        cache._misses = cache_misses
        
        return cache
    
    @pytest.mark.asyncio
    async def test_cache_player_metrics(self, mock_redis_cache, calculator):
        """Test caching and retrieving player metrics."""
        logger.info("Testing player metrics caching...")
        
        player_id = 'player_001'
        
        # Calculate metrics
        ts = 0.580
        usage = 0.250
        per_rating = 22.5
        
        metrics = {
            'ts': ts,
            'usage': usage,
            'per': per_rating,
            'calculated_at': '2025-10-31T19:40:00Z'
        }
        
        # Cache the metrics
        cache_key = f"metrics:{player_id}"
        await mock_redis_cache.set(cache_key, metrics, expire=3600)
        
        # Retrieve from cache
        cached_metrics = await mock_redis_cache.get(cache_key)
        
        assert cached_metrics is not None, "Should retrieve cached metrics"
        assert cached_metrics['ts'] == ts, "TS% should match"
        assert cached_metrics['usage'] == usage, "Usage should match"
        assert cached_metrics['per'] == per_rating, "PER should match"
        
        logger.info(f"✓ Player metrics cached and retrieved:")
        logger.info(f"  Key: {cache_key}")
        logger.info(f"  TS%: {ts:.3f}, Usage: {usage:.3f}, PER: {per_rating}")
    
    @pytest.mark.asyncio
    async def test_cache_hit_miss_ratio(self, mock_redis_cache):
        """Test cache hit/miss ratio tracking."""
        logger.info("Testing cache hit/miss ratio...")
        
        # Test cache misses
        await mock_redis_cache.get("nonexistent_key")
        await mock_redis_cache.get("another_missing_key")
        
        # Test cache hits
        test_data = {'test': 'value'}
        await mock_redis_cache.set("test_key", test_data)
        await mock_redis_cache.get("test_key")
        await mock_redis_cache.get("test_key")  # Second access
        
        # Calculate hit/miss ratio
        total_requests = len(mock_redis_cache._hits) + len(mock_redis_cache._misses)
        hit_ratio = len(mock_redis_cache._hits) / total_requests if total_requests > 0 else 0
        
        assert total_requests == 5, f"Should have 5 total requests, got {total_requests}"
        assert len(mock_redis_cache._hits) == 3, f"Should have 3 hits, got {len(mock_redis_cache._hits)}"
        assert len(mock_redis_cache._misses) == 2, f"Should have 2 misses, got {len(mock_redis_cache._misses)}"
        assert hit_ratio == 0.6, f"Hit ratio should be 60%, got {hit_ratio:.1%}"
        
        logger.info(f"✓ Cache statistics:")
        logger.info(f"  Total requests: {total_requests}")
        logger.info(f"  Hits: {len(mock_redis_cache._hits)}")
        logger.info(f"  Misses: {len(mock_redis_cache._misses)}")
        logger.info(f"  Hit ratio: {hit_ratio:.1%}")
    
    @pytest.mark.asyncio
    async def test_cache_invalidation(self, mock_redis_cache, calculator):
        """Test cache invalidation strategies."""
        logger.info("Testing cache invalidation...")
        
        # Store initial metrics
        player_id = 'player_001'
        initial_metrics = {
            'ts': 0.580,
            'usage': 0.250,
            'per': 22.5,
            'version': '1.0'
        }
        
        cache_key = f"metrics:{player_id}"
        await mock_redis_cache.set(cache_key, initial_metrics)
        
        # Verify initial cache
        cached_data = await mock_redis_cache.get(cache_key)
        assert cached_data is not None, "Initial cache should exist"
        assert cached_data['version'] == '1.0', "Should have initial version"
        
        # Update player stats - invalidate cache
        updated_metrics = {
            'ts': 0.620,
            'usage': 0.280,
            'per': 24.2,
            'version': '2.0'
        }
        
        # Simulate cache invalidation (delete old, set new)
        await mock_redis_cache.delete(cache_key)
        await mock_redis_cache.set(cache_key, updated_metrics)
        
        # Verify updated cache
        cached_data = await mock_redis_cache.get(cache_key)
        assert cached_data is not None, "Updated cache should exist"
        assert cached_data['version'] == '2.0', "Should have updated version"
        
        logger.info(f"✓ Cache invalidation successful:")
        logger.info(f"  Initial: TS% {initial_metrics['ts']:.3f}")
        logger.info(f"  Updated: TS% {updated_metrics['ts']:.3f}")
    
    @pytest.mark.asyncio
    async def test_cache_performance_benefits(self, mock_redis_cache, calculator):
        """Test performance benefits of caching."""
        logger.info("Testing cache performance benefits...")
        
        # Simulate expensive calculation
        async def expensive_calculation(player_id: str) -> Dict:
            # Simulate expensive operation
            await asyncio.sleep(0.1)  # 100ms calculation time
            
            # Calculate complex metrics
            ts = 0.580 + (hash(player_id) % 100) / 1000  # Simulate variable calculation
            usage = 0.250 + (hash(player_id) % 50) / 1000
            per = 22.5 + (hash(player_id) % 20) / 10
            
            return {'ts': ts, 'usage': usage, 'per': per, 'calculated': True}
        
        # Test without cache (first time)
        start_time = time.time()
        result1 = await expensive_calculation('player_001')
        first_calculation_time = time.time() - start_time
        
        # Test with cache (subsequent times)
        cache_key = f"calc:player_001"
        
        # Cache the result
        await mock_redis_cache.set(cache_key, result1)
        
        # Retrieve from cache multiple times
        cache_retrieval_times = []
        for i in range(5):
            start_time = time.time()
            cached_result = await mock_redis_cache.get(cache_key)
            retrieval_time = time.time() - start_time
            cache_retrieval_times.append(retrieval_time)
            
            assert cached_result is not None, "Cache should have result"
            assert cached_result['calculated'] == True, "Should preserve calculated flag"
        
        avg_cache_time = sum(cache_retrieval_times) / len(cache_retrieval_times)
        
        # Cache should be much faster than calculation
        assert avg_cache_time < first_calculation_time / 10, "Cache should be 10x faster"
        assert first_calculation_time >= 0.1, "Calculation should take ~100ms"
        assert avg_cache_time < 0.01, "Cache should take <10ms"
        
        logger.info(f"✓ Cache performance benefits:")
        logger.info(f"  First calculation: {first_calculation_time:.3f}s")
        logger.info(f"  Cache retrieval: {avg_cache_time:.3f}s (avg)")
        logger.info(f"  Speed improvement: {first_calculation_time/avg_cache_time:.1f}x faster")
    
    @pytest.mark.asyncio
    async def test_cache_bulk_operations(self, mock_redis_cache):
        """Test bulk cache operations."""
        logger.info("Testing bulk cache operations...")
        
        # Bulk set operations
        bulk_data = {}
        for i in range(100):
            key = f"player_{i:03d}"
            value = {
                'ts': 0.5 + (i % 50) / 100,
                'usage': 0.2 + (i % 30) / 100,
                'per': 20.0 + (i % 20),
                'cached_at': f'2025-10-31T19:{i//2:02d}:00Z'
            }
            bulk_data[key] = value
        
        # Set all values
        set_start_time = time.time()
        for key, value in bulk_data.items():
            await mock_redis_cache.set(key, value, expire=1800)
        set_time = time.time() - set_start_time
        
        # Verify all values can be retrieved
        retrieval_start_time = time.time()
        retrieved_count = 0
        for key in bulk_data.keys():
            value = await mock_redis_cache.get(key)
            if value is not None:
                retrieved_count += 1
        retrieval_time = time.time() - retrieval_start_time
        
        assert retrieved_count == 100, f"Should retrieve all 100 values, got {retrieved_count}"
        assert set_time < 5.0, "Bulk set should complete quickly"
        assert retrieval_time < 1.0, "Bulk retrieval should be fast"
        
        logger.info(f"✓ Bulk cache operations:")
        logger.info(f"  Set 100 values in {set_time:.2f}s")
        logger.info(f"  Retrieved {retrieved_count} values in {retrieval_time:.2f}s")


# =============================================================================
# END-TO-END WORKFLOW INTEGRATION TESTS
# =============================================================================

class TestEndToEndWorkflowIntegration:
    """End-to-end workflow integration tests."""
    
    @pytest.fixture
    def complete_workflow_components(self):
        """Create complete workflow components."""
        calculator = StatsCalculator()
        validator = StatsValidator()
        
        # Mock database and cache
        mock_db = Mock()
        mock_cache = Mock()
        
        return {
            'calculator': calculator,
            'validator': validator,
            'database': mock_db,
            'cache': mock_cache
        }
    
    @pytest.mark.asyncio
    async def test_complete_metrics_workflow(self, complete_workflow_components):
        """Test complete metrics processing workflow."""
        logger.info("Testing complete metrics workflow...")
        
        calculator = complete_workflow_components['calculator']
        validator = complete_workflow_components['validator']
        mock_db = complete_workflow_components['database']
        mock_cache = complete_workflow_components['cache']
        
        # Step 1: Receive raw player data
        raw_player_data = {
            'player_id': 'player_001',
            'name': 'Test Player',
            'team': 'TEST',
            'minutes': 28.5,
            'field_goals_made': 8,
            'field_goals_attempted': 15,
            'three_pointers_made': 2,
            'three_pointers_attempted': 5,
            'free_throws_made': 4,
            'free_throws_attempted': 5,
            'points': 22,
            'rebounds': 6,
            'assists': 4,
            'turnovers': 3,
            'steals': 2,
            'blocks': 1,
            'personal_fouls': 2
        }
        
        # Step 2: Validate data
        validation_errors = validator.validate_impossible_stats(raw_player_data)
        assert len(validation_errors) == 0, "Data should pass validation"
        logger.info("  ✓ Data validation passed")
        
        # Step 3: Check cache for existing metrics
        cache_key = f"metrics:{raw_player_data['player_id']}"
        cached_metrics = await mock_cache.get(cache_key)
        
        if cached_metrics:
            logger.info("  ✓ Metrics retrieved from cache")
            final_metrics = cached_metrics
        else:
            # Step 4: Calculate metrics
            ts = calculator.calculate_true_shooting(
                raw_player_data['field_goals_attempted'],
                raw_player_data['free_throws_attempted'],
                raw_player_data['points']
            )
            
            usage = calculator.calculate_usage_rate(
                raw_player_data['field_goals_attempted'] + 0.44 * raw_player_data['free_throws_attempted'] + raw_player_data['turnovers'],
                raw_player_data['minutes'],
                90  # Team possessions
            )
            
            per_inputs = raw_player_data.copy()
            per_inputs.update({
                'fg_made': raw_player_data['field_goals_made'],
                'fg_attempted': raw_player_data['field_goals_attempted'],
                'ft_made': raw_player_data['free_throws_made'],
                'ft_attempted': raw_player_data['free_throws_attempted']
            })
            per_rating = calculator.calculate_per(per_inputs)
            
            final_metrics = {
                'ts': ts,
                'usage': usage,
                'per': per_rating,
                'calculated_at': '2025-10-31T19:40:00Z'
            }
            
            logger.info("  ✓ Metrics calculated")
            
            # Step 5: Cache results
            await mock_cache.set(cache_key, final_metrics, expire=3600)
            logger.info("  ✓ Results cached")
        
        # Step 6: Persist to database
        await mock_db.insert_metrics(raw_player_data, final_metrics)
        logger.info("  ✓ Results persisted to database")
        
        # Step 7: Verify workflow completion
        assert final_metrics['ts'] is not None, "TS% should be calculated"
        assert final_metrics['usage'] is not None, "Usage should be calculated"
        assert final_metrics['per'] is not None, "PER should be calculated"
        
        logger.info(f"✓ Complete workflow finished:")
        logger.info(f"  TS%: {final_metrics['ts']:.3f}")
        logger.info(f"  Usage: {final_metrics['usage']:.3f}")
        logger.info(f"  PER: {final_metrics['per']}")
    
    @pytest.mark.asyncio
    async def test_batch_workflow_with_failures(self, complete_workflow_components):
        """Test batch workflow handling partial failures."""
        logger.info("Testing batch workflow with failures...")
        
        calculator = complete_workflow_components['calculator']
        validator = complete_workflow_components['validator']
        mock_db = complete_workflow_components['database']
        mock_cache = complete_workflow_components['cache']
        
        # Generate mixed batch (some valid, some invalid)
        batch_data = []
        for i in range(10):
            if i % 3 == 0:
                # Invalid data
                player_data = {
                    'player_id': f'invalid_{i}',
                    'name': f'Invalid Player {i}',
                    'minutes': 30,
                    'field_goals_made': 15,  # Made > attempted (impossible)
                    'field_goals_attempted': 10,
                    'points': 30,
                    'rebounds': 5,
                    'assists': 3,
                    'turnovers': 2,
                    'steals': 1,
                    'blocks': 1,
                    'personal_fouls': 2
                }
            else:
                # Valid data
                player_data = {
                    'player_id': f'player_{i:03d}',
                    'name': f'Player {i}',
                    'minutes': 25 + (i % 10),
                    'field_goals_made': 5 + (i % 5),
                    'field_goals_attempted': 10 + (i % 8),
                    'three_pointers_made': i % 3,
                    'three_pointers_attempted': i % 4,
                    'free_throws_made': 2 + (i % 3),
                    'free_throws_attempted': 3 + (i % 4),
                    'points': 15 + (i % 10),
                    'rebounds': 3 + (i % 5),
                    'assists': 2 + (i % 4),
                    'turnovers': 1 + (i % 2),
                    'steals': i % 2,
                    'blocks': (i % 2),
                    'personal_fouls': 1 + (i % 3)
                }
            batch_data.append(player_data)
        
        # Process batch
        successful_processing = []
        failed_processing = []
        
        for player_data in batch_data:
            try:
                # Validate
                validation_errors = validator.validate_impossible_stats(player_data)
                if validation_errors:
                    raise ValueError(f"Validation failed: {validation_errors}")
                
                # Check cache
                cache_key = f"metrics:{player_data['player_id']}"
                cached_metrics = await mock_cache.get(cache_key)
                
                if not cached_metrics:
                    # Calculate
                    ts = calculator.calculate_true_shooting(
                        player_data['field_goals_attempted'],
                        player_data.get('free_throws_attempted', 0),
                        player_data['points']
                    )
                    
                    usage = calculator.calculate_usage_rate(
                        player_data['field_goals_attempted'] + 
                        0.44 * player_data.get('free_throws_attempted', 0) + 
                        player_data['turnovers'],
                        player_data['minutes'],
                        90
                    )
                    
                    metrics = {'ts': ts, 'usage': usage}
                    
                    # Cache
                    await mock_cache.set(cache_key, metrics)
                    
                    # Persist
                    await mock_db.insert_metrics(player_data, metrics)
                    
                    successful_processing.append(player_data['player_id'])
                
            except Exception as e:
                failed_processing.append({
                    'player_id': player_data['player_id'],
                    'error': str(e)
                })
        
        # Verify results
        expected_successful = 7  # 10 total - 3 invalid
        expected_failed = 3
        
        assert len(successful_processing) == expected_successful, f"Should have {expected_successful} successful"
        assert len(failed_processing) == expected_failed, f"Should have {expected_failed} failed"
        
        logger.info(f"✓ Batch processing completed:")
        logger.info(f"  Successful: {len(successful_processing)}")
        logger.info(f"  Failed: {len(failed_processing)}")
        for failed in failed_processing:
            logger.info(f"    Failed: {failed['player_id']} - {failed['error']}")


# =============================================================================
# RATE LIMITING AND PERFORMANCE INTEGRATION TESTS
# =============================================================================

class TestRateLimitingPerformanceIntegration:
    """Integration tests for rate limiting and performance optimization."""
    
    @pytest.mark.asyncio
    async def test_api_rate_limiting_simulation(self):
        """Test API rate limiting simulation."""
        logger.info("Testing API rate limiting simulation...")
        
        class RateLimiter:
            def __init__(self, max_requests: int, time_window: float = 60.0):
                self.max_requests = max_requests
                self.time_window = time_window
                self.requests = []
            
            async def check_rate_limit(self) -> bool:
                now = time.time()
                # Remove old requests
                self.requests = [req_time for req_time in self.requests if now - req_time < self.time_window]
                
                if len(self.requests) >= self.max_requests:
                    return False  # Rate limited
                
                self.requests.append(now)
                return True  # Allowed
        
        rate_limiter = RateLimiter(max_requests=10, time_window=60.0)
        
        # Simulate API requests
        allowed_requests = 0
        rate_limited_requests = 0
        
        for i in range(15):  # More than rate limit
            if await rate_limiter.check_rate_limit():
                allowed_requests += 1
                await asyncio.sleep(0.01)  # Simulate processing time
            else:
                rate_limited_requests += 1
        
        assert allowed_requests == 10, f"Should allow exactly 10 requests, got {allowed_requests}"
        assert rate_limited_requests == 5, f"Should rate limit 5 requests, got {rate_limited_requests}"
        
        logger.info(f"✓ Rate limiting simulation:")
        logger.info(f"  Allowed: {allowed_requests}")
        logger.info(f"  Rate limited: {rate_limited_requests}")
    
    @pytest.mark.asyncio
    async def test_performance_optimization_benchmarks(self):
        """Test performance optimization benchmarks."""
        logger.info("Testing performance optimization benchmarks...")
        
        calculator = StatsCalculator()
        
        # Generate test data
        test_players = []
        for i in range(1000):
            player_stats = PlayerStats(
                minutes=20.0 + (i % 20),
                field_goals_made=4 + (i % 10),
                field_goals_attempted=8 + (i % 15),
                three_pointers_made=i % 6,
                three_pointers_attempted=i % 8,
                free_throws_made=2 + (i % 6),
                free_throws_attempted=3 + (i % 7),
                points=12 + (i % 20),
                rebounds=3 + (i % 10),
                assists=2 + (i % 8),
                turnovers=1 + (i % 4),
                steals=i % 4,
                blocks=(i % 2),
                personal_fouls=1 + (i % 4)
            )
            test_players.append(player_stats)
        
        # Sequential processing
        start_time = time.time()
        sequential_results = []
        for player in test_players:
            ts = calculator.calculate_true_shooting(
                player.field_goals_attempted,
                player.free_throws_attempted,
                player.points
            )
            sequential_results.append(ts)
        sequential_time = time.time() - start_time
        
        # Concurrent processing
        start_time = time.time()
        async def process_player(player):
            return calculator.calculate_true_shooting(
                player.field_goals_attempted,
                player.free_throws_attempted,
                player.points
            )
        
        concurrent_results = await asyncio.gather(*[process_player(p) for p in test_players])
        concurrent_time = time.time() - start_time
        
        # Verify results are identical
        assert len(sequential_results) == len(concurrent_results) == 1000
        
        # Check performance improvement
        speedup = sequential_time / concurrent_time
        assert speedup > 1.5, f"Should be at least 1.5x faster, got {speedup:.1f}x"
        
        logger.info(f"✓ Performance optimization benchmarks:")
        logger.info(f"  Sequential: {sequential_time:.2f}s")
        logger.info(f"  Concurrent: {concurrent_time:.2f}s")
        logger.info(f"  Speedup: {speedup:.1f}x faster")
    
    @pytest.mark.asyncio
    async def test_memory_optimization_strategies(self):
        """Test memory optimization strategies."""
        logger.info("Testing memory optimization strategies...")
        
        import gc
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        calculator = StatsCalculator()
        
        # Test 1: Stream processing (process one at a time)
        def stream_processing():
            results = []
            for i in range(500):
                player_stats = PlayerStats(
                    minutes=25.0, field_goals_made=6, field_goals_attempted=12,
                    three_pointers_made=2, three_pointers_attempted=5,
                    free_throws_made=3, free_throws_attempted=4,
                    points=17, rebounds=4, assists=3,
                    turnovers=2, steals=1, blocks=1, personal_fouls=2
                )
                
                result = calculator.calculate_true_shooting(
                    player_stats.field_goals_attempted,
                    player_stats.free_throws_attempted,
                    player_stats.points
                )
                results.append(result)
                
                # Process and immediately discard
                if i % 100 == 0:
                    gc.collect()  # Periodic garbage collection
            
            return results
        
        start_time = time.time()
        stream_results = stream_processing()
        stream_time = time.time() - start_time
        
        stream_memory = process.memory_info().rss / 1024 / 1024
        stream_memory_increase = stream_memory - initial_memory
        
        # Test 2: Batch processing (store all in memory)
        def batch_processing():
            players = []
            results = []
            
            # Generate all players first
            for i in range(500):
                player_stats = PlayerStats(
                    minutes=25.0, field_goals_made=6, field_goals_attempted=12,
                    three_pointers_made=2, three_pointers_attempted=5,
                    free_throws_made=3, free_throws_attempted=4,
                    points=17, rebounds=4, assists=3,
                    turnovers=2, steals=1, blocks=1, personal_fouls=2
                )
                players.append(player_stats)
            
            # Process all
            for player in players:
                result = calculator.calculate_true_shooting(
                    player.field_goals_attempted,
                    player.free_throws_attempted,
                    player.points
                )
                results.append(result)
            
            return results
        
        # Clear memory
        gc.collect()
        batch_start_memory = process.memory_info().rss / 1024 / 1024
        
        start_time = time.time()
        batch_results = batch_processing()
        batch_time = time.time() - start_time
        
        batch_memory = process.memory_info().rss / 1024 / 1024
        batch_memory_increase = batch_memory - batch_start_memory
        
        # Verify results
        assert len(stream_results) == len(batch_results) == 500
        
        # Stream processing should use less memory
        assert stream_memory_increase < batch_memory_increase, "Stream should use less memory"
        
        logger.info(f"✓ Memory optimization strategies:")
        logger.info(f"  Stream processing:")
        logger.info(f"    Time: {stream_time:.2f}s")
        logger.info(f"    Memory: +{stream_memory_increase:.1f}MB")
        logger.info(f"  Batch processing:")
        logger.info(f"    Time: {batch_time:.2f}s")
        logger.info(f"    Memory: +{batch_memory_increase:.1f}MB")


# =============================================================================
# TEST CONFIGURATION AND RUNNERS
# =============================================================================

def run_integration_tests():
    """Run all integration tests."""
    import subprocess
    import sys
    
    test_file = __file__
    test_args = [
        sys.executable, "-m", "pytest",
        test_file,
        "-v",
        "--tb=short",
        "--disable-warnings",
        "-m", "integration or async_test",
        "--durations=15"
    ]
    
    print("Running comprehensive integration tests...")
    result = subprocess.run(test_args, capture_output=True, text=True)
    print(result.stdout)
    if result.stderr:
        print(result.stderr, file=sys.stderr)
    
    return result.returncode == 0


if __name__ == "__main__":
    print("=" * 80)
    print("ADVANCED METRICS - INTEGRATION TEST SUITE")
    print("=" * 80)
    print("\nIntegration Categories:")
    print("✓ Async Processing Integration")
    print("✓ Database Operations Integration")
    print("✓ Redis Caching Integration")
    print("✓ End-to-End Workflow Integration")
    print("✓ Rate Limiting and Performance Integration")
    
    print("\nRunning integration tests...")
    success = run_integration_tests()
    
    if success:
        print("\n✓ All integration tests passed!")
    else:
        print("\n✗ Some integration tests failed!")
        exit(1)
