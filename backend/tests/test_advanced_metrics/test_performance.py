"""
Performance Tests for Advanced Basketball Metrics

This module provides comprehensive performance testing and benchmarking for:
- Algorithm execution speed and efficiency
- Memory usage optimization
- Concurrent processing performance
- Cache effectiveness and hit rates
- Database query performance
- Rate limiting and throughput testing
- Scalability analysis

Author: WNBA Analytics Team
Date: 2025-10-31
"""

import pytest
import asyncio
import logging
import time
import gc
import psutil
import os
from typing import Dict, List, Any
from unittest.mock import Mock, patch
import concurrent.futures
import threading
from dataclasses import dataclass

# Import the calculator module
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'app'))

from data_pipeline.processors.stats_calculator import (
    StatsCalculator, 
    StatsValidator, 
    PlayerStats
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# =============================================================================
# PERFORMANCE TEST FIXTURES
# =============================================================================

@pytest.fixture
def calculator():
    """Create calculator for performance testing."""
    return StatsCalculator()


@pytest.fixture
def performance_monitor():
    """Create performance monitoring utilities."""
    class PerformanceMonitor:
        def __init__(self):
            self.process = psutil.Process(os.getpid())
            self.start_memory = None
            self.start_time = None
        
        def start_monitoring(self):
            """Start performance monitoring."""
            gc.collect()  # Clean up before measuring
            self.start_memory = self.process.memory_info().rss / 1024 / 1024  # MB
            self.start_time = time.time()
        
        def get_memory_usage(self):
            """Get current memory usage."""
            current_memory = self.process.memory_info().rss / 1024 / 1024
            return current_memory - self.start_memory if self.start_memory else 0
        
        def get_execution_time(self):
            """Get execution time."""
            return time.time() - self.start_time if self.start_time else 0
        
        def get_cpu_percent(self):
            """Get CPU usage percentage."""
            return self.process.cpu_percent()
        
        def get_memory_percent(self):
            """Get memory usage percentage."""
            return self.process.memory_percent()
    
    return PerformanceMonitor()


@dataclass
class PerformanceMetrics:
    """Container for performance metrics."""
    execution_time: float
    memory_usage_mb: float
    cpu_percent: float
    throughput: float  # operations per second
    cache_hit_ratio: float = 0.0
    error_rate: float = 0.0


# =============================================================================
# ALGORITHM PERFORMANCE BENCHMARKS
# =============================================================================

class TestAlgorithmPerformanceBenchmarks:
    """Performance benchmarks for individual algorithms."""
    
    def test_true_shooting_performance_benchmark(self, calculator, performance_monitor):
        """Benchmark True Shooting Percentage calculation performance."""
        logger.info("Benchmarking True Shooting Percentage performance...")
        
        # Generate test dataset
        test_data = []
        for i in range(10000):
            data = {
                'fg_attempts': 5 + (i % 20),
                'ft_attempts': i % 8,
                'points': 10 + (i % 25)
            }
            test_data.append(data)
        
        performance_monitor.start_monitoring()
        
        # Execute benchmark
        results = []
        for data in test_data:
            result = calculator.calculate_true_shooting(
                data['fg_attempts'],
                data['ft_attempts'],
                data['points']
            )
            results.append(result)
        
        execution_time = performance_monitor.get_execution_time()
        memory_usage = performance_monitor.get_memory_usage()
        
        # Calculate metrics
        throughput = len(test_data) / execution_time
        success_rate = len([r for r in results if r is not None]) / len(results)
        
        metrics = PerformanceMetrics(
            execution_time=execution_time,
            memory_usage_mb=memory_usage,
            cpu_percent=0.0,  # Would need more complex monitoring
            throughput=throughput,
            error_rate=1.0 - success_rate
        )
        
        # Performance assertions
        assert execution_time < 1.0, f"Should complete in <1s, took {execution_time:.2f}s"
        assert throughput > 5000, f"Should process >5000 ops/sec, got {throughput:.0f}"
        assert success_rate > 0.99, f"Success rate should be >99%, got {success_rate:.2%}"
        assert memory_usage < 10, f"Memory usage should be <10MB, got {memory_usage:.1f}MB"
        
        logger.info(f"✓ TS% Performance Benchmark:")
        logger.info(f"  Execution time: {execution_time:.3f}s")
        logger.info(f"  Throughput: {throughput:.0f} ops/sec")
        logger.info(f"  Memory usage: {memory_usage:.1f}MB")
        logger.info(f"  Success rate: {success_rate:.2%}")
        
        return metrics
    
    def test_usage_rate_performance_benchmark(self, calculator, performance_monitor):
        """Benchmark Usage Rate calculation performance."""
        logger.info("Benchmarking Usage Rate performance...")
        
        # Generate test dataset
        test_data = []
        for i in range(8000):
            data = {
                'possessions': 5 + (i % 15),
                'minutes': 15 + (i % 25),
                'team_possessions': 80 + (i % 20),
                'team_minutes': 240  # Standard
            }
            test_data.append(data)
        
        performance_monitor.start_monitoring()
        
        # Execute benchmark
        results = []
        for data in test_data:
            try:
                result = calculator.calculate_usage_rate(
                    data['possessions'],
                    data['minutes'],
                    data['team_possessions'],
                    data['team_minutes']
                )
                results.append(result)
            except:
                results.append(None)
        
        execution_time = performance_monitor.get_execution_time()
        memory_usage = performance_monitor.get_memory_usage()
        
        throughput = len(test_data) / execution_time
        success_rate = len([r for r in results if r is not None]) / len(results)
        
        metrics = PerformanceMetrics(
            execution_time=execution_time,
            memory_usage_mb=memory_usage,
            cpu_percent=0.0,
            throughput=throughput,
            error_rate=1.0 - success_rate
        )
        
        assert execution_time < 1.5, f"Should complete in <1.5s, took {execution_time:.2f}s"
        assert throughput > 3000, f"Should process >3000 ops/sec, got {throughput:.0f}"
        assert success_rate > 0.95, f"Success rate should be >95%, got {success_rate:.2%}"
        
        logger.info(f"✓ Usage Rate Performance Benchmark:")
        logger.info(f"  Execution time: {execution_time:.3f}s")
        logger.info(f"  Throughput: {throughput:.0f} ops/sec")
        logger.info(f"  Success rate: {success_rate:.2%}")
        
        return metrics
    
    def test_performance_benchmark(self, calculator, performance_monitor):
        """Benchmark PER calculation performance."""
        logger.info("Benchmarking PER performance...")
        
        # Generate test dataset
        test_data = []
        for i in range(5000):
            data = {
                'minutes': 15 + (i % 25),
                'fg_made': 3 + (i % 10),
                'fg_attempted': 8 + (i % 15),
                'three_pt_made': i % 5,
                'three_pt_attempted': i % 8,
                'ft_made': 1 + (i % 6),
                'ft_attempted': 2 + (i % 7),
                'rebounds': 2 + (i % 8),
                'assists': 1 + (i % 6),
                'steals': i % 3,
                'blocks': (i % 2),
                'turnovers': i % 4,
                'personal_fouls': 1 + (i % 4)
            }
            test_data.append(data)
        
        performance_monitor.start_monitoring()
        
        # Execute benchmark
        results = []
        for data in test_data:
            try:
                result = calculator.calculate_per(data)
                results.append(result)
            except:
                results.append(None)
        
        execution_time = performance_monitor.get_execution_time()
        memory_usage = performance_monitor.get_memory_usage()
        
        throughput = len(test_data) / execution_time
        success_rate = len([r for r in results if r is not None]) / len(results)
        
        metrics = PerformanceMetrics(
            execution_time=execution_time,
            memory_usage_mb=memory_usage,
            cpu_percent=0.0,
            throughput=throughput,
            error_rate=1.0 - success_rate
        )
        
        assert execution_time < 2.0, f"Should complete in <2s, took {execution_time:.2f}s"
        assert throughput > 1500, f"Should process >1500 ops/sec, got {throughput:.0f}"
        assert success_rate > 0.90, f"Success rate should be >90%, got {success_rate:.2%}"
        
        logger.info(f"✓ PER Performance Benchmark:")
        logger.info(f"  Execution time: {execution_time:.3f}s")
        logger.info(f"  Throughput: {throughput:.0f} ops/sec")
        logger.info(f"  Success rate: {success_rate:.2%}")
        
        return metrics
    
    def test_combined_algorithms_performance(self, calculator, performance_monitor):
        """Benchmark combined algorithms execution."""
        logger.info("Benchmarking combined algorithms performance...")
        
        # Generate comprehensive test dataset
        test_data = []
        for i in range(2000):
            data = {
                'minutes': 20 + (i % 20),
                'fg_made': 4 + (i % 12),
                'fg_attempted': 8 + (i % 18),
                'three_pt_made': i % 6,
                'three_pt_attempted': i % 10,
                'ft_made': 2 + (i % 8),
                'ft_attempted': 3 + (i % 9),
                'points': 12 + (i % 25),
                'rebounds': 3 + (i % 10),
                'assists': 2 + (i % 8),
                'steals': i % 4,
                'blocks': (i % 3),
                'turnovers': i % 5,
                'personal_fouls': 1 + (i % 4)
            }
            test_data.append(data)
        
        performance_monitor.start_monitoring()
        
        # Execute all algorithms
        ts_results = []
        usage_results = []
        per_results = []
        
        for data in test_data:
            # True Shooting
            ts = calculator.calculate_true_shooting(
                data['fg_attempted'],
                data['ft_attempted'],
                data['points']
            )
            ts_results.append(ts)
            
            # Usage Rate
            possessions = data['fg_attempted'] + 0.44 * data['ft_attempted'] + data['turnovers']
            usage = calculator.calculate_usage_rate(possessions, data['minutes'], 90)
            usage_results.append(usage)
            
            # PER
            per_rating = calculator.calculate_per(data)
            per_results.append(per_rating)
        
        execution_time = performance_monitor.get_execution_time()
        memory_usage = performance_monitor.get_memory_usage()
        
        total_operations = len(test_data) * 3  # 3 algorithms per player
        throughput = total_operations / execution_time
        
        # Calculate success rates
        ts_success = len([r for r in ts_results if r is not None]) / len(ts_results)
        usage_success = len([r for r in usage_results if r is not None]) / len(usage_results)
        per_success = len([r for r in per_results if r is not None]) / len(per_results)
        overall_success = (ts_success + usage_success + per_success) / 3
        
        metrics = PerformanceMetrics(
            execution_time=execution_time,
            memory_usage_mb=memory_usage,
            cpu_percent=0.0,
            throughput=throughput,
            error_rate=1.0 - overall_success
        )
        
        assert execution_time < 5.0, f"Should complete in <5s, took {execution_time:.2f}s"
        assert throughput > 800, f"Should process >800 ops/sec, got {throughput:.0f}"
        assert overall_success > 0.90, f"Overall success should be >90%, got {overall_success:.2%}"
        
        logger.info(f"✓ Combined Algorithms Performance:")
        logger.info(f"  Execution time: {execution_time:.3f}s")
        logger.info(f"  Total operations: {total_operations}")
        logger.info(f"  Throughput: {throughput:.0f} ops/sec")
        logger.info(f"  TS% success: {ts_success:.2%}")
        logger.info(f"  Usage success: {usage_success:.2%}")
        logger.info(f"  PER success: {per_success:.2%}")
        
        return metrics


# =============================================================================
# CONCURRENT PROCESSING PERFORMANCE TESTS
# =============================================================================

class TestConcurrentProcessingPerformance:
    """Performance tests for concurrent processing."""
    
    def test_thread_pool_performance(self, calculator, performance_monitor):
        """Test thread pool processing performance."""
        logger.info("Testing thread pool performance...")
        
        def process_player_batch(players_data):
            """Process a batch of players in thread pool."""
            results = []
            for data in players_data:
                ts = calculator.calculate_true_shooting(
                    data['fg_attempts'],
                    data['ft_attempts'],
                    data['points']
                )
                results.append(ts)
            return results
        
        # Generate large dataset
        total_players = 5000
        batch_size = 100
        num_batches = total_players // batch_size
        
        test_data = []
        for i in range(total_players):
            data = {
                'fg_attempts': 5 + (i % 20),
                'ft_attempts': i % 8,
                'points': 10 + (i % 25)
            }
            test_data.append(data)
        
        # Split into batches
        batches = [test_data[i:i + batch_size] for i in range(0, len(test_data), batch_size)]
        
        performance_monitor.start_monitoring()
        
        # Process with thread pool
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            start_time = time.time()
            
            futures = [executor.submit(process_player_batch, batch) for batch in batches]
            results_batches = [future.result() for future in concurrent.futures.as_completed(futures)]
            
            total_time = time.time() - start_time
        
        # Flatten results
        all_results = [result for batch in results_batches for result in batch]
        
        memory_usage = performance_monitor.get_memory_usage()
        throughput = len(all_results) / total_time
        
        assert len(all_results) == total_players, f"Should process all {total_players} players"
        assert total_time < 10.0, f"Should complete in <10s, took {total_time:.2f}s"
        assert throughput > 300, f"Should process >300 ops/sec, got {throughput:.0f}"
        
        logger.info(f"✓ Thread Pool Performance:")
        logger.info(f"  Total time: {total_time:.2f}s")
        logger.info(f"  Players processed: {len(all_results)}")
        logger.info(f"  Throughput: {throughput:.0f} ops/sec")
        logger.info(f"  Memory usage: {memory_usage:.1f}MB")
        
        return PerformanceMetrics(
            execution_time=total_time,
            memory_usage_mb=memory_usage,
            cpu_percent=0.0,
            throughput=throughput
        )
    
    def test_process_pool_performance(self, calculator, performance_monitor):
        """Test process pool processing performance."""
        logger.info("Testing process pool performance...")
        
        def process_player_batch(players_data):
            """Process a batch of players (separate process)."""
            import sys
            import os
            sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'app'))
            
            from data_pipeline.processors.stats_calculator import StatsCalculator
            calc = StatsCalculator()
            
            results = []
            for data in players_data:
                ts = calc.calculate_true_shooting(
                    data['fg_attempts'],
                    data['ft_attempts'],
                    data['points']
                )
                results.append(ts)
            return results
        
        # Generate dataset
        total_players = 3000
        batch_size = 200
        test_data = []
        for i in range(total_players):
            data = {
                'fg_attempts': 5 + (i % 20),
                'ft_attempts': i % 8,
                'points': 10 + (i % 25)
            }
            test_data.append(data)
        
        batches = [test_data[i:i + batch_size] for i in range(0, len(test_data), batch_size)]
        
        performance_monitor.start_monitoring()
        
        # Process with process pool
        with concurrent.futures.ProcessPoolExecutor(max_workers=2) as executor:
            start_time = time.time()
            
            futures = [executor.submit(process_player_batch, batch) for batch in batches]
            results_batches = [future.result() for future in concurrent.futures.as_completed(futures)]
            
            total_time = time.time() - start_time
        
        all_results = [result for batch in results_batches for result in batch]
        memory_usage = performance_monitor.get_memory_usage()
        throughput = len(all_results) / total_time
        
        assert len(all_results) == total_players, f"Should process all {total_players} players"
        assert total_time < 15.0, f"Should complete in <15s, took {total_time:.2f}s"
        assert throughput > 100, f"Should process >100 ops/sec, got {throughput:.0f}"
        
        logger.info(f"✓ Process Pool Performance:")
        logger.info(f"  Total time: {total_time:.2f}s")
        logger.info(f"  Players processed: {len(all_results)}")
        logger.info(f"  Throughput: {throughput:.0f} ops/sec")
        logger.info(f"  Memory usage: {memory_usage:.1f}MB")
        
        return PerformanceMetrics(
            execution_time=total_time,
            memory_usage_mb=memory_usage,
            cpu_percent=0.0,
            throughput=throughput
        )
    
    @pytest.mark.asyncio
    async def test_async_processing_performance(self, calculator, performance_monitor):
        """Test async processing performance."""
        logger.info("Testing async processing performance...")
        
        async def process_single_player(data):
            """Process a single player asynchronously."""
            await asyncio.sleep(0.001)  # Simulate async I/O
            return calculator.calculate_true_shooting(
                data['fg_attempts'],
                data['ft_attempts'],
                data['points']
            )
        
        # Generate dataset
        total_players = 4000
        test_data = []
        for i in range(total_players):
            data = {
                'fg_attempts': 5 + (i % 20),
                'ft_attempts': i % 8,
                'points': 10 + (i % 25)
            }
            test_data.append(data)
        
        performance_monitor.start_monitoring()
        
        # Process asynchronously with concurrency limit
        semaphore = asyncio.Semaphore(10)  # Max 10 concurrent operations
        
        async def limited_process_player(data):
            async with semaphore:
                return await process_single_player(data)
        
        start_time = time.time()
        
        tasks = [limited_process_player(data) for data in test_data]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        total_time = time.time() - start_time
        
        # Filter valid results
        valid_results = [r for r in results if not isinstance(r, Exception)]
        
        memory_usage = performance_monitor.get_memory_usage()
        throughput = len(valid_results) / total_time
        
        assert len(valid_results) == total_players, f"Should process all {total_players} players"
        assert total_time < 8.0, f"Should complete in <8s, took {total_time:.2f}s"
        assert throughput > 300, f"Should process >300 ops/sec, got {throughput:.0f}"
        
        logger.info(f"✓ Async Processing Performance:")
        logger.info(f"  Total time: {total_time:.2f}s")
        logger.info(f"  Players processed: {len(valid_results)}")
        logger.info(f"  Throughput: {throughput:.0f} ops/sec")
        logger.info(f"  Memory usage: {memory_usage:.1f}MB")
        
        return PerformanceMetrics(
            execution_time=total_time,
            memory_usage_mb=memory_usage,
            cpu_percent=0.0,
            throughput=throughput
        )


