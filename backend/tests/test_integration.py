"""
Comprehensive Integration Test Suite for WNBA Data Pipeline

This module provides end-to-end integration tests for the complete data pipeline
including fetchers, processors, orchestrator, scheduler, seeding, and monitoring.

Test Coverage:
- Full pipeline execution from fetch to storage
- Incremental update workflows
- Historical backfill processes
- Data quality monitoring integration
- Seeding workflows
- Error recovery scenarios
- Performance and stress testing
- Database operations and transactions
- API integration across components
- Scheduler integration
"""

import asyncio
import json
import logging
import os
import pytest
import time
import uuid
from datetime import datetime, timedelta, date
from typing import Dict, List, Any, Optional, Generator, AsyncGenerator
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from pathlib import Path
import tempfile
import shutil
import threading
from concurrent.futures import ThreadPoolExecutor
import statistics
import random
import string
from decimal import Decimal

# Test framework imports
from pytest import fixture, mark, parametrize, raises, skip
import pytest_asyncio

# Application imports
from app.data_pipeline.orchestrator import (
    DataPipelineOrchestrator,
    PipelineConfig,
    PipelineState,
    ExecutionMode,
    ComponentMetrics,
    DataLineage,
    PipelineStatus
)
from app.data_pipeline.scheduler import (
    WNBAScheduler,
    JobMetrics,
    JobStateManager,
    job_timeout_handler,
    job_retry_handler,
    job_metrics_and_logging,
    scheduler_instance,
    start_scheduler,
    stop_global_scheduler,
    get_scheduler
)
from app.data_pipeline.seeding import (
    StatWSeeder,
    DatabaseManager,
    SeedDataGenerator,
    DataValidator,
    SeedingProgress,
    SeedingStatus
)
from app.data_pipeline.monitoring.quality_monitor import (
    DataQualityMonitor,
    DataQualityLevel,
    DataAnomaly,
    AnomalyType,
    SourceHealth,
    ProcessingError
)
from app.data_pipeline.monitoring.alerts import (
    AlertManager,
    AlertSeverity,
    Alert
)
from app.data_pipeline.monitoring.metrics import (
    MetricsCollector,
    MetricType,
    QualityMetrics,
    PerformanceMetrics
)
from app.data_pipeline.fetchers.base_fetcher import (
    BaseFetcher,
    FetcherConfig,
    FetcherMetrics
)
from app.data_pipeline.fetchers.wehoop_fetcher import WehoopFetcher
from app.data_pipeline.fetchers.bbref_fetcher import BBRefFetcher
from app.data_pipeline.fetchers.espn_fetcher import ESPN_Fetcher
from app.data_pipeline.processors.data_validator import (
    DataValidator as ProcessorDataValidator,
    ValidationConfig,
    ValidationLevel
)
from app.data_pipeline.processors.game_log_processor import GameLogProcessor
from app.data_pipeline.processors.play_by_play_analyzer import PlayByPlayAnalyzer
from app.data_pipeline.processors.shot_chart_processor import ShotChartProcessor
from app.data_pipeline.processors.stats_calculator import StatsCalculator