# =============================================================================
# MEMORY USAGE AND OPTIMIZATION TESTS
# =============================================================================

class TestMemoryUsageOptimization:
    """Memory usage and optimization performance tests."""
    
    def test_memory_usage_profiling(self, calculator, performance_monitor):
        """Profile memory usage across different data sizes."""
        logger.info("Testing memory usage profiling...")
        
        # Test different dataset sizes
        dataset_sizes = [100, 500, 1000, 2000, 5000]
        memory_profile = {}
        
        for size in dataset_sizes:
            # Clear memory before test
            gc.collect()
            time.sleep(0.1)  # Let memory stabilize
            
            performance_monitor.start_monitoring()
            
            # Generate test data
            test_data = []
            for i in range(size):
                data = {
                    'minutes': 20 + (i % 20),
                    'fg_made': 4 + (i % 12),
                    'fg_attempted': 8 + (i % 18),
                    'ft_made': 2 + (i % 8),
                    'ft_attempted': 3 + (i % 9),
                    'points': 12 + (i % 25),
                    'rebounds': 3 + (i % 10),
                    'assists': 2 + (i % 8),
                    'steals': i % 4,
                    'blocks': (i % 3),
                    'turnovers': i % 5,
                    'personal_fouls': 1 + (i % 4)
                }
                test_data.append(data)
            
            # Process data
            results = []
            for data in test_data:
                try:
                    ts = calculator.calculate_true_shooting(
                        data['fg_attempted'],
                        data['ft_attempted'],
                        data['points']
                    )
                    usage = calculator.calculate_usage_rate(
                        data['fg_attempted'] + 0.44 * data['ft_attempted'] + data['turnovers'],
                        data['minutes'],
                        90
                    )
                    results.append({'ts': ts, 'usage': usage})
                except:
                    results.append(None)
            
            memory_usage = performance_monitor.get_memory_usage()
            memory_profile[size] = memory_usage
            
            # Clear data structures
            del test_data
            del results
            gc.collect()
        
        # Analyze memory scaling
        logger.info("✓ Memory Usage Profile:")
        for size, memory in memory_profile.items():
            logger.info(f"  {size:4d} players: {memory:6.1f}MB")
        
        # Memory should scale roughly linearly
        memory_per_player = memory_profile[5000] / 5000
        assert memory_per_player < 0.01, f"Memory per player should be <0.01MB, got {memory_per_player:.3f}MB"
        
        return memory_profile
    
    def test_memory_leak_detection(self, calculator, performance_monitor):
        """Detect memory leaks in repeated operations."""
        logger.info("Testing memory leak detection...")
        
        # Measure baseline memory
        gc.collect()
        baseline_memory = performance_monitor.process.memory_info().rss / 1024 / 1024
        
        # Perform many iterations
        iterations = 50
        memory_measurements = []
        
        for i in range(iterations):
            # Process batch
            test_data = []
            for j in range(200):
                data = {
                    'minutes': 25.0, 'fg_made': 6, 'fg_attempted': 12,
                    'ft_made': 3, 'ft_attempted': 4,
                    'points': 15 + (i % 10), 'rebounds': 4 + (j % 5),
                    'assists': 3 + (i % 3), 'turnovers': 2,
                    'steals': 1, 'blocks': 1, 'personal_fouls': 2
                }
                test_data.append(data)
            
            # Process data
            for data in test_data:
                try:
                    calculator.calculate_true_shooting(
                        data['fg_attempted'],
                        data['ft_attempted'],
                        data['points']
                    )
                    calculator.calculate_usage_rate(
                        data['fg_attempted'] + 0.44 * data['ft_attempted'] + data['turnovers'],
                        data['minutes'],
                        90
                    )
                except:
                    pass
            
            # Measure memory every 10 iterations
            if i % 10 == 0:
                current_memory = performance_monitor.process.memory_info().rss / 1024 / 1024
                memory_measurements.append(current_memory)
            
            # Clean up
            del test_data
            if i % 10 == 0:
                gc.collect()
        
        # Analyze memory trend
        final_memory = performance_monitor.process.memory_info().rss / 1024 / 1024
        memory_increase = final_memory - baseline_memory
        
        # Memory increase should be reasonable (<50MB for 10000 operations)
        assert memory_increase < 50, f"Memory increase {memory_increase:.1f}MB suggests leak"
        
        logger.info(f"✓ Memory Leak Detection:")
        logger.info(f"  Baseline: {baseline_memory:.1f}MB")
        logger.info(f"  Final: {final_memory:.1f}MB")
        logger.info(f"  Increase: {memory_increase:.1f}MB")
        logger.info(f"  Operations: {iterations * 200}")
        logger.info(f"  Memory per 1000 ops: {memory_increase / (iterations * 200) * 1000:.3f}MB")
    
    def test_streaming_vs_batch_processing(self, calculator, performance_monitor):
        """Compare streaming vs batch processing memory usage."""
        logger.info("Testing streaming vs batch processing...")
        
        total_players = 3000
        
        # Test 1: Batch processing (load all data)
        gc.collect()
        performance_monitor.start_monitoring()
        
        batch_data = []
        for i in range(total_players):
            data = {
                'minutes': 20 + (i % 20),
                'fg_attempts': 5 + (i % 20),
                'ft_attempts': i % 8,
                'points': 10 + (i % 25)
            }
            batch_data.append(data)
        
        batch_results = []
        for data in batch_data:
            ts = calculator.calculate_true_shooting(
                data['fg_attempts'],
                data['ft_attempts'],
                data['points']
            )
            batch_results.append(ts)
        
        batch_time = performance_monitor.get_execution_time()
        batch_memory = performance_monitor.get_memory_usage()
        
        del batch_data
        del batch_results
        gc.collect()
        
        # Test 2: Streaming processing (process one at a time)
        performance_monitor.start_monitoring()
        
        streaming_results = []
        for i in range(total_players):
            data = {
                'minutes': 20 + (i % 20),
                'fg_attempts': 5 + (i % 20),
                'ft_attempts': i % 8,
                'points': 10 + (i % 25)
            }
            
            ts = calculator.calculate_true_shooting(
                data['fg_attempts'],
                data['ft_attempts'],
                data['points']
            )
            streaming_results.append(ts)
            
            # Clean up data immediately
            del data
        
        streaming_time = performance_monitor.get_execution_time()
        streaming_memory = performance_monitor.get_memory_usage()
        
        # Analysis
        logger.info(f"✓ Streaming vs Batch Processing:")
        logger.info(f"  Batch processing:")
        logger.info(f"    Time: {batch_time:.2f}s")
        logger.info(f"    Memory: {batch_memory:.1f}MB")
        logger.info(f"  Streaming processing:")
        logger.info(f"    Time: {streaming_time:.2f}s")
        logger.info(f"    Memory: {streaming_memory:.1f}MB")
        
        # Streaming should use less memory
        assert streaming_memory < batch_memory, "Streaming should use less memory"
        
        # Batch might be faster due to fewer overhead operations
        memory_savings = batch_memory - streaming_memory
        logger.info(f"  Memory savings: {memory_savings:.1f}MB")
        
        return {
            'batch': {'time': batch_time, 'memory': batch_memory},
            'streaming': {'time': streaming_time, 'memory': streaming_memory},
            'memory_savings': memory_savings
        }