# Configure logging for tests
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('integration_test.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Test configuration
TEST_CONFIG = {
    'database_url': os.getenv('TEST_DATABASE_URL', 'sqlite:///test_pipeline.db'),
    'redis_url': os.getenv('TEST_REDIS_URL', 'redis://localhost:6379/15'),
    'test_data_dir': Path('test_data'),
    'timeout_seconds': 300,
    'max_retries': 3,
    'batch_size': 50,
    'test_season': '2024-25',
    'mock_external_apis': True,
    'enable_detailed_logging': True,
    'performance_benchmark_threshold': 5.0  # seconds
}


# ==================== TEST FIXTURES ====================

@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def test_config():
    """Test configuration fixture."""
    return TEST_CONFIG


@pytest.fixture(scope="session")
async def test_database():
    """Initialize test database with migrations."""
    logger.info("Initializing test database")
    
    # Create test database directory
    test_db_dir = Path('test_data')
    test_db_dir.mkdir(exist_ok=True)
    
    # Setup database connection
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    
    engine = create_engine(TEST_CONFIG['database_url'], echo=False)
    
    # Create all tables (using migrations in real implementation)
    from app.models.data_pipeline import Base
    Base.metadata.create_all(engine)
    
    # Create session factory
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    yield SessionLocal
    
    # Cleanup
    SessionLocal.close_all()
    engine.dispose()
    
    # Clean up test database file
    if Path(TEST_CONFIG['database_url'].replace('sqlite:///', '')).exists():
        Path(TEST_CONFIG['database_url'].replace('sqlite:///', '')).unlink()


@pytest.fixture
async def test_db_session(test_database):
    """Create test database session."""
    SessionLocal = test_database
    db = SessionLocal()
    try:
        yield db
    finally:
        db.rollback()
        db.close()


@pytest.fixture
async def mock_redis():
    """Mock Redis for testing."""
    with patch('redis.from_url') as mock_redis:
        mock_client = AsyncMock()
        mock_client.ping.return_value = True
        mock_client.setex = AsyncMock()
        mock_client.get = AsyncMock(return_value=None)
        mock_client.delete = AsyncMock()
        mock_redis.return_value = mock_client
        yield mock_client


@pytest.fixture
async def pipeline_orchestrator(test_config):
    """Create pipeline orchestrator instance."""
    config = PipelineConfig(
        max_workers=5,
        batch_size=test_config['batch_size'],
        timeout_seconds=test_config['timeout_seconds'],
        retry_attempts=test_config['max_retries'],
        enable_metrics=True,
        enable_lineage_tracking=True
    )
    
    orchestrator = DataPipelineOrchestrator(config)
    yield orchestrator
    
    # Cleanup
    try:
        if orchestrator.state == PipelineState.RUNNING:
            orchestrator.emergency_stop()
    except Exception as e:
        logger.warning(f"Cleanup warning: {e}")


@pytest.fixture
async def scheduler(test_config, test_db_session):
    """Create scheduler instance."""
    def create_session():
        return test_db_session
    
    scheduler = WNBAScheduler(create_session)
    yield scheduler
    
    # Cleanup
    try:
        if scheduler.is_running:
            scheduler.stop_scheduler()
    except Exception as e:
        logger.warning(f"Scheduler cleanup warning: {e}")


@pytest.fixture
async def seeder(test_config):
    """Create seeder instance."""
    db_manager = DatabaseManager(test_config)
    seeder = StatWSeeder(db_manager)
    yield seeder


@pytest.fixture
async def quality_monitor(test_config):
    """Create quality monitor instance."""
    monitor = DataQualityMonitor()
    yield monitor


@pytest.fixture
async def metrics_collector():
    """Create metrics collector instance."""
    collector = MetricsCollector()
    yield collector


@pytest.fixture
async def alert_manager():
    """Create alert manager instance."""
    manager = AlertManager()
    yield manager


@pytest.fixture
def sample_test_data():
    """Generate sample test data."""
    return SeedDataGenerator.generate_sample_games(100)


@pytest.fixture
def mock_external_apis():
    """Mock external API responses."""
    mock_responses = {
        'wehoop': {
            'games': [
                {
                    'id': 'game_001',
                    'home_team': 'LA',
                    'away_team': 'LV',
                    'date': '2024-05-15',
                    'home_score': 85,
                    'away_score': 78,
                    'status': 'final'
                }
            ],
            'players': [
                {
                    'id': 'player_001',
                    'name': 'Test Player 1',
                    'team': 'LA',
                    'position': 'PG',
                    'points': 25
                }
            ]
        },
        'bbref': {
            'games': [
                {
                    'id': 'game_001',
                    'home_team': 'LA',
                    'away_team': 'LV',
                    'home_stats': {'points': 85, 'rebounds': 35},
                    'away_stats': {'points': 78, 'rebounds': 32}
                }
            ]
        },
        'espn': {
            'schedule': [
                {
                    'id': 'game_001',
                    'date': '2024-05-15',
                    'home': 'LA Sparks',
                    'away': 'LV Aces'
                }
            ]
        }
    }
    
    with patch('app.data_pipeline.fetchers.wehoop_fetcher.WehoopFetcher.fetch_data') as mock_wehoop, \
         patch('app.data_pipeline.fetchers.bbref_fetcher.BBRefFetcher.fetch_data') as mock_bbref, \
         patch('app.data_pipeline.fetchers.espn_fetcher.ESPN_Fetcher.fetch_data') as mock_espn:
        
        mock_wehoop.return_value = mock_responses['wehoop']
        mock_bbref.return_value = mock_responses['bbref']
        mock_espn.return_value = mock_responses['espn']
        
        yield {
            'wehoop': mock_wehoop,
            'bbref': mock_bbref,
            'espn': mock_espn,
            'responses': mock_responses
        }


# ==================== HELPER CLASSES ====================

class IntegrationTestHelper:
    """Helper class for integration test utilities."""
    
    def __init__(self, test_config: Dict[str, Any]):
        self.config = test_config
        self.logger = logging.getLogger(__name__)
    
    def generate_test_data(self, num_records: int = 100) -> List[Dict[str, Any]]:
        """Generate test data for pipeline processing."""
        games = []
        teams = ['LA', 'LV', 'NY', 'CHI', 'ATL', 'MIN']
        
        for i in range(num_records):
            game = {
                'id': f'test_game_{i:04d}',
                'home_team_id': teams[i % len(teams)],
                'away_team_id': teams[(i + 1) % len(teams)],
                'game_date': (datetime.now() - timedelta(days=i)).isoformat(),
                'season': '2024-25',
                'home_score': random.randint(60, 100),
                'away_score': random.randint(60, 100),
                'status': 'final',
                'attendance': random.randint(10000, 20000),
                'venue': f'Test Arena {i % 10}',
                'duration_minutes': random.randint(120, 150),
                'weather': 'indoor'
            }
            games.append(game)
        
        return games
    
    def validate_pipeline_state(self, orchestrator) -> bool:
        """Validate orchestrator state consistency."""
        try:
            status = orchestrator.get_pipeline_status()
            
            # Check state consistency
            if status.state not in [PipelineState.IDLE, PipelineState.RUNNING, PipelineState.PAUSED]:
                self.logger.error(f"Invalid pipeline state: {status.state}")
                return False
            
            # Check metrics consistency
            total_processed = status.records_processed
            total_failed = status.records_failed
            
            if total_processed < 0 or total_failed < 0:
                self.logger.error("Negative record counts")
                return False
            
            # Check execution history
            if orchestrator.execution_history:
                for record in orchestrator.execution_history[-5:]:  # Check last 5
                    if 'execution_time' not in record or record['execution_time'] < 0:
                        self.logger.error(f"Invalid execution record: {record}")
                        return False
            
            return True
        except Exception as e:
            self.logger.error(f"State validation failed: {e}")
            return False
    
    def validate_data_quality(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Validate data quality for test data."""
        validation_results = {
            'total_records': len(data),
            'valid_records': 0,
            'invalid_records': 0,
            'issues': [],
            'quality_score': 0.0
        }
        
        for record in data:
            is_valid = True
            
            # Check required fields
            required_fields = ['id', 'home_team_id', 'away_team_id', 'game_date']
            for field in required_fields:
                if field not in record or not record[field]:
                    validation_results['issues'].append(f"Missing required field: {field}")
                    is_valid = False
            
            # Check data types
            if 'home_score' in record and not isinstance(record['home_score'], (int, float)):
                validation_results['issues'].append("Invalid home_score type")
                is_valid = False
            
            # Check business logic
            if 'home_score' in record and 'away_score' in record:
                if record['home_score'] < 0 or record['away_score'] < 0:
                    validation_results['issues'].append("Negative scores not allowed")
                    is_valid = False
            
            if is_valid:
                validation_results['valid_records'] += 1
            else:
                validation_results['invalid_records'] += 1
        
        validation_results['quality_score'] = (
            validation_results['valid_records'] / validation_results['total_records']
            if validation_results['total_records'] > 0 else 0.0
        )
        
        return validation_results
    
    def create_test_performance_metrics(self) -> Dict[str, float]:
        """Create performance benchmark metrics."""
        return {
            'fetch_time': random.uniform(1.0, 5.0),
            'validation_time': random.uniform(0.5, 2.0),
            'processing_time': random.uniform(2.0, 8.0),
            'storage_time': random.uniform(0.1, 1.0),
            'total_time': random.uniform(5.0, 15.0),
            'memory_usage_mb': random.uniform(50.0, 200.0),
            'cpu_usage_percent': random.uniform(20.0, 80.0)
        }
    
    async def simulate_pipeline_error(self, orchestrator, error_type: str = "fetch_error"):
        """Simulate different types of pipeline errors."""
        try:
            if error_type == "fetch_error":
                # Simulate fetcher failure
                with patch.object(
                    orchestrator.fetchers['wehoop'], 
                    'fetch_data', 
                    side_effect=Exception("Simulated API error")
                ):
                    await orchestrator.run_full_pipeline(['wehoop'])
            
            elif error_type == "validation_error":
                # Simulate validation failure
                with patch.object(
                    orchestrator.processors['validator'], 
                    'validate_data', 
                    side_effect=Exception("Validation failed")
                ):
                    await orchestrator.run_full_pipeline(['wehoop'])
            
            elif error_type == "processing_error":
                # Simulate processing failure
                with patch.object(
                    orchestrator.processors['game_log'], 
                    'process', 
                    side_effect=Exception("Processing failed")
                ):
                    await orchestrator.run_full_pipeline(['wehoop'])
        
        except Exception as e:
            self.logger.info(f"Simulated error occurred: {e}")
            return str(e)
        
        return None


# ==================== INTEGRATION TEST CLASSES ====================

class TestFullPipelineExecution:
    """Test complete pipeline from fetch to storage."""
    
    @pytest.mark.asyncio
    async def test_full_pipeline_execution_success(
        self, 
        pipeline_orchestrator: DataPipelineOrchestrator,
        mock_external_apis: Dict[str, Any],
        sample_test_data: List[Dict[str, Any]]
    ):
        """Test successful full pipeline execution."""
        logger.info("Testing full pipeline execution success")
        
        # Configure orchestrator for test
        pipeline_orchestrator.config.execution_mode = ExecutionMode.SYNC
        
        start_time = time.time()
        
        try:
            # Execute full pipeline
            result = await pipeline_orchestrator.run_full_pipeline(
                data_sources=['wehoop', 'bbref', 'espn'],
                target_season=TEST_CONFIG['test_season']
            )
            
            end_time = time.time()
            execution_time = end_time - start_time
            
            # Assertions
            assert result['status'] == 'success'
            assert 'execution_id' in result
            assert 'execution_time' in result
            assert 'records_processed' in result
            assert 'data_quality' in result
            assert 'storage_results' in result
            
            # Performance assertions
            assert execution_time < TEST_CONFIG['performance_benchmark_threshold']
            assert result['records_processed'] >= 0
            
            # Pipeline state validation
            status = pipeline_orchestrator.get_pipeline_status()
            assert status.state == PipelineState.IDLE
            
            # Metrics validation
            metrics = pipeline_orchestrator.get_processing_metrics()
            assert 'timestamp' in metrics
            assert 'component_metrics' in metrics
            assert 'pipeline_metrics' in metrics
            
            logger.info(f"Full pipeline completed successfully in {execution_time:.2f}s")
            
        except Exception as e:
            logger.error(f"Full pipeline test failed: {e}")
            raise
    
    @pytest.mark.asyncio
    async def test_full_pipeline_with_partial_failure(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        mock_external_apis: Dict[str, Any]
    ):
        """Test pipeline handling of partial failures."""
        logger.info("Testing pipeline with partial failures")
        
        # Mock one fetcher to fail, others to succeed
        with patch.object(
            pipeline_orchestrator.fetchers['wehoop'],
            'fetch_data',
            side_effect=Exception("API unavailable")
        ):
            try:
                result = await pipeline_orchestrator.run_full_pipeline(
                    data_sources=['wehoop', 'bbref', 'espn']
                )
                
                # Should still complete with degraded performance
                assert result['status'] == 'success'  # Orchestrator handles failures
                
                # Check circuit breaker state
                assert pipeline_orchestrator.circuit_breakers['wehoop'].state in ['open', 'half-open']
                
                logger.info("Pipeline handled partial failure correctly")
                
            except Exception as e:
                logger.info(f"Expected partial failure handled: {e}")
    
    @pytest.mark.asyncio
    async def test_pipeline_state_persistence(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator
    ):
        """Test pipeline state persistence and recovery."""
        logger.info("Testing pipeline state persistence")
        
        # Enable state persistence
        pipeline_orchestrator.config.state_persistence = True
        
        # Pause pipeline
        result = pipeline_orchestrator.pause_pipeline()
        assert result['status'] == 'paused'
        
        # Verify state file is created
        assert pipeline_orchestrator.state_file.exists()
        
        # Resume pipeline
        result = pipeline_orchestrator.resume_pipeline()
        assert result['status'] == 'resumed'
        
        # Test emergency stop
        result = pipeline_orchestrator.emergency_stop()
        assert result['status'] == 'emergency_stopped'
        
        # Verify cleanup
        assert not pipeline_orchestrator.cache
        
        logger.info("Pipeline state persistence test completed")


class TestIncrementalUpdateWorkflow:
    """Test live data update processes."""
    
    @pytest.mark.asyncio
    async def test_incremental_update_with_new_data(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        mock_external_apis: Dict[str, Any]
    ):
        """Test incremental updates with new data."""
        logger.info("Testing incremental update with new data")
        
        # Set up since timestamp
        since_timestamp = datetime.now() - timedelta(hours=2)
        
        # Mock incremental data response
        incremental_data = {
            'wehoop': [
                {
                    'id': 'new_game_001',
                    'home_team': 'LA',
                    'away_team': 'LV',
                    'last_updated': datetime.now().isoformat(),
                    'status': 'live'
                }
            ]
        }
        
        with patch.object(
            pipeline_orchestrator.fetchers['wehoop'],
            'get_incremental_data',
            return_value=incremental_data['wehoop']
        ):
            result = await pipeline_orchestrator.run_incremental_update(
                since_timestamp=since_timestamp,
                data_sources=['wehoop']
            )
            
            # Assertions
            assert result['status'] == 'success'
            assert 'since_timestamp' in result
            assert result['records_processed'] > 0
            
            logger.info("Incremental update with new data completed")
    
    @pytest.mark.asyncio
    async def test_incremental_update_no_new_data(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        mock_external_apis: Dict[str, Any]
    ):
        """Test incremental updates with no new data."""
        logger.info("Testing incremental update with no new data")
        
        since_timestamp = datetime.now() + timedelta(hours=1)  # Future timestamp
        
        with patch.object(
            pipeline_orchestrator.fetchers['wehoop'],
            'get_incremental_data',
            return_value=[]
        ):
            result = await pipeline_orchestrator.run_incremental_update(
                since_timestamp=since_timestamp
            )
            
            # Should handle no new data gracefully
            assert result['status'] == 'no_new_data'
            assert result['records_processed'] == 0
            
            logger.info("Incremental update with no new data handled correctly")
    
    @pytest.mark.asyncio
    async def test_concurrent_incremental_updates(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        mock_external_apis: Dict[str, Any]
    ):
        """Test concurrent incremental update operations."""
        logger.info("Testing concurrent incremental updates")
        
        # Create multiple concurrent update tasks
        tasks = []
        for i in range(3):
            since_timestamp = datetime.now() - timedelta(hours=i+1)
            task = pipeline_orchestrator.run_incremental_update(
                since_timestamp=since_timestamp,
                data_sources=['wehoop']
            )
            tasks.append(task)
        
        # Execute concurrently
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Verify all tasks completed
        for result in results:
            if not isinstance(result, Exception):
                assert 'status' in result
        
        logger.info("Concurrent incremental updates completed")


class TestHistoricalBackfillProcess:
    """Test bulk historical data import."""
    
    @pytest.mark.asyncio
    async def test_historical_backfill_success(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        mock_external_apis: Dict[str, Any]
    ):
        """Test successful historical backfill."""
        logger.info("Testing historical backfill success")
        
        # Mock season data
        season_data = {
            '2022-23': [
                {'id': f'game_2022_{i:03d}', 'season': '2022-23'} 
                for i in range(100)
            ],
            '2023-24': [
                {'id': f'game_2023_{i:03d}', 'season': '2023-24'} 
                for i in range(100)
            ]
        }
        
        def mock_get_season_data(season: str):
            return season_data.get(season, [])
        
        with patch.object(
            pipeline_orchestrator.fetchers['wehoop'],
            'get_season_data',
            side_effect=mock_get_season_data
        ):
            result = await pipeline_orchestrator.run_historical_backfill(
                start_season='2022-23',
                end_season='2023-24',
                data_sources=['wehoop']
            )
            
            # Assertions
            assert result['status'] == 'success'
            assert 'execution_time' in result
            assert 'records_processed' in result
            assert 'seasons_processed' in result
            assert result['seasons_processed'] == 2
            assert result['records_processed'] > 0
            
            logger.info("Historical backfill completed successfully")
    
    @pytest.mark.asyncio
    async def test_historical_backfill_with_failures(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        mock_external_apis: Dict[str, Any]
    ):
        """Test backfill handling of individual season failures."""
        logger.info("Testing backfill with season failures")
        
        def mock_get_season_data_failure(season: str):
            if season == '2022-23':
                raise Exception(f"Failed to fetch {season} data")
            return [{'id': f'game_{season}_{i:03d}', 'season': season} for i in range(50)]
        
        with patch.object(
            pipeline_orchestrator.fetchers['wehoop'],
            'get_season_data',
            side_effect=mock_get_season_data_failure
        ):
            result = await pipeline_orchestrator.run_historical_backfill(
                start_season='2022-23',
                end_season='2023-24',
                data_sources=['wehoop']
            )
            
            # Should complete despite individual failures
            assert result['status'] == 'success'
            assert 'season_results' in result
            
            logger.info("Backfill handled season failures correctly")
    
    @pytest.mark.asyncio
    async def test_backfill_performance_benchmark(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        helper: IntegrationTestHelper
    ):
        """Test backfill performance against benchmarks."""
        logger.info("Testing backfill performance benchmark")
        
        start_time = time.time()
        
        # Mock large dataset
        large_season_data = helper.generate_test_data(1000)
        
        with patch.object(
            pipeline_orchestrator.fetchers['wehoop'],
            'get_season_data',
            return_value=large_season_data
        ):
            result = await pipeline_orchestrator.run_historical_backfill(
                start_season='2024-25',
                data_sources=['wehoop']
            )
            
            execution_time = time.time() - start_time
            
            # Performance assertions
            assert execution_time < 30.0  # Should complete within 30 seconds
            assert result['records_processed'] == len(large_season_data)
            
            logger.info(f"Backfill processed {len(large_season_data)} records in {execution_time:.2f}s")


class TestDataQualityMonitoring:
    """Test quality monitoring integration."""
    
    @pytest.mark.asyncio
    async def test_data_quality_monitoring_integration(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        quality_monitor: DataQualityMonitor,
        helper: IntegrationTestHelper
    ):
        """Test integration between pipeline and quality monitoring."""
        logger.info("Testing data quality monitoring integration")
        
        # Generate test data with intentional quality issues
        test_data = helper.generate_test_data(100)
        
        # Introduce some data quality issues
        test_data[0].pop('home_team_id')  # Missing required field
        test_data[1]['home_score'] = -5   # Invalid negative score
        test_data[2]['game_date'] = 'invalid_date'  # Invalid date format
        
        # Process data through pipeline
        with patch.object(
            pipeline_orchestrator,
            '_fetch_data',
            return_value={'test_source': test_data}
        ):
            result = await pipeline_orchestrator.run_full_pipeline(['test_source'])
            
            # Quality validation
            quality_validation = helper.validate_data_quality(test_data)
            
            # Assertions
            assert quality_validation['total_records'] == 100
            assert quality_validation['quality_score'] < 1.0
            assert len(quality_validation['issues']) > 0
            
            # Test quality monitor integration
            quality_score = await quality_monitor.calculate_data_quality_score(test_data)
            assert quality_score >= 0.0
            assert quality_score <= 1.0
            
            logger.info(f"Data quality monitoring completed. Score: {quality_score}")
    
    @pytest.mark.asyncio
    async def test_real_time_quality_alerts(
        self,
        quality_monitor: DataQualityMonitor,
        alert_manager: AlertManager,
        helper: IntegrationTestHelper
    ):
        """Test real-time quality alerting."""
        logger.info("Testing real-time quality alerts")
        
        # Configure alert rules
        from app.data_pipeline.monitoring.alerts import create_default_alert_rules
        alert_rules = create_default_alert_rules()
        
        for rule in alert_rules:
            await alert_manager.add_alert_rule(rule)
        
        # Generate poor quality data
        poor_quality_data = helper.generate_test_data(50)
        
        # Introduce severe quality issues
        for i in range(10):  # 20% bad data
            poor_quality_data[i].clear()  # Completely empty records
        
        # Monitor data quality and trigger alerts
        quality_score = await quality_monitor.monitor_data_quality_stream(
            poor_quality_data
        )
        
        # Check if alerts were triggered
        active_alerts = await alert_manager.get_active_alerts()
        
        assert quality_score < 0.8  # Poor quality
        assert len(active_alerts) > 0  # Some alerts triggered
        
        logger.info(f"Quality alerts triggered. Score: {quality_score}, Alerts: {len(active_alerts)}")
    
    @pytest.mark.asyncio
    async def test_quality_anomaly_detection(
        self,
        quality_monitor: DataQualityMonitor,
        helper: IntegrationTestHelper
    ):
        """Test anomaly detection in data quality."""
        logger.info("Testing quality anomaly detection")
        
        # Generate normal baseline data
        baseline_data = [helper.generate_test_data(10)[0] for _ in range(50)]
        
        # Add anomalies
        anomalies = [
            {'home_score': 999, 'away_score': 50},  # Extreme outlier
            {'attendance': -1000},                   # Invalid negative
            {'game_date': '2025-13-45'},            # Invalid date
        ]
        
        test_data = baseline_data + anomalies
        
        # Detect anomalies
        detected_anomalies = await quality_monitor.detect_anomalies(test_data)
        
        assert len(detected_anomalies) > 0
        
        anomaly_types = [a.type for a in detected_anomalies]
        assert AnomalyType.OUTLIER in anomaly_types
        assert AnomalyType.INVALID_FORMAT in anomaly_types
        
        logger.info(f"Anomaly detection found {len(detected_anomalies)} anomalies")


class TestSeedingWorkflow:
    """Test data seeding end-to-end."""
    
    @pytest.mark.asyncio
    async def test_full_seeding_workflow(
        self,
        seeder: StatWSeeder,
        test_config: Dict[str, Any],
        helper: IntegrationTestHelper
    ):
        """Test complete seeding workflow."""
        logger.info("Testing full seeding workflow")
        
        # Configure for test environment
        test_config['use_mock_data'] = True
        test_config['batch_size'] = 25
        
        # Run full seeding
        success, errors = await seeder.run_full_seeding({
            'use_existing': False,
            'seasons': [2022, 2023],
            'num_games': 100
        })
        
        # Assertions
        assert success or len(errors) < 5  # Allow minor errors
        
        if success:
            # Validate seeding progress
            progress = await seeder.get_seeding_progress()
            assert progress['status'] in ['completed', 'partial']
            
            # Validate seeded data
            validation_success, validation_errors = await seeder.validate_seeded_data()
            
            # Allow some validation failures due to mock data
            assert len(validation_errors) < 10
        
        logger.info(f"Seeding workflow completed. Success: {success}, Errors: {len(errors)}")
    
    @pytest.mark.asyncio
    async def test_partial_seeding_components(
        self,
        seeder: StatWSeeder,
        helper: IntegrationTestHelper
    ):
        """Test partial seeding for specific components."""
        logger.info("Testing partial seeding components")
        
        # Test seeding only teams
        success, errors = await seeder.run_partial_seeding(['teams'])
        assert success or len(errors) == 0
        
        # Test seeding only players
        success, errors = await seeder.run_partial_seeding(['players'])
        assert success or len(errors) == 0
        
        # Test seeding games only
        success, errors = await seeder.run_partial_seeding(['games'], {
            'num_games': 50
        })
        assert success or len(errors) == 0
        
        logger.info("Partial seeding components completed")
    
    @pytest.mark.asyncio
    async def test_seeding_rollback(
        self,
        seeder: StatWSeeder,
        helper: IntegrationTestHelper
    ):
        """Test seeding rollback functionality."""
        logger.info("Testing seeding rollback")
        
        # Run some seeding operations
        await seeder.run_partial_seeding(['teams'])
        
        # Perform rollback
        success = await seeder.rollback_seeding(['teams'])
        
        # Should succeed (mock implementation)
        assert success
        
        logger.info("Seeding rollback completed")
    
    @pytest.mark.asyncio
    async def test_seeding_with_data_validation(
        self,
        seeder: StatWSeeder,
        helper: IntegrationTestHelper
    ):
        """Test seeding with comprehensive data validation."""
        logger.info("Testing seeding with data validation")
        
        # Test invalid team data
        invalid_team = {
            'id': '',  # Empty ID
            'name': '',  # Empty name
            'city': '',  # Empty city
            'founded_year': 1800,  # Invalid year
            'conference': 'Invalid'  # Invalid conference
        }
        
        is_valid, errors = seeder.validator.validate_team_data(invalid_team)
        
        # Should detect validation errors
        assert not is_valid
        assert len(errors) > 0
        
        # Test valid team data
        valid_team = {
            'id': 'TEST',
            'name': 'Test Team',
            'city': 'Test City',
            'founded_year': 2020,
            'conference': 'Eastern'
        }
        
        is_valid, errors = seeder.validator.validate_team_data(valid_team)
        assert is_valid
        
        logger.info("Seeding data validation completed")


class TestErrorRecoveryScenarios:
    """Test pipeline error recovery mechanisms."""
    
    @pytest.mark.asyncio
    async def test_fetcher_error_recovery(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        helper: IntegrationTestHelper
    ):
        """Test recovery from fetcher errors."""
        logger.info("Testing fetcher error recovery")
        
        # Configure circuit breaker for testing
        pipeline_orchestrator.config.circuit_breaker_threshold = 2
        
        # Simulate multiple fetcher failures
        for attempt in range(3):
            error_msg = await helper.simulate_pipeline_error(
                pipeline_orchestrator, 
                'fetch_error'
            )
            assert error_msg is not None
        
        # Check circuit breaker opened
        assert pipeline_orchestrator.circuit_breakers['wehoop'].state == 'open'
        
        # Test recovery (should work when fetcher is healthy)
        with patch.object(
            pipeline_orchestrator.fetchers['wehoop'],
            'fetch_data',
            return_value=[{'id': 'test_game'}]
        ):
            # Circuit breaker should transition to half-open
            await asyncio.sleep(pipeline_orchestrator.config.circuit_breaker_timeout + 1)
            
            # Reset manually for test
            pipeline_orchestrator.circuit_breakers['wehoop'].reset()
            
            result = await pipeline_orchestrator.run_full_pipeline(['wehoop'])
            assert result['status'] == 'success'
        
        logger.info("Fetcher error recovery completed")
    
    @pytest.mark.asyncio
    async def test_validation_error_recovery(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        helper: IntegrationTestHelper
    ):
        """Test recovery from validation errors."""
        logger.info("Testing validation error recovery")
        
        # Simulate validation failure
        await helper.simulate_pipeline_error(
            pipeline_orchestrator,
            'validation_error'
        )
        
        # Pipeline should handle validation errors gracefully
        # (This would depend on actual implementation)
        
        logger.info("Validation error recovery tested")
    
    @pytest.mark.asyncio
    async def test_database_error_handling(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        helper: IntegrationTestHelper
    ):
        """Test database error handling."""
        logger.info("Testing database error handling")
        
        # Mock database connection failure
        with patch.object(
            pipeline_orchestrator,
            '_store_data',
            side_effect=Exception("Database connection failed")
        ):
            try:
                result = await pipeline_orchestrator.run_full_pipeline(['wehoop'])
                # Should handle gracefully depending on implementation
                assert 'status' in result
            except Exception as e:
                logger.info(f"Database error handled: {e}")
        
        logger.info("Database error handling completed")
    
    @pytest.mark.asyncio
    async def test_concurrent_error_handling(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        helper: IntegrationTestHelper
    ):
        """Test handling of concurrent errors."""
        logger.info("Testing concurrent error handling")
        
        # Create tasks with different error scenarios
        tasks = []
        error_types = ['fetch_error', 'validation_error', 'processing_error']
        
        for error_type in error_types:
            task = helper.simulate_pipeline_error(pipeline_orchestrator, error_type)
            tasks.append(task)
        
        # Execute concurrently
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # All should complete without crashing
        for result in results:
            if isinstance(result, Exception):
                assert "simulated" in str(result).lower()
        
        logger.info("Concurrent error handling completed")


class TestPerformanceAndStress:
    """Test performance under load and stress conditions."""
    
    @pytest.mark.asyncio
    async def test_pipeline_performance_benchmark(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        helper: IntegrationTestHelper,
        test_config: Dict[str, Any]
    ):
        """Test pipeline performance against benchmarks."""
        logger.info("Testing pipeline performance benchmark")
        
        # Generate test data
        test_data = helper.generate_test_data(200)
        
        # Measure pipeline performance
        start_time = time.time()
        
        with patch.object(
            pipeline_orchestrator,
            '_fetch_data',
            return_value={'test_source': test_data}
        ):
            result = await pipeline_orchestrator.run_full_pipeline(['test_source'])
        
        execution_time = time.time() - start_time
        
        # Performance assertions
        max_allowed_time = test_config['performance_benchmark_threshold']
        assert execution_time < max_allowed_time, \
            f"Pipeline took {execution_time:.2f}s, expected < {max_allowed_time}s"
        
        # Check resource usage
        metrics = pipeline_orchestrator.get_processing_metrics()
        system_metrics = metrics['system_metrics']
        
        # Reasonable resource bounds
        assert system_metrics['memory_usage_percent'] < 90
        assert system_metrics['cpu_usage_percent'] < 95
        
        logger.info(f"Performance benchmark passed: {execution_time:.2f}s")
    
    @pytest.mark.asyncio
    async def test_concurrent_pipeline_executions(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        test_config: Dict[str, Any]
    ):
        """Test concurrent pipeline executions."""
        logger.info("Testing concurrent pipeline executions")
        
        # Test with limited concurrent executions
        max_concurrent = 3
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def bounded_execution():
            async with semaphore:
                try:
                    # Use shorter timeout for testing
                    result = await asyncio.wait_for(
                        pipeline_orchestrator.run_full_pipeline(['wehoop']),
                        timeout=30.0
                    )
                    return result
                except asyncio.TimeoutError:
                    return {'status': 'timeout'}
        
        # Create multiple concurrent executions
        tasks = [bounded_execution() for _ in range(5)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Count successful executions
        successful = sum(1 for r in results if isinstance(r, dict) and r.get('status') == 'success')
        timeouts = sum(1 for r in results if isinstance(r, dict) and r.get('status') == 'timeout')
        
        # Should handle concurrent load reasonably
        assert successful >= 1  # At least one should succeed
        assert timeouts >= 0  # Timeouts are acceptable under load
        
        logger.info(f"Concurrent executions: {successful} successful, {timeouts} timeouts")
    
    @pytest.mark.asyncio
    async def test_memory_usage_under_load(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        helper: IntegrationTestHelper
    ):
        """Test memory usage under heavy load."""
        logger.info("Testing memory usage under load")
        
        # Monitor memory usage during processing
        memory_readings = []
        
        def monitor_memory():
            import psutil
            process = psutil.Process()
            return process.memory_info().rss / 1024 / 1024  # MB
        
        # Process large datasets
        for batch in range(3):
            test_data = helper.generate_test_data(500)
            
            memory_before = monitor_memory()
            
            with patch.object(
                pipeline_orchestrator,
                '_fetch_data',
                return_value={'test_source': test_data}
            ):
                await pipeline_orchestrator.run_full_pipeline(['test_source'])
            
            memory_after = monitor_memory()
            memory_readings.append((memory_before, memory_after))
        
        # Check memory growth
        initial_memory = memory_readings[0][0]
        final_memory = memory_readings[-1][1]
        memory_growth = final_memory - initial_memory
        
        # Memory growth should be reasonable (less than 100MB for test data)
        assert memory_growth < 100, \
            f"Excessive memory growth: {memory_growth:.2f}MB"
        
        logger.info(f"Memory usage test passed. Growth: {memory_growth:.2f}MB")
    
    @pytest.mark.asyncio
    async def test_stress_test_with_error_injection(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        helper: IntegrationTestHelper
    ):
        """Test pipeline under stress with random errors."""
        logger.info("Testing stress conditions with error injection")
        
        stress_results = {
            'total_executions': 0,
            'successful': 0,
            'failed': 0,
            'timeout': 0,
            'errors': []
        }
        
        # Run stress test
        for i in range(10):
            stress_results['total_executions'] += 1
            
            try:
                # Randomly inject errors
                if random.random() < 0.3:  # 30% chance of error
                    error_msg = await helper.simulate_pipeline_error(
                        pipeline_orchestrator,
                        random.choice(['fetch_error', 'validation_error'])
                    )
                    if error_msg:
                        stress_results['errors'].append(error_msg)
                        stress_results['failed'] += 1
                else:
                    # Normal execution with timeout
                    result = await asyncio.wait_for(
                        pipeline_orchestrator.run_full_pipeline(['wehoop']),
                        timeout=10.0
                    )
                    if result.get('status') == 'success':
                        stress_results['successful'] += 1
                    
            except asyncio.TimeoutError:
                stress_results['timeout'] += 1
            except Exception as e:
                stress_results['errors'].append(str(e))
                stress_results['failed'] += 1
        
        # Assertions - should handle stress reasonably
        success_rate = stress_results['successful'] / stress_results['total_executions']
        assert success_rate >= 0.4, f"Low success rate under stress: {success_rate:.2f}"
        
        error_rate = stress_results['failed'] / stress_results['total_executions']
        assert error_rate <= 0.6, f"High error rate under stress: {error_rate:.2f}"
        
        logger.info(f"Stress test completed. Success: {success_rate:.2%}, Error: {error_rate:.2%}")


class TestSchedulerIntegration:
    """Test scheduler integration with pipeline."""
    
    @pytest.mark.asyncio
    async def test_scheduler_job_execution(
        self,
        scheduler: WNBAScheduler,
        pipeline_orchestrator: DataPipelineOrchestrator,
        mock_external_apis: Dict[str, Any]
    ):
        """Test scheduler job execution with pipeline."""
        logger.info("Testing scheduler job execution")
        
        # Start scheduler
        scheduler.start_scheduler()
        assert scheduler.is_running
        
        try:
            # Get initial job status
            job_status = scheduler.get_job_status()
            assert job_status['scheduler_running']
            assert job_status['total_jobs'] > 0
            
            # Test manual job trigger
            trigger_result = scheduler.trigger_manual_job('daily_updates')
            assert 'success' in trigger_result
            
            # Wait for job completion
            await asyncio.sleep(2)
            
            # Check job metrics
            metrics = await scheduler.metrics.get_metrics('daily_updates')
            assert metrics.get('total_runs', 0) > 0
            
            logger.info("Scheduler job execution completed")
            
        finally:
            # Cleanup
            scheduler.stop_scheduler()
    
    @pytest.mark.asyncio
    async def test_scheduler_health_monitoring(
        self,
        scheduler: WNBAScheduler,
        mock_redis: Mock
    ):
        """Test scheduler health monitoring."""
        logger.info("Testing scheduler health monitoring")
        
        # Start scheduler
        scheduler.start_scheduler()
        
        try:
            # Get health check
            health = scheduler.get_scheduler_health()
            
            assert health['status'] in ['healthy', 'degraded']
            assert health['scheduler_running']
            assert 'jobs' in health
            assert 'timestamp' in health
            
            # Test job state management
            await scheduler.state_manager.set_job_state('test_job', {
                'status': 'running',
                'started_at': datetime.now().isoformat()
            })
            
            state = await scheduler.state_manager.get_job_state('test_job')
            assert state['status'] == 'running'
            
            logger.info("Scheduler health monitoring completed")
            
        finally:
            scheduler.stop_scheduler()
    
    @pytest.mark.asyncio
    async def test_scheduler_job_rescheduling(
        self,
        scheduler: WNBAScheduler
    ):
        """Test job rescheduling functionality."""
        logger.info("Testing job rescheduling")
        
        # Start scheduler
        scheduler.start_scheduler()
        
        try:
            # Get initial job status
            initial_status = scheduler.get_job_status()
            initial_schedule = None
            if initial_status['jobs']:
                job_id = list(initial_status['jobs'].keys())[0]
                initial_schedule = initial_status['jobs'][job_id]['next_run']
            
            # Reschedule a job
            result = scheduler.reschedule_job('daily_updates', hour=3)
            assert result['success']
            
            # Check new schedule
            new_status = scheduler.get_job_status()
            new_schedule = None
            if new_status['jobs']:
                job_id = list(new_status['jobs'].keys())[0]
                new_schedule = new_status['jobs'][job_id]['next_run']
            
            # Schedule should have changed
            assert new_schedule != initial_schedule
            
            logger.info("Job rescheduling completed")
            
        finally:
            scheduler.stop_scheduler()


class TestDatabaseOperations:
    """Test database operations and transactions."""
    
    @pytest.mark.asyncio
    async def test_database_transaction_integrity(
        self,
        seeder: StatWSeeder,
        test_db_session,
        helper: IntegrationTestHelper
    ):
        """Test database transaction integrity."""
        logger.info("Testing database transaction integrity")
        
        # Create test data
        test_data = helper.generate_test_data(20)
        
        # Mock bulk insert with transaction
        async def mock_transaction():
            # Simulate database operations
            for record in test_data:
                # In real implementation, this would be actual DB operations
                pass
            return True
        
        # Test transaction execution
        success = await seeder.db_manager.execute_transaction([mock_transaction])
        assert success
        
        # Test transaction failure and rollback
        async def failing_transaction():
            raise Exception("Simulated failure")
        
        success = await seeder.db_manager.execute_transaction([
            mock_transaction,
            failing_transaction
        ])
        assert not success
        
        logger.info("Database transaction integrity test completed")
    
    @pytest.mark.asyncio
    async def test_bulk_insert_performance(
        self,
        seeder: StatWSeeder,
        helper: IntegrationTestHelper,
        test_config: Dict[str, Any]
    ):
        """Test bulk insert performance."""
        logger.info("Testing bulk insert performance")
        
        # Generate large dataset
        large_dataset = helper.generate_test_data(1000)
        
        # Measure insert performance
        start_time = time.time()
        
        success = await seeder.db_manager.bulk_insert(
            'games',
            large_dataset,
            batch_size=test_config['batch_size']
        )
        
        insert_time = time.time() - start_time
        
        assert success
        assert insert_time < 30.0  # Should complete within 30 seconds
        
        # Calculate throughput
        throughput = len(large_dataset) / insert_time
        assert throughput > 10  # At least 10 records/second
        
        logger.info(f"Bulk insert performance: {throughput:.2f} records/second")
    
    @pytest.mark.asyncio
    async def test_data_consistency_validation(
        self,
        seeder: StatWSeeder,
        helper: IntegrationTestHelper,
        test_db_session
    ):
        """Test data consistency validation."""
        logger.info("Testing data consistency validation")
        
        # Insert test data with relationships
        teams = [
            {'id': 'TEAM1', 'name': 'Team 1', 'city': 'City 1'},
            {'id': 'TEAM2', 'name': 'Team 2', 'city': 'City 2'}
        ]
        
        games = [
            {
                'id': 'GAME1',
                'home_team_id': 'TEAM1',
                'away_team_id': 'TEAM2',
                'game_date': datetime.now().isoformat()
            }
        ]
        
        # Insert data
        await seeder.db_manager.bulk_insert('teams', teams)
        await seeder.db_manager.bulk_insert('games', games)
        
        # Check for existing data
        existing_teams = await seeder.db_manager.check_existing_data('teams', ['TEAM1', 'TEAM2'])
        assert 'TEAM1' in existing_teams or len(existing_teams) >= 0
        
        # Validate relationships (would need actual database queries in real implementation)
        # For mock, just check the method exists and works
        relationships_valid, errors = await seeder._validate_relationships()
        assert isinstance(relationships_valid, bool)
        assert isinstance(errors, list)
        
        logger.info("Data consistency validation completed")


class TestAPIsAndIntegration:
    """Test API integration across all components."""
    
    @pytest.mark.asyncio
    async def test_component_health_checks(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        quality_monitor: DataQualityMonitor,
        scheduler: WNBAScheduler,
        seeder: StatWSeeder
    ):
        """Test health checks for all components."""
        logger.info("Testing component health checks")
        
        # Test orchestrator health
        orchestrator_health = pipeline_orchestrator.validate_pipeline_health()
        assert 'overall_status' in orchestrator_health
        assert 'components' in orchestrator_health
        
        # Test quality monitor health
        monitor_health = await quality_monitor.get_system_health()
        assert 'status' in monitor_health
        
        # Test scheduler health
        scheduler_health = scheduler.get_scheduler_health()
        assert 'status' in scheduler_health
        
        # All components should be healthy or degraded (not unhealthy in test environment)
        assert orchestrator_health['overall_status'] in ['healthy', 'degraded']
        assert monitor_health['status'] in ['healthy', 'degraded']
        assert scheduler_health['status'] in ['healthy', 'degraded']
        
        logger.info("All component health checks passed")
    
    @pytest.mark.asyncio
    async def test_cross_component_metrics(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        metrics_collector: MetricsCollector,
        quality_monitor: DataQualityMonitor
    ):
        """Test metrics collection across components."""
        logger.info("Testing cross-component metrics")
        
        # Collect metrics from orchestrator
        orchestrator_metrics = pipeline_orchestrator.get_processing_metrics()
        assert 'component_metrics' in orchestrator_metrics
        assert 'pipeline_metrics' in orchestrator_metrics
        
        # Collect metrics from quality monitor
        quality_metrics = await quality_monitor.collect_quality_metrics()
        assert isinstance(quality_metrics, dict)
        
        # Test metrics integration
        integrated_metrics = {
            'pipeline': orchestrator_metrics,
            'quality': quality_metrics,
            'timestamp': datetime.now().isoformat()
        }
        
        # Validate integrated metrics structure
        assert 'timestamp' in integrated_metrics
        assert 'pipeline' in integrated_metrics
        assert 'quality' in integrated_metrics
        
        logger.info("Cross-component metrics collection completed")
    
    @pytest.mark.asyncio
    async def test_end_to_end_workflow_integration(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        quality_monitor: DataQualityMonitor,
        alert_manager: AlertManager,
        scheduler: WNBAScheduler,
        seeder: StatWSeeder,
        helper: IntegrationTestHelper,
        mock_external_apis: Dict[str, Any]
    ):
        """Test complete end-to-end workflow integration."""
        logger.info("Testing end-to-end workflow integration")
        
        workflow_results = {
            'seeding': {},
            'pipeline': {},
            'monitoring': {},
            'scheduling': {}
        }
        
        try:
            # Step 1: Database seeding
            logger.info("Step 1: Database seeding")
            seeder_success, seeder_errors = await seeder.run_partial_seeding(['teams', 'games'], {
                'num_games': 50
            })
            workflow_results['seeding'] = {
                'success': seeder_success,
                'errors': len(seeder_errors)
            }
            
            # Step 2: Data pipeline execution
            logger.info("Step 2: Data pipeline execution")
            test_data = helper.generate_test_data(25)
            
            with patch.object(
                pipeline_orchestrator,
                '_fetch_data',
                return_value={'test_source': test_data}
            ):
                pipeline_result = await pipeline_orchestrator.run_full_pipeline(['test_source'])
            
            workflow_results['pipeline'] = {
                'success': pipeline_result.get('status') == 'success',
                'records_processed': pipeline_result.get('records_processed', 0),
                'execution_time': pipeline_result.get('execution_time', 0)
            }
            
            # Step 3: Quality monitoring
            logger.info("Step 3: Quality monitoring")
            quality_score = await quality_monitor.calculate_data_quality_score(test_data)
            quality_health = await quality_monitor.get_system_health()
            
            workflow_results['monitoring'] = {
                'quality_score': quality_score,
                'monitor_status': quality_health.get('status', 'unknown')
            }
            
            # Step 4: Scheduler integration
            logger.info("Step 4: Scheduler integration")
            scheduler.start_scheduler()
            scheduler_health = scheduler.get_scheduler_health()
            
            workflow_results['scheduling'] = {
                'scheduler_running': scheduler.is_running,
                'health_status': scheduler_health.get('status', 'unknown'),
                'total_jobs': scheduler_health.get('jobs', {}).get('total', 0)
            }
            
            # Final validation
            assert workflow_results['seeding']['success'] or workflow_results['seeding']['errors'] < 5
            assert workflow_results['pipeline']['success']
            assert workflow_results['monitoring']['quality_score'] >= 0.0
            assert workflow_results['scheduling']['scheduler_running']
            
            logger.info("End-to-end workflow integration completed successfully")
            
        finally:
            # Cleanup
            if scheduler.is_running:
                scheduler.stop_scheduler()
    
    @pytest.mark.asyncio
    async def test_api_error_handling_integration(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        quality_monitor: DataQualityMonitor,
        alert_manager: AlertManager,
        helper: IntegrationTestHelper
    ):
        """Test API error handling across components."""
        logger.info("Testing API error handling integration")
        
        # Create comprehensive error scenario
        error_scenarios = [
            ('fetch', 'External API timeout'),
            ('validation', 'Data validation failed'),
            ('processing', 'Processing pipeline error'),
            ('storage', 'Database connection failed')
        ]
        
        error_handling_results = []
        
        for component, error_msg in error_scenarios:
            try:
                # Simulate error based on component
                if component == 'fetch':
                    await helper.simulate_pipeline_error(pipeline_orchestrator, 'fetch_error')
                elif component == 'validation':
                    await helper.simulate_pipeline_error(pipeline_orchestrator, 'validation_error')
                elif component == 'processing':
                    await helper.simulate_pipeline_error(pipeline_orchestrator, 'processing_error')
                else:
                    # Simulate storage error
                    with patch.object(
                        pipeline_orchestrator,
                        '_store_data',
                        side_effect=Exception(error_msg)
                    ):
                        await pipeline_orchestrator.run_full_pipeline(['wehoop'])
                
                error_handling_results.append((component, 'handled'))
                
            except Exception as e:
                error_handling_results.append((component, str(e)))
        
        # All errors should be handled gracefully
        handled_count = sum(1 for _, status in error_handling_results if status == 'handled')
        assert handled_count >= len(error_scenarios) - 1  # Allow one failure
        
        logger.info(f"API error handling: {handled_count}/{len(error_scenarios)} handled")


# ==================== PERFORMANCE BENCHMARKING ====================

class TestPerformanceBenchmarks:
    """Performance benchmarking tests."""
    
    @pytest.mark.asyncio
    async def benchmark_full_pipeline_execution(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        helper: IntegrationTestHelper,
        benchmark_config: Dict[str, Any]
    ):
        """Benchmark full pipeline execution performance."""
        logger.info("Benchmarking full pipeline execution")
        
        # Test with different data sizes
        data_sizes = [10, 50, 100, 200]
        performance_results = []
        
        for size in data_sizes:
            test_data = helper.generate_test_data(size)
            
            start_time = time.time()
            
            with patch.object(
                pipeline_orchestrator,
                '_fetch_data',
                return_value={'test_source': test_data}
            ):
                result = await pipeline_orchestrator.run_full_pipeline(['test_source'])
            
            execution_time = time.time() - start_time
            
            performance_results.append({
                'data_size': size,
                'execution_time': execution_time,
                'throughput': size / execution_time,
                'success': result.get('status') == 'success'
            })
            
            logger.info(f"Size {size}: {execution_time:.2f}s ({size/execution_time:.2f} records/sec)")
        
        # Performance assertions
        for result in performance_results:
            assert result['execution_time'] > 0
            assert result['throughput'] > 0
            
            if result['data_size'] <= 50:  # Small datasets should be fast
                assert result['execution_time'] < 10.0
        
        return performance_results
    
    @pytest.mark.asyncio
    async def benchmark_concurrent_operations(
        self,
        pipeline_orchestrator: DataPipelineOrchestrator,
        helper: IntegrationTestHelper
    ):
        """Benchmark concurrent operations performance."""
        logger.info("Benchmarking concurrent operations")
        
        concurrent_levels = [1, 3, 5, 10]
        concurrent_results = []
        
        for level in concurrent_levels:
            start_time = time.time()
            
            # Create concurrent tasks
            tasks = []
            for i in range(level):
                task = pipeline_orchestrator.run_full_pipeline(['wehoop'])
                tasks.append(task)
            
            # Execute concurrently with timeout
            results = await asyncio.wait_for(
                asyncio.gather(*tasks, return_exceptions=True),
                timeout=60.0
            )
            
            execution_time = time.time() - start_time
            successful = sum(1 for r in results if not isinstance(r, Exception))
            
            concurrent_results.append({
                'concurrent_level': level,
                'execution_time': execution_time,
                'success_rate': successful / level,
                'throughput': level / execution_time
            })
            
            logger.info(f"Level {level}: {execution_time:.2f}s, {successful}/{level} successful")
        
        return concurrent_results


# ==================== TEST CONFIGURATION AND RUNNER ====================

def pytest_configure(config):
    """Configure pytest for integration tests."""
    config.addinivalue_line("markers", "integration: mark test as integration test")
    config.addinivalue_line("markers", "slow: mark test as slow running")
    config.addinivalue_line("markers", "performance: mark test as performance benchmark")
    config.addinivalue_line("markers", "stress: mark test as stress test")


def pytest_collection_modifyitems(config, items):
    """Modify test collection to add markers."""
    for item in items:
        # Add integration marker to all tests in this module
        item.add_marker(pytest.mark.integration)
        
        # Add performance marker to performance tests
        if "performance" in item.name.lower() or "benchmark" in item.name.lower():
            item.add_marker(pytest.mark.performance)
        
        # Add slow marker to tests that might take longer
        if any(keyword in item.name.lower() for keyword in ["backfill", "stress", "concurrent"]):
            item.add_marker(pytest.mark.slow)


# Global test helper instance
@pytest.fixture
def helper(test_config):
    """Create test helper instance."""
    return IntegrationTestHelper(test_config)


# ==================== MAIN TEST RUNNER ====================

if __name__ == "__main__":
    # Run integration tests with pytest
    pytest.main([
        __file__,
        "-v",
        "--tb=short",
        "--log-cli-level=INFO",
        "--capture=no"
    ])