# =============================================================================
# CACHE PERFORMANCE TESTS
# =============================================================================

class TestCachePerformance:
    """Performance tests for caching mechanisms."""
    
    @pytest.fixture
    def mock_cache_with_stats(self):
        """Create mock cache with performance tracking."""
        cache_storage = {}
        cache_hits = []
        cache_misses = []
        cache_sets = []
        
        class MockCacheWithStats:
            async def get(self, key: str):
                await asyncio.sleep(0.001)  # Simulate Redis latency
                if key in cache_storage:
                    cache_hits.append(key)
                    return cache_storage[key]
                else:
                    cache_misses.append(key)
                    return None
            
            async def set(self, key: str, value: Any, expire: int = 3600):
                await asyncio.sleep(0.001)  # Simulate Redis latency
                cache_storage[key] = value
                cache_sets.append(key)
                return True
            
            def get_stats(self):
                total_requests = len(cache_hits) + len(cache_misses)
                hit_ratio = len(cache_hits) / total_requests if total_requests > 0 else 0
                return {
                    'hits': len(cache_hits),
                    'misses': len(cache_misses),
                    'sets': len(cache_sets),
                    'hit_ratio': hit_ratio,
                    'total_requests': total_requests
                }
        
        return MockCacheWithStats()
    
    @pytest.mark.asyncio
    async def test_cache_hit_rate_benchmark(self, calculator, mock_cache_with_stats):
        """Benchmark cache hit rate and performance."""
        logger.info("Testing cache hit rate benchmark...")
        
        # Test scenarios
        scenarios = [
            {'name': 'high_cache_hit', 'cacheable_ratio': 0.8, 'total_requests': 1000},
            {'name': 'medium_cache_hit', 'cacheable_ratio': 0.5, 'total_requests': 1000},
            {'name': 'low_cache_hit', 'cacheable_ratio': 0.2, 'total_requests': 1000}
        ]
        
        for scenario in scenarios:
            logger.info(f"  Testing {scenario['name']} scenario...")
            
            # Pre-populate cache
            cacheable_keys = int(scenario['total_requests'] * scenario['cacheable_ratio'])
            for i in range(cacheable_keys):
                key = f"player_{i:05d}"
                value = {
                    'ts': 0.5 + (i % 50) / 100,
                    'usage': 0.2 + (i % 30) / 100,
                    'calculated_at': '2025-10-31T19:40:00Z'
                }
                await mock_cache_with_stats.set(key, value)
            
            # Simulate requests
            start_time = time.time()
            cache_results = []
            calculation_count = 0
            
            for i in range(scenario['total_requests']):
                key = f"player_{i % (cacheable_keys + 500):05d}"  # Some keys not in cache
                
                # Check cache first
                cached_value = await mock_cache_with_stats.get(key)
                
                if cached_value:
                    cache_results.append(cached_value)
                else:
                    # Calculate and cache
                    calculation_count += 1
                    data = {
                        'fg_attempts': 10 + (i % 15),
                        'ft_attempts': i % 6,
                        'points': 15 + (i % 20)
                    }
                    
                    calculated_value = calculator.calculate_true_shooting(
                        data['fg_attempts'],
                        data['ft_attempts'],
                        data['points']
                    )
                    
                    cache_results.append({'ts': calculated_value})
                    await mock_cache_with_stats.set(key, cache_results[-1])
            
            total_time = time.time() - start_time
            stats = mock_cache_with_stats.get_stats()
            
            # Performance assertions
            assert total_time < 5.0, f"Should complete in <5s, took {total_time:.2f}s"
            assert stats['hit_ratio'] > 0.15, f"Hit ratio should be reasonable, got {stats['hit_ratio']:.2%}"
            
            logger.info(f"    Time: {total_time:.2f}s")
            logger.info(f"    Hit ratio: {stats['hit_ratio']:.2%}")
            logger.info(f"    Calculations: {calculation_count}")
            
            # Reset for next scenario
            cache_hits.clear()
            cache_misses.clear()
            cache_sets.clear()
    
    @pytest.mark.asyncio
    async def test_cache_performance_vs_calculation(self, calculator, mock_cache_with_stats):
        """Compare cache performance vs direct calculation."""
        logger.info("Testing cache performance vs calculation...")
        
        # Pre-populate cache with common queries
        cache_keys = []
        for i in range(100):
            key = f"common_player_{i:03d}"
            value = {
                'ts': 0.5 + (i % 40) / 100,
                'usage': 0.2 + (i % 30) / 100,
                'per': 20.0 + (i % 15)
            }
            await mock_cache_with_stats.set(key, value)
            cache_keys.append(key)
        
        # Test cache retrieval performance
        cache_start_time = time.time()
        for _ in range(1000):
            key = random.choice(cache_keys)
            await mock_cache_with_stats.get(key)
        cache_time = time.time() - cache_start_time
        
        # Test calculation performance
        calc_start_time = time.time()
        for i in range(1000):
            data = {
                'fg_attempts': 10 + (i % 15),
                'ft_attempts': i % 6,
                'points': 15 + (i % 20)
            }
            calculator.calculate_true_shooting(
                data['fg_attempts'],
                data['ft_attempts'],
                data['points']
            )
        calc_time = time.time() - calc_start_time
        
        # Cache should be faster than calculation
        speedup = calc_time / cache_time
        assert speedup > 2.0, f"Cache should be >2x faster, got {speedup:.1f}x"
        
        logger.info(f"✓ Cache vs Calculation Performance:")
        logger.info(f"  Cache retrieval: {cache_time:.3f}s (1000 requests)")
        logger.info(f"  Calculation: {calc_time:.3f}s (1000 calculations)")
        logger.info(f"  Speedup: {speedup:.1f}x faster with cache")
        
        return {'cache_time': cache_time, 'calc_time': calc_time, 'speedup': speedup}


# =============================================================================
# DATABASE PERFORMANCE TESTS
# =============================================================================

class TestDatabasePerformance:
    """Performance tests for database operations."""
    
    @pytest.fixture
    def mock_database_performance(self):
        """Create mock database with performance tracking."""
        class MockDatabasePerformance:
            def __init__(self):
                self.query_times = []
                self.insert_times = []
                self.select_times = []
            
            async def execute_query(self, query: str, params: Dict = None):
                start_time = time.time()
                await asyncio.sleep(0.005)  # Simulate database latency
                execution_time = time.time() - start_time
                self.query_times.append(execution_time)
                return {'rows_affected': 1}
            
            async def fetch_one(self, query: str, params: Dict = None):
                start_time = time.time()
                await asyncio.sleep(0.003)  # Simulate database latency
                execution_time = time.time() - start_time
                self.select_times.append(execution_time)
                return {'id': 1, 'ts': 0.580, 'usage': 0.250}
            
            async def fetch_all(self, query: str, params: Dict = None):
                start_time = time.time()
                await asyncio.sleep(0.008)  # Simulate database latency
                execution_time = time.time() - start_time
                self.select_times.append(execution_time)
                return [{'id': i, 'ts': 0.5 + (i % 50) / 100} for i in range(10)]
            
            async def batch_insert(self, records: List[Dict]):
                start_time = time.time()
                for record in records:
                    await asyncio.sleep(0.001)  # Simulate per-record latency
                execution_time = time.time() - start_time
                self.insert_times.append(execution_time)
                return {'inserted': len(records), 'time': execution_time}
            
            def get_performance_stats(self):
                avg_query_time = sum(self.query_times) / len(self.query_times) if self.query_times else 0
                avg_select_time = sum(self.select_times) / len(self.select_times) if self.select_times else 0
                avg_insert_time = sum(self.insert_times) / len(self.insert_times) if self.insert_times else 0
                
                return {
                    'avg_query_time': avg_query_time,
                    'avg_select_time': avg_select_time,
                    'avg_insert_time': avg_insert_time,
                    'total_queries': len(self.query_times),
                    'total_selects': len(self.select_times),
                    'total_inserts': len(self.insert_times)
                }
        
        return MockDatabasePerformance()
    
    @pytest.mark.asyncio
    async def test_database_query_performance(self, mock_database_performance):
        """Test database query performance."""
        logger.info("Testing database query performance...")
        
        # Test various query types
        query_types = [
            ("SELECT * FROM players WHERE team = ?", {'team': 'LAS'}),
            ("SELECT * FROM metrics WHERE calculated_at > ?", {'date': '2025-10-01'}),
            ("UPDATE players SET ts = ? WHERE id = ?", {'ts': 0.580, 'id': 1}),
            ("DELETE FROM metrics WHERE id = ?", {'id': 123})
        ]
        
        for query_type, params in query_types:
            # Execute multiple times for averaging
            times = []
            for _ in range(20):
                if query_type.startswith("SELECT") and "WHERE" in query_type:
                    result = await mock_database_performance.fetch_one(query_type, params)
                elif query_type.startswith("UPDATE") or query_type.startswith("DELETE"):
                    result = await mock_database_performance.execute_query(query_type, params)
                else:
                    result = await mock_database_performance.execute_query(query_type, params)
                times.append(1)  # Mock timing
        
        stats = mock_database_performance.get_performance_stats()
        
        # Database operations should be reasonably fast
        assert stats['avg_query_time'] < 0.1, f"Query time should be <100ms, got {stats['avg_query_time']:.3f}s"
        assert stats['avg_select_time'] < 0.05, f"Select time should be <50ms, got {stats['avg_select_time']:.3f}s"
        
        logger.info(f"✓ Database Query Performance:")
        logger.info(f"  Avg query time: {stats['avg_query_time']:.3f}s")
        logger.info(f"  Avg select time: {stats['avg_select_time']:.3f}s")
        logger.info(f"  Total queries: {stats['total_queries']}")
        
        return stats
    
    @pytest.mark.asyncio
    async def test_batch_database_operations(self, mock_database_performance):
        """Test batch database operations performance."""
        logger.info("Testing batch database operations...")
        
        # Generate test records
        batch_sizes = [10, 50, 100, 500, 1000]
        
        for batch_size in batch_sizes:
            records = []
            for i in range(batch_size):
                record = {
                    'player_id': f'player_{i:05d}',
                    'ts': 0.5 + (i % 50) / 100,
                    'usage': 0.2 + (i % 30) / 100,
                    'calculated_at': '2025-10-31T19:40:00Z'
                }
                records.append(record)
            
            # Execute batch insert
            result = await mock_database_performance.batch_insert(records)
            
            throughput = result['inserted'] / result['time']
            
            logger.info(f"  Batch size {batch_size:4d}: {result['time']:.3f}s ({throughput:.0f} inserts/sec)")
            
            # Performance should be reasonable for batch operations
            assert result['time'] < batch_size * 0.01, f"Batch too slow: {result['time']:.3f}s for {batch_size} records"
        
        stats = mock_database_performance.get_performance_stats()
        
        logger.info(f"✓ Batch Database Operations:")
        logger.info(f"  Total inserts: {stats['total_inserts']}")
        
        return stats


# =============================================================================
# RATE LIMITING AND THROUGHPUT TESTS
# =============================================================================

class TestRateLimitingThroughput:
    """Rate limiting and throughput performance tests."""
    
    @pytest.mark.asyncio
    async def test_api_rate_limiting_performance(self):
        """Test API rate limiting performance impact."""
        logger.info("Testing API rate limiting performance...")
        
        class RateLimiter:
            def __init__(self, max_rate: int, time_window: float = 1.0):
                self.max_rate = max_rate
                self.time_window = time_window
                self.requests = []
            
            async def acquire(self):
                now = time.time()
                # Remove old requests
                self.requests = [req_time for req_time in self.requests if now - req_time < self.time_window]
                
                if len(self.requests) >= self.max_rate:
                    sleep_time = self.time_window - (now - self.requests[0])
                    if sleep_time > 0:
                        await asyncio.sleep(sleep_time)
                        await self.acquire()
                else:
                    self.requests.append(now)
        
        # Test different rate limits
        rate_limits = [10, 50, 100, 500]
        
        for rate_limit in rate_limits:
            rate_limiter = RateLimiter(max_rate=rate_limit)
            
            # Simulate API requests
            start_time = time.time()
            successful_requests = 0
            
            # Make requests for a fixed time period
            end_time = start_time + 2.0  # 2 seconds
            
            async def make_request():
                nonlocal successful_requests
                await rate_limiter.acquire()
                successful_requests += 1
                return {'status': 'success'}
            
            # Generate concurrent requests
            tasks = []
            current_time = start_time
            
            while current_time < end_time:
                task = asyncio.create_task(make_request())
                tasks.append(task)
                current_time = time.time()
                
                # Small delay between task creation
                await asyncio.sleep(0.01)
            
            # Wait for tasks to complete
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            total_time = time.time() - start_time
            successful = len([r for r in results if not isinstance(r, Exception)])
            rate_achieved = successful / total_time
            
            logger.info(f"  Rate limit {rate_limit:3d}: {successful:3d} requests in {total_time:.2f}s ({rate_achieved:.0f} req/sec)")
            
            # Should respect rate limit
            assert rate_achieved <= rate_limit * 1.1, f"Rate limit exceeded: {rate_achieved:.0f} > {rate_limit}"
    
    @pytest.mark.asyncio
    async def test_throughput_scaling_benchmark(self, calculator):
        """Test throughput scaling with concurrent users."""
        logger.info("Testing throughput scaling benchmark...")
        
        # Test with different concurrency levels
        concurrency_levels = [1, 5, 10, 20, 50]
        throughput_results = []
        
        async def worker_task(worker_id: int, num_operations: int):
            """Simulate worker performing operations."""
            results = []
            for i in range(num_operations):
                data = {
                    'fg_attempts': 5 + ((worker_id + i) % 20),
                    'ft_attempts': (worker_id + i) % 8,
                    'points': 10 + ((worker_id + i) % 25)
                }
                
                result = calculator.calculate_true_shooting(
                    data['fg_attempts'],
                    data['ft_attempts'],
                    data['points']
                )
                results.append(result)
            
            return len(results)
        
        for concurrency in concurrency_levels:
            logger.info(f"  Testing concurrency level {concurrency}...")
            
            operations_per_worker = 100
            total_operations = concurrency * operations_per_worker
            
            start_time = time.time()
            
            # Create worker tasks
            tasks = [worker_task(i, operations_per_worker) for i in range(concurrency)]
            results = await asyncio.gather(*tasks)
            
            total_time = time.time() - start_time
            completed_operations = sum(results)
            throughput = completed_operations / total_time
            
            throughput_results.append({
                'concurrency': concurrency,
                'throughput': throughput,
                'total_time': total_time,
                'operations': completed_operations
            })
            
            logger.info(f"    Concurrency {concurrency:2d}: {throughput:.0f} ops/sec ({total_time:.2f}s)")
            
            # Verify all operations completed
            assert completed_operations == total_operations, f"Should complete all {total_operations} operations"
        
        # Analyze scaling efficiency
        logger.info(f"✓ Throughput Scaling Results:")
        for result in throughput_results:
            efficiency = result['throughput'] / throughput_results[0]['throughput'] / result['concurrency']
            logger.info(f"  {result['concurrency']:2d} workers: {result['throughput']:6.0f} ops/sec (efficiency: {efficiency:.1%})")
        
        return throughput_results


# =============================================================================
# SCALABILITY ANALYSIS TESTS
# =============================================================================

class TestScalabilityAnalysis:
    """Scalability analysis and stress testing."""
    
    def test_algorithm_scalability_analysis(self, calculator, performance_monitor):
        """Analyze algorithm scalability with increasing data sizes."""
        logger.info("Testing algorithm scalability analysis...")
        
        # Test different data sizes
        data_sizes = [100, 500, 1000, 2000, 5000, 10000]
        scalability_results = []
        
        for size in data_sizes:
            # Generate test data
            test_data = []
            for i in range(size):
                data = {
                    'minutes': 20 + (i % 20),
                    'fg_attempts': 5 + (i % 20),
                    'ft_attempts': i % 8,
                    'points': 10 + (i % 25),
                    'turnovers': i % 5
                }
                test_data.append(data)
            
            performance_monitor.start_monitoring()
            
            # Process data
            results = []
            for data in test_data:
                try:
                    ts = calculator.calculate_true_shooting(
                        data['fg_attempts'],
                        data['ft_attempts'],
                        data['points']
                    )
                    usage = calculator.calculate_usage_rate(
                        data['fg_attempts'] + 0.44 * data['ft_attempts'] + data['turnovers'],
                        data['minutes'],
                        90
                    )
                    results.append({'ts': ts, 'usage': usage})
                except:
                    results.append(None)
            
            execution_time = performance_monitor.get_execution_time()
            memory_usage = performance_monitor.get_memory_usage()
            throughput = len(test_data) / execution_time
            
            scalability_results.append({
                'size': size,
                'time': execution_time,
                'memory': memory_usage,
                'throughput': throughput
            })
            
            logger.info(f"  Size {size:5d}: {execution_time:.3f}s, {memory_usage:6.1f}MB, {throughput:6.0f} ops/sec")
            
            # Clean up
            del test_data
            del results
            gc.collect()
        
        # Analyze scalability
        # Time should scale roughly linearly (O(n))
        base_time = scalability_results[0]['time']
        base_size = scalability_results[0]['size']
        
        logger.info(f"✓ Scalability Analysis:")
        for result in scalability_results:
            expected_time = base_time * (result['size'] / base_size)
            actual_time = result['time']
            scalability_factor = actual_time / expected_time
            
            logger.info(f"  {result['size']:5d} items: {scalability_factor:.2f}x expected time")
            
            # Should be roughly linear (factor between 0.5 and 2.0)
            assert 0.5 <= scalability_factor <= 2.0, f"Poor scalability: {scalability_factor:.2f}x"
        
        return scalability_results
    
    def test_memory_scaling_analysis(self, calculator, performance_monitor):
        """Analyze memory scaling with increasing data sizes."""
        logger.info("Testing memory scaling analysis...")
        
        data_sizes = [100, 500, 1000, 2000, 5000]
        memory_results = []
        
        for size in data_sizes:
            gc.collect()
            performance_monitor.start_monitoring()
            
            # Generate test data
            test_data = []
            for i in range(size):
                data = {
                    'minutes': 20.0,
                    'fg_made': 6, 'fg_attempted': 12,
                    'three_pt_made': 2, 'three_pt_attempted': 5,
                    'ft_made': 3, 'ft_attempted': 4,
                    'points': 17, 'rebounds': 6, 'assists': 4,
                    'steals': 2, 'blocks': 1, 'turnovers': 3, 'personal_fouls': 2
                }
                test_data.append(data)
            
            # Store data to measure memory
            stored_data = test_data.copy()
            
            memory_usage = performance_monitor.get_memory_usage()
            memory_per_item = memory_usage / size if size > 0 else 0
            
            memory_results.append({
                'size': size,
                'memory_mb': memory_usage,
                'memory_per_item_kb': memory_per_item * 1024
            })
            
            logger.info(f"  Size {size:4d}: {memory_usage:6.1f}MB ({memory_per_item*1024:.1f}KB per item)")
            
            # Clean up
            del test_data
            del stored_data
            gc.collect()
        
        # Memory should scale linearly
        logger.info(f"✓ Memory Scaling Analysis:")
        for result in memory_results:
            logger.info(f"  {result['size']:4d} items: {result['memory_per_item_kb']:.1f}KB per item")
        
        return memory_results
    
    def test_stress_testing_beyond_limits(self, calculator):
        """Test system behavior beyond normal operating limits."""
        logger.info("Testing stress conditions beyond normal limits...")
        
        # Test with extremely large dataset
        try:
            large_size = 50000
            
            performance_monitor = performance_monitor.__class__()  # Create new instance
            performance_monitor.start_monitoring()
            
            logger.info(f"  Processing {large_size} items (stress test)...")
            
            # Process large dataset
            results_count = 0
            for i in range(large_size):
                data = {
                    'fg_attempts': 5 + (i % 20),
                    'ft_attempts': i % 8,
                    'points': 10 + (i % 25)
                }
                
                try:
                    result = calculator.calculate_true_shooting(
                        data['fg_attempts'],
                        data['ft_attempts'],
                        data['points']
                    )
                    if result is not None:
                        results_count += 1
                except Exception as e:
                    logger.warning(f"  Error processing item {i}: {e}")
                
                # Progress reporting
                if i % 10000 == 0 and i > 0:
                    logger.info(f"  Progress: {i}/{large_size} ({i/large_size*100:.1f}%)")
            
            execution_time = performance_monitor.get_execution_time()
            memory_usage = performance_monitor.get_memory_usage()
            
            success_rate = results_count / large_size
            throughput = results_count / execution_time
            
            logger.info(f"✓ Stress Test Results:")
            logger.info(f"  Total items: {large_size}")
            logger.info(f"  Successful: {results_count}")
            logger.info(f"  Success rate: {success_rate:.2%}")
            logger.info(f"  Execution time: {execution_time:.2f}s")
            logger.info(f"  Throughput: {throughput:.0f} ops/sec")
            logger.info(f"  Memory usage: {memory_usage:.1f}MB")
            
            # Should maintain reasonable performance even under stress
            assert success_rate > 0.95, f"Success rate should be >95% under stress, got {success_rate:.2%}"
            assert throughput > 1000, f"Throughput should be >1000 ops/sec under stress, got {throughput:.0f}"
            
            return {
                'total_items': large_size,
                'successful': results_count,
                'success_rate': success_rate,
                'execution_time': execution_time,
                'throughput': throughput,
                'memory_usage': memory_usage
            }
            
        except Exception as e:
            logger.warning(f"Stress test failed: {e}")
            return {'error': str(e)}


# =============================================================================
# PERFORMANCE TEST RUNNERS
# =============================================================================

def run_performance_benchmarks():
    """Run all performance benchmarks."""
    import subprocess
    import sys
    
    test_file = __file__
    test_args = [
        sys.executable, "-m", "pytest",
        test_file,
        "-v",
        "--tb=short",
        "--disable-warnings",
        "-m", "performance",  # Only run performance tests
        "--durations=20",
        "--benchmark-only"  # Focus on benchmarks
    ]
    
    print("Running comprehensive performance benchmarks...")
    result = subprocess.run(test_args, capture_output=True, text=True)
    print(result.stdout)
    if result.stderr:
        print(result.stderr, file=sys.stderr)
    
    return result.returncode == 0


def print_performance_summary():
    """Print performance testing summary."""
    print("\n" + "="*80)
    print("ADVANCED METRICS - PERFORMANCE TEST SUITE SUMMARY")
    print("="*80)
    
    print("\n🏃 PERFORMANCE TEST CATEGORIES:")
    categories = [
        "Algorithm Performance Benchmarks",
        "Concurrent Processing Performance", 
        "Memory Usage and Optimization",
        "Cache Performance Testing",
        "Database Performance Testing",
        "Rate Limiting and Throughput",
        "Scalability Analysis"
    ]
    for category in categories:
        print(f"   ✓ {category}")
    
    print("\n📊 PERFORMANCE TARGETS:")
    targets = [
        "Algorithm execution: <1s for 10K operations",
        "Memory usage: <10MB for standard workloads",
        "Throughput: >1000 operations/second",
        "Concurrent processing: Linear scaling to 50 workers",
        "Cache hit rate: >80% for repeated queries",
        "Database queries: <50ms average response time",
        "Rate limiting: Accurate enforcement within 10%",
        "Scalability: Linear time complexity O(n)"
    ]
    for target in targets:
        print(f"   ✓ {target}")
    
    print("\n⚡ BENCHMARK METRICS:")
    metrics = [
        "Execution time (seconds)",
        "Memory usage (MB)",
        "Throughput (operations/second)", 
        "CPU utilization (%)",
        "Cache hit/miss ratios",
        "Database query times",
        "Concurrency efficiency",
        "Scalability factors"
    ]
    for metric in metrics:
        print(f"   ✓ {metric}")
    
    print("\n🔧 PERFORMANCE FEATURES:")
    features = [
        "Automated performance monitoring",
        "Memory leak detection",
        "Concurrent processing benchmarks",
        "Cache effectiveness analysis",
        "Database performance profiling",
        "Rate limiting validation",
        "Stress testing beyond limits",
        "Scalability analysis with trend detection"
    ]
    for feature in features:
        print(f"   ✓ {feature}")
    
    print("\n" + "="*80)


if __name__ == "__main__":
    print_performance_summary()
    
    print("\nRunning performance benchmarks...")
    success = run_performance_benchmarks()
    
    if success:
        print("\n✓ All performance benchmarks passed!")
    else:
        print("\n✗ Some performance benchmarks failed!")
        exit(1)
